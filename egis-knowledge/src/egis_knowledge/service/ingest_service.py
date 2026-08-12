"""建知识业务层：上传 → MinerU 解析 → llama_index 分块 → embedding → Milvus+PG。

状态机：pending → parsing → chunking → done / error（对齐 WeKnora parse_status）。
"""

from __future__ import annotations

import asyncio
import logging
import shutil
import uuid
from pathlib import Path
from typing import Any

from ..core.chunk.base import split_oversized
from ..core.chunk.factory import get_chunker
from ..core.chunk.hierarchical import build_parents, map_parent_id
from ..core.embedding import embed_texts
from ..core.llm import summarize
from ..core.parser.base import ParseResult
from ..core.parser.factory import get_parser
from ..repository.chunk_repo import ChunkRepo
from ..repository.clients.milvus_client import Milvus
from ..repository.document_repo import DocumentRepo
from ..repository.file_store import FileStore
from .library_service import LibraryService

logger = logging.getLogger(__name__)


class IngestService:
    def __init__(
        self,
        documents: DocumentRepo,
        chunks: ChunkRepo,
        files: FileStore,
        milvus: Milvus,
        libraries: LibraryService,
        summary_collection: str,
        embedding_model: str = "",
    ) -> None:
        self._documents = documents
        self._chunks = chunks
        self._files = files
        self._milvus = milvus
        self._libraries = libraries
        self._summary_collection = summary_collection
        self._embedding_model = embedding_model

    async def upload(
        self,
        lib_id: str,
        file_name: str,
        data: bytes,
        id_tag: str = "",
        chunking_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        lib = await self._libraries.get_library(lib_id)
        if lib["sub_type"] == "experience":
            raise ValueError("经验库不支持文档上传，请用在线录入或 Excel 导入")
        doc_hint = uuid.uuid4().hex[:16]
        path, file_hash = self._files.save(lib_id, doc_hint, file_name, data)
        cfg = dict(lib.get("chunking_config") or {})
        cfg.update(chunking_config or {})
        doc = await self._documents.create(
            library_id=lib_id,
            file_name=file_name,
            file_type=Path(file_name).suffix.lstrip(".").lower(),
            file_size=len(data),
            file_path=str(path),
            file_hash=file_hash,
            id_tag=id_tag,
            collection_name=lib["collection_name"],
            embedding_model=self._embedding_model,
            chunking_config=cfg,
        )
        asyncio.create_task(self._pipeline(doc["id_document"], cfg))
        return doc

    async def retry(self, doc_id: str, chunking_config: dict[str, Any] | None = None) -> dict[str, Any]:
        """重跑失败文档的解析。

        切分配置优先级：本次传入 > 文档上传时保存的 > 库默认；合并后写回文档 metadata。
        """
        doc = await self._documents.get(doc_id)
        if not doc:
            raise KeyError(f"文档不存在: {doc_id}")
        if doc["parse_status"] == "parsing":
            raise ValueError("文档解析中，请稍后")
        cfg = dict((doc.get("metadata") or {}).get("chunking_config") or {})
        cfg.update(chunking_config or {})
        if not cfg:
            lib = await self._libraries.get_library(doc["id_library"])
            cfg = dict(lib.get("chunking_config") or {})
        # rechunk 是瞬态标志，不持久化
        await self._documents.set_chunking_config(
            doc_id, {k: v for k, v in cfg.items() if k != "rechunk"}
        )
        asyncio.create_task(self._pipeline(doc_id, cfg))
        return doc

    async def recover_interrupted(self) -> None:
        """服务重启后自动恢复中断的解析任务（配置取文档 metadata）。"""
        docs = await self._documents.list_interrupted()
        for doc in docs:
            cfg = dict((doc.get("metadata") or {}).get("chunking_config") or {})
            logger.info("recover interrupted ingest: %s (%s)", doc["id_document"], doc["file_name"])
            asyncio.create_task(self._pipeline(doc["id_document"], cfg))

    async def _clear_chunks(self, doc: dict[str, Any]) -> None:
        """清理文档旧分块（PG + Milvus），重试/重解析时避免累积。"""
        await self._chunks.delete_by_document(doc["id_document"])
        await asyncio.to_thread(
            self._milvus.client.delete,
            collection_name=doc["collection_name"],
            filter=f"knowledge_id == '{doc['id_document']}'",
        )

    async def _pipeline(self, doc_id: str, chunking_config: dict[str, Any]) -> None:
        doc = await self._documents.get(doc_id)
        if not doc:
            return
        try:
            await self._documents.set_parse_status(doc_id, "parsing")
            await self._clear_chunks(doc)
            # 重切快速路：抽屉里调表格模式等场景，复用已持久化的 parsed.md，跳过 MinerU 重解析
            parsed_dir = (doc.get("metadata") or {}).get("parsed_dir")
            cached_md = Path(parsed_dir) / "parsed.md" if parsed_dir else None
            rechunk = (
                bool(chunking_config.get("rechunk"))
                and cached_md is not None
                and cached_md.exists()
            )
            if rechunk:
                parsed = ParseResult(text=cached_md.read_text(encoding="utf-8"))
            else:
                parsed = await get_parser(Path(doc["file_path"])).parse(
                    Path(doc["file_path"])
                )
                if not parsed.text.strip():
                    raise RuntimeError("解析结果为空")
                # 持久化解析产物（md + images）供抽屉查看，并清理 temp 目录
                md_path = parsed.meta.get("md_path")
                if md_path:
                    parsed_dir = await asyncio.to_thread(
                        self._files.save_parsed,
                        doc["id_library"], doc_id, Path(md_path),
                    )
                    await self._documents.set_meta(doc_id, {"parsed_dir": str(parsed_dir)})
                if parsed.meta.get("out_dir"):
                    shutil.rmtree(parsed.meta["out_dir"], ignore_errors=True)

            await self._documents.set_parse_status(doc_id, "chunking")
            chunker = get_chunker(chunking_config.get("method"))
            blocks = split_oversized(await chunker.chunk(parsed.text, chunking_config))
            if not blocks:
                raise RuntimeError("分块结果为空")

            # 摘要：写到文档 description + 摘要 collection（对齐 WeKnora summary 语义）
            # 重切时复用已有摘要，避免重复调 LLM
            summary = doc.get("description") or "" if rechunk else ""
            if not summary:
                summary = await summarize(parsed.text)
            await self._documents.set_summary(doc_id, summary, "done")
            # 摘要前缀增强（独立开关）：每片头部拼【文档摘要】
            if chunking_config.get("with_summary"):
                from ..core.chunk.summary_prefix import apply_summary_prefix

                blocks = await apply_summary_prefix(blocks, summary)

            vectors = await embed_texts([b.content for b in blocks])
            # 原生父子块：llama-index HierarchicalNodeParser 产 1024 父块，
            # 子块按文本重叠映射 parent_chunk_id，查询小块命中时展示父块上下文
            parents = build_parents(parsed.text)
            # 父块行：chunk_index<0，不 embed 不入 Milvus，仅供展示扩展；
            # id 用 uuid（node_id 是文本哈希，重切同文档会撞主键）
            parent_rows = []
            id_map = {}
            for pi, p in enumerate(parents):
                pid = f"par{uuid.uuid4().hex[:16]}"
                id_map[p.node_id] = pid
                parent_rows.append(
                    {
                        "id_chunk": pid,
                        "id_library": doc["id_library"],
                        "id_document": doc_id,
                        "content": p.text,
                        "chunk_index": -(pi + 1),
                        "pre_chunk_id": "",
                        "next_chunk_id": "",
                        "id_tag": doc.get("id_tag", ""),
                        "parent_chunk_id": "",
                    }
                )
            rows = []
            for i, (block, vector) in enumerate(zip(blocks, vectors)):
                chunk_id = f"chk{uuid.uuid4().hex[:16]}"
                rows.append(
                    {
                        "id_chunk": chunk_id,
                        "id_library": doc["id_library"],
                        "id_document": doc_id,
                        "content": block.content,
                        "chunk_index": i,
                        "pre_chunk_id": rows[-1]["id_chunk"] if rows else "",
                        "next_chunk_id": "",
                        "id_tag": doc.get("id_tag", ""),
                        "parent_chunk_id": id_map.get(
                            map_parent_id(block.content, parents, parsed.text), ""
                        ),
                        "_vector": vector,
                        "_start": block.start,
                        "_end": block.end,
                    }
                )
            # 回填 next_chunk_id 链
            for i in range(len(rows) - 1):
                rows[i]["next_chunk_id"] = rows[i + 1]["id_chunk"]

            await self._chunks.bulk_insert(rows + parent_rows)
            await asyncio.to_thread(
                self._milvus.client.insert,
                collection_name=doc["collection_name"],
                data=[
                    {
                        "id": r["id_chunk"],
                        "embedding": r["_vector"],
                        "content": r["content"],
                        "chunk_id": r["id_chunk"],
                        "knowledge_id": doc_id,
                        "knowledge_base_id": doc["id_library"],
                        "tag_id": [r["id_tag"]] if r["id_tag"] else [],
                        "is_enabled": True,
                        "file_name": doc["file_name"],
                    }
                    for r in rows
                ],
            )
            await self._documents.set_parse_status(doc_id, "done")
            logger.info("ingest done: %s (%d chunks)", doc_id, len(rows))
        except Exception as exc:
            logger.exception("ingest failed: %s", doc_id)
            await self._documents.set_parse_status(doc_id, "error", str(exc)[:500])

    async def get_document(self, doc_id: str) -> dict[str, Any] | None:
        return await self._documents.get(doc_id)

    async def move_document(self, doc_id: str, tag_id: str) -> dict[str, Any]:
        """移动文档到指定目录（PG id_tag + Milvus tag_id 同步更新）。"""
        doc = await self._documents.get(doc_id)
        if not doc:
            raise KeyError(f"文档不存在: {doc_id}")
        if tag_id:
            tag = await self._libraries.get_tag(tag_id)
            if not tag or tag["id_library"] != doc["id_library"]:
                raise ValueError("目标目录不属于当前库")
        await self._documents.set_tag(doc_id, tag_id)
        rows = await asyncio.to_thread(
            self._milvus.client.query,
            collection_name=doc["collection_name"],
            filter=f"knowledge_id == '{doc_id}'",
            output_fields=[
                "id", "embedding", "content", "chunk_id", "knowledge_id",
                "knowledge_base_id", "tag_id", "is_enabled", "file_name",
            ],
        )
        if rows:
            for r in rows:
                r["tag_id"] = [tag_id] if tag_id else []
            await asyncio.to_thread(
                self._milvus.client.upsert,
                collection_name=doc["collection_name"],
                data=rows,
            )
        return await self._documents.get(doc_id)

    async def list_documents(
        self, lib_id: str, id_tag: str | None = None
    ) -> list[dict[str, Any]]:
        await self._libraries.get_library(lib_id)
        return await self._documents.list_by_library(lib_id, id_tag)

    async def list_chunks(self, doc_id: str) -> list[dict[str, Any]]:
        return await self._chunks.list_by_document(doc_id)

    async def delete_document(self, doc_id: str) -> None:
        doc = await self._documents.get(doc_id)
        if not doc:
            raise KeyError(f"文档不存在: {doc_id}")
        await self._documents.soft_delete(doc_id)
        await self._clear_chunks(doc)
