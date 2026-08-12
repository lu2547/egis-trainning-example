"""知识评估业务层：案例集管理 + 基于 ragas 的 RAG 全链路打分。

流程：案例(question+参考答案) → 库内召回 top_k → LLM 依据上下文作答 →
ragas 四指标分段打分（faithfulness / answer_relevancy / context_precision /
context_recall）→ 明细入库 + 运行级汇总。
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import re
from typing import Any

from ..core.llm import complete
from ..core.query.dense import dense_recall
from ..core.query.hybrid import hybrid_merge
from ..core.query.sparse import sparse_recall
from ..repository.chunk_repo import ChunkRepo
from ..repository.clients.milvus_client import Milvus
from ..repository.eval_repo import EvalRepo
from .library_service import LibraryService

logger = logging.getLogger(__name__)

_ANSWER_PROMPT = (
    "请根据以下参考资料回答问题。若资料不足以回答，请如实说明。\n"
    "回答格式要求（严格遵守）：\n"
    "- 必须用完整句子，包含主语和上下文\n"
    "- 错误示范：\"5.33%\" \u2190 禁止这样只写数字\n"
    "- 正确示范：\"2021年全国企业年金的加权平均收益率为5.33%。\"\n\n"
    "参考资料：\n{contexts}\n\n问题：{question}"
)

_QA_PROMPT = (
    "你是知识库评测专家。请基于下面这段资料生成 1 个用户可能会问的中文问题，"
    "以及完全依据资料的标准答案。问题要具体、可被检索回答。\n"
    '只输出 JSON：{{"question": "...", "answer": "..."}}\n\n资料：\n{content}'
)


class EvalService:
    def __init__(
        self,
        evals: EvalRepo,
        chunks: ChunkRepo,
        milvus: Milvus,
        libraries: LibraryService,
    ) -> None:
        self._evals = evals
        self._chunks = chunks
        self._milvus = milvus
        self._libraries = libraries

    # ── 案例集 ──

    async def list_cases(self, lib_id: str) -> list[dict[str, Any]]:
        await self._libraries.get_library(lib_id)
        return await self._evals.list_cases(lib_id)

    async def create_case(
        self,
        lib_id: str,
        question: str,
        ground_truth: str = "",
        category: str = "",
    ) -> dict[str, Any]:
        await self._libraries.get_library(lib_id)
        if not question.strip():
            raise ValueError("问题不能为空")
        return await self._evals.create_case(lib_id, question.strip(), ground_truth, category)

    async def delete_case(self, case_id: str) -> None:
        case = await self._evals.get_case(case_id)
        if not case:
            raise KeyError(f"案例不存在: {case_id}")
        await self._evals.soft_delete_case(case_id)

    async def generate_cases(self, lib_id: str, count: int = 5) -> dict[str, Any]:
        """从库内分块随机采样，LLM 生成 QA 案例。"""
        await self._libraries.get_library(lib_id)
        count = max(1, min(count, 20))
        chunks = [
            c for c in await self._chunks.list_by_library(lib_id)
            if len(c["content"].strip()) >= 100
        ]
        if not chunks:
            raise ValueError("库内无可用分块，请先上传并解析文档")
        picked = random.sample(chunks, min(count, len(chunks)))
        created = 0
        for chunk in picked:
            try:
                raw = await complete(_QA_PROMPT.format(content=chunk["content"][:1500]))
                qa = _parse_qa(raw)
                await self._evals.create_case(
                    lib_id, qa["question"], qa["answer"],
                    category="自动生成", source="auto",
                    id_document=chunk["id_document"],
                )
                created += 1
            except Exception:
                logger.exception("generate case failed for chunk %s", chunk["id_chunk"])
        return {"created": created, "requested": count}

    # ── 评估运行 ──

    async def list_runs(self, lib_id: str) -> list[dict[str, Any]]:
        await self._libraries.get_library(lib_id)
        return await self._evals.list_runs(lib_id)

    async def get_run(self, run_id: str) -> dict[str, Any]:
        run = await self._evals.get_run(run_id)
        if not run:
            raise KeyError(f"评估运行不存在: {run_id}")
        run["results"] = await self._evals.list_results(run_id)
        return run

    async def start_run(
        self, lib_id: str, mode: str = "hybrid", top_k: int = 5
    ) -> dict[str, Any]:
        lib = await self._libraries.get_library(lib_id)
        cases = await self._evals.list_cases(lib_id)
        if not cases:
            raise ValueError("案例集为空，请先添加或自动生成评估案例")
        running = [r for r in await self._evals.list_runs(lib_id) if r["status"] == "running"]
        if running:
            raise ValueError("该库已有评估在运行中，请等待完成")
        run = await self._evals.create_run(lib_id, mode, top_k)
        asyncio.create_task(self._execute(run["id_run"], lib, cases, mode, top_k))
        return run

    async def _execute(
        self,
        run_id: str,
        lib: dict[str, Any],
        cases: list[dict[str, Any]],
        mode: str,
        top_k: int,
    ) -> None:
        metric_totals: dict[str, list[float]] = {}
        totals: list[float] = []
        errors = 0
        for case in cases:
            try:
                result = await self._eval_case(lib, case, mode, top_k)
            except Exception as exc:
                logger.exception("eval case failed: %s", case["id_case"])
                errors += 1
                await self._evals.insert_result(
                    run_id, case, "", {}, 0.0, [], error=str(exc)[:500]
                )
                continue
            for key, value in result["scores"].items():
                metric_totals.setdefault(key, []).append(value)
            totals.append(result["total_score"])
            await self._evals.insert_result(
                run_id, case, result["answer"], result["scores"],
                result["total_score"], result["retrieved"],
            )
        summary = {
            "metrics": {
                key: round(sum(v) / len(v), 4) for key, v in metric_totals.items()
            },
            "total": round(sum(totals) / len(totals), 4) if totals else 0,
            "case_count": len(cases),
            "error_count": errors,
        }
        await self._evals.finish_run(run_id, "done", summary)
        logger.info("eval run done: %s summary=%s", run_id, summary)

    async def _eval_case(
        self,
        lib: dict[str, Any],
        case: dict[str, Any],
        mode: str,
        top_k: int,
    ) -> dict[str, Any]:
        hits = await self._recall(lib, case["question"], mode, top_k)
        contexts = [h.get("content", "") for h in hits if h.get("content")]
        if contexts:
            joined = "\n\n".join(f"[{i + 1}] {c}" for i, c in enumerate(contexts))
            answer = await complete(
                _ANSWER_PROMPT.format(contexts=joined[:12000], question=case["question"])
            )
        else:
            answer = "未检索到相关资料，无法回答。"
        from ..core.ragas_eval import score_sample  # 懒加载：ragas 依赖较重

        scores = await score_sample(
            case["question"], answer, contexts, case.get("ground_truth", "")
        )
        total = round(sum(scores.values()) / len(scores), 4) if scores else 0.0
        retrieved = [
            {
                "chunk_id": h.get("chunk_id", ""),
                "file_name": h.get("file_name", ""),
                "score": round(float(h.get("final_score", 0)), 4),
                "snippet": h.get("content", "")[:200],
                "content": _html_table_to_md(h.get("content", "")),
            }
            for h in hits
        ]
        return {"answer": answer, "scores": scores, "total_score": total, "retrieved": retrieved}

    async def _recall(
        self,
        lib: dict[str, Any],
        question: str,
        mode: str,
        top_k: int,
    ) -> list[dict[str, Any]]:
        collection = lib["collection_name"]
        if not self._milvus.has_collection(collection):
            return []
        filter_expr = "is_enabled == true"
        dense, sparse = [], []
        if mode in ("hybrid", "dense"):
            dense = await dense_recall(self._milvus, collection, question, top_k, filter_expr)
        if mode in ("hybrid", "sparse"):
            sparse = await sparse_recall(self._milvus, collection, question, top_k, filter_expr)
        merged = hybrid_merge(dense, sparse, top_k=top_k)
        # 共享 collection 会混其他库数据，按库过滤
        return [h for h in merged if h.get("knowledge_base_id") == lib["id_library"]]


def _html_table_to_md(html: str) -> str:
    """将 HTML <table> 转换为 Markdown 表格（非表格内容原样返回）。"""
    import re

    if "<table" not in html.lower():
        return html

    def _convert_table(table_html: str) -> str:
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", table_html, re.DOTALL | re.IGNORECASE)
        md_rows: list[list[str]] = []
        for row_html in rows:
            cells = re.findall(
                r"<t[dh][^>]*>(.*?)</t[dh]>", row_html, re.DOTALL | re.IGNORECASE
            )
            cells = [
                re.sub(r"<[^>]+>", "", c).strip()
                .replace("&nbsp;", " ")
                .replace("&amp;", "&")
                .replace("&lt;", "<")
                .replace("&gt;", ">")
                .replace("&#39;", "'")
                .replace("&quot;", '"')
                for c in cells
            ]
            md_rows.append(cells)
        if len(md_rows) < 1:
            return table_html
        cols = max(len(r) for r in md_rows)
        md_rows = [r + [""] * (cols - len(r)) for r in md_rows]
        lines = ["| " + " | ".join(md_rows[0]) + " |"]
        lines.append("| " + " | ".join(["---"] * cols) + " |")
        for row in md_rows[1:]:
            lines.append("| " + " | ".join(row) + " |")
        return "\n".join(lines)

    return re.sub(
        r"<table[^>]*>.*?</table>",
        lambda m: _convert_table(m.group(0)),
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )


def _parse_qa(raw: str) -> dict[str, str]:
    """LLM 输出容错解析：剥代码围栏后取第一个 JSON 对象。"""
    text = raw.strip().strip("`")
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"QA 生成结果非 JSON: {raw[:100]}")
    data = json.loads(match.group(0))
    question, answer = str(data.get("question", "")).strip(), str(data.get("answer", "")).strip()
    if not question or not answer:
        raise ValueError("QA 生成结果缺少 question/answer")
    return {"question": question, "answer": answer}
