"""向量化：复用 plugins EmbeddingService（OpenAI/PA-JT 双 provider，RAG_EMBEDDING_* env）。

懒加载单例；同时提供 llama_index BaseEmbedding 适配（供 semantic 分块使用）。
"""

from __future__ import annotations

from egis_agent_plugins.core.flows.rag.stages.recall.embedding import EmbeddingService
from egis_agent_plugins.core.internal.rag_config import get_rag_config

_service: EmbeddingService | None = None


def get_embedding_service() -> EmbeddingService:
    """EmbeddingService 单例（配置来自 RAG_EMBEDDING_* env）。"""
    global _service
    if _service is None:
        _service = EmbeddingService(get_rag_config())
    return _service


# DashScope 批量 embedding 硬限制：单批 input 条数 ≤10（超过报
# InvalidParameter: batch size should not be larger than 10）；
# 另按累计字符阈值防单批总长超限。
_MAX_BATCH_ITEMS = 10
_MAX_BATCH_CHARS = 8000


async def embed_texts(texts: list[str]) -> list[list[float]]:
    svc = get_embedding_service()
    out: list[list[float]] = []
    batch: list[str] = []
    batch_chars = 0
    for text in texts:
        if batch and (
            len(batch) >= _MAX_BATCH_ITEMS
            or batch_chars + len(text) > _MAX_BATCH_CHARS
        ):
            out.extend(await svc.embed_queries(batch))
            batch, batch_chars = [], 0
        batch.append(text)
        batch_chars += len(text)
    if batch:
        out.extend(await svc.embed_queries(batch))
    return out


async def embed_query(text: str) -> list[float]:
    return await get_embedding_service().embed_query(text)


def as_llama_index_embedding():
    """包装成 llama_index BaseEmbedding，供 SemanticSplitterNodeParser 使用。"""
    from llama_index.core.base.embeddings.base import BaseEmbedding

    service = get_embedding_service()

    class _ArkEmbedding(BaseEmbedding):
        class Config:
            arbitrary_types_allowed = True

        def _get_query_embedding(self, query: str) -> list[float]:
            import asyncio

            return asyncio.get_event_loop().run_until_complete(
                service.embed_query(query)
            )

        async def _aget_query_embedding(self, query: str) -> list[float]:
            return await service.embed_query(query)

        async def _aget_text_embeddings(self, texts: list[str]) -> list[list[float]]:
            return await embed_texts(texts)

        def _get_text_embedding(self, text: str) -> list[float]:
            return self._get_query_embedding(text)

    return _ArkEmbedding(model_name=get_rag_config().embedding_model)
