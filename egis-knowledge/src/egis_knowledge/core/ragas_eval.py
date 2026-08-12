"""ragas 适配层：LLM/embedding 复用 ark 与 plugins 的 DashScope 配置。

- ragas 0.4 顶层 import 依赖 langchain_community.chat_models.vertexai，
  而 langchain-community 0.4 已移除该模块 → 导入前注入占位 shim。
- chat 模型复用 ark factory（LLM_PROVIDER/MODEL_NAME env），返回 langchain
  ChatModel 直接包 LangchainLLMWrapper。
- embedding 复用 RAG_EMBEDDING_* env（DashScope OpenAI 兼容端点）。
"""

from __future__ import annotations

import logging
import os
import sys
import types
from typing import Any

logger = logging.getLogger(__name__)

_METRIC_KEYS = (
    "faithfulness",
    "answer_relevancy",
    "context_precision",
    "context_recall",
)


def _patch_vertexai_shim() -> None:
    """ragas.llms.base 硬依赖 ChatVertexAI；社区包已移除则注入占位。"""
    try:
        import langchain_community.chat_models.vertexai  # noqa: F401
    except Exception:
        from langchain_openai import ChatOpenAI

        mod = types.ModuleType("langchain_community.chat_models.vertexai")
        mod.ChatVertexAI = ChatOpenAI  # type: ignore[attr-defined]
        sys.modules["langchain_community.chat_models.vertexai"] = mod


_patch_vertexai_shim()

import warnings  # noqa: E402

warnings.filterwarnings("ignore", category=DeprecationWarning, module="ragas.*")

try:
    from ragas._analytics import disable_tracking

    disable_tracking()
except Exception:  # pragma: no cover - 遥测接口随版本变化，忽略
    pass

from ragas.dataset_schema import SingleTurnSample  # noqa: E402
from ragas.embeddings import LangchainEmbeddingsWrapper  # noqa: E402
from ragas.llms import LangchainLLMWrapper  # noqa: E402
from ragas.metrics import (  # noqa: E402
    Faithfulness,
    LLMContextPrecisionWithoutReference,
    LLMContextRecall,
    ResponseRelevancy,
)

_llm = None
_embeddings = None
_metrics = None


def _is_finished(result: Any) -> bool:
    """finish_reason 完成判定：容忍 DashScope 非标准取值（含 'stop' 即视为完成）。"""
    for g in result.flatten():
        r = g.generations[0][0]
        info = getattr(r, "generation_info", None) or {}
        reason = info.get("finish_reason")
        if reason is None:
            msg = getattr(r, "message", None)
            reason = getattr(msg, "response_metadata", {}).get("finish_reason") if msg else None
        if reason and "stop" not in str(reason).lower() and reason not in ("MAX_TOKENS", "eos_token"):
            return False
    return True


def _get_llm():
    """ark factory → langchain ChatModel → ragas wrapper（进程内缓存）。

    bypass_n=True：DashScope 不支持 n>1（多次完成会被合并成乱码输出）。
    """
    global _llm
    if _llm is None:
        from ark_agentic.core.llm.factory import create_chat_model_from_env

        _llm = LangchainLLMWrapper(
            create_chat_model_from_env(role=None, streaming=False),
            is_finished_parser=_is_finished,
            bypass_n=True,
        )
    return _llm


def _get_embeddings():
    """DashScope OpenAI 兼容 embedding（RAG_EMBEDDING_* env）。"""
    global _embeddings
    if _embeddings is None:
        from langchain_openai import OpenAIEmbeddings

        _embeddings = LangchainEmbeddingsWrapper(
            OpenAIEmbeddings(
                model=os.environ.get("RAG_EMBEDDING_MODEL", "text-embedding-v4"),
                openai_api_key=os.environ.get("RAG_EMBEDDING_API_KEY", ""),
                openai_api_base=os.environ.get(
                    "RAG_EMBEDDING_BASE_URL",
                    "https://dashscope.aliyuncs.com/compatible-mode/v1",
                ),
                check_embedding_ctx_length=False,
            )
        )
    return _embeddings


def _get_metrics() -> dict[str, Any]:
    """四指标实例缓存：忠实度 / 答案相关性 / 上下文精确率 / 上下文召回率。"""
    global _metrics
    if _metrics is None:
        llm = _get_llm()
        _metrics = {
            "faithfulness": Faithfulness(llm=llm),
            "answer_relevancy": ResponseRelevancy(
                llm=llm, embeddings=_get_embeddings()
            ),
            "context_precision": LLMContextPrecisionWithoutReference(llm=llm),
            "context_recall": LLMContextRecall(llm=llm),
        }
    return _metrics


async def score_sample(
    question: str,
    answer: str,
    contexts: list[str],
    reference: str = "",
) -> dict[str, float]:
    """对单条 (问题, 回答, 召回上下文, 参考答案) 计算四指标分数。

    context_recall 依赖参考答案，缺失时跳过；单项异常不拖累整体。
    """
    sample = SingleTurnSample(
        user_input=question,
        response=answer,
        retrieved_contexts=contexts,
        reference=reference or None,
    )
    scores: dict[str, float] = {}
    for key, metric in _get_metrics().items():
        if key == "context_recall" and not reference:
            continue
        try:
            # 用异步接口：同步 single_turn_score 内部 nested run 与 uvloop 不兼容
            value = await metric.single_turn_ascore(sample)
            scores[key] = round(float(value), 4)
        except Exception:
            logger.exception("ragas metric %s failed", key)
    return scores
