"""llama-index 混合检索：对 egis-knowledge 的 ek_ collection 做 HYBRID 召回。

能力全部走 llama-index 原生：``MilvusVectorStore`` 挂载已有 collection
（dense embedding + BM25 sparse，服务端 WeightedRanker 融合），原始 filter
表达式经 ``string_expr`` 透传；小块命中再经 egis-knowledge ``/chunks/{id}``
做父块（HierarchicalNodeParser 1024）上下文扩展。
"""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx
from llama_index.core.vector_stores.types import VectorStoreQuery, VectorStoreQueryMode
from llama_index.vector_stores.milvus import MilvusVectorStore
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

EK_API_BASE = os.getenv("EK_API_BASE", "http://localhost:48082/api/knowledge")
_MILVUS_URI = os.getenv("EK_MILVUS_URI", "http://localhost:19530")
_EMBED_MODEL = os.getenv(
    "EK_EMBEDDING_MODEL", os.getenv("RAG_EMBEDDING_MODEL", "text-embedding-v4")
)
_EMBED_DIM = int(
    os.getenv("EK_EMBEDDING_DIMENSION", os.getenv("RAG_EMBEDDING_DIMENSION", "1024"))
)
_SMALL_BLOCK = 350

_OUTPUT_FIELDS = [
    "content", "chunk_id", "knowledge_id", "knowledge_base_id",
    "tag_id", "is_enabled", "file_name",
]


class EkRetriever:
    """ek collection 的 llama-index 检索器（store 按 collection 缓存）。"""

    def __init__(self) -> None:
        self._stores: dict[str, MilvusVectorStore] = {}
        self._libs: dict[str, dict[str, Any]] = {}
        self._embed = AsyncOpenAI(
            api_key=os.getenv(
                "EK_EMBEDDING_API_KEY",
                os.getenv("RAG_EMBEDDING_API_KEY", os.getenv("API_KEY", "")),
            ),
            base_url=os.getenv(
                "EK_EMBEDDING_BASE_URL",
                os.getenv("RAG_EMBEDDING_BASE_URL", os.getenv("LLM_BASE_URL", "")),
            ),
        )

    # ── 库元数据（id → collection_name）──

    async def scoped_libraries(self, library_ids: list[str]) -> list[dict[str, Any]]:
        if not self._libs:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(f"{EK_API_BASE}/libraries")
                resp.raise_for_status()
                for lib in resp.json():
                    self._libs[lib["id_library"]] = lib
        return [self._libs[i] for i in library_ids if i in self._libs]

    # ── llama-index store ──

    def _store(self, collection: str) -> MilvusVectorStore:
        if collection not in self._stores:
            self._stores[collection] = MilvusVectorStore(
                uri=_MILVUS_URI,
                collection_name=collection,
                dim=_EMBED_DIM,
                embedding_field="embedding",
                sparse_embedding_field="content_sparse",
                text_key="content",
                output_fields=_OUTPUT_FIELDS,
                enable_sparse=True,
                hybrid_ranker="WeightedRanker",
                hybrid_ranker_params={"weights": [0.7, 0.3]},
                similarity_metric="COSINE",
                overwrite=False,
            )
        return self._stores[collection]

    async def _embed_query(self, query: str) -> list[float]:
        resp = await self._embed.embeddings.create(model=_EMBED_MODEL, input=[query])
        return list(resp.data[0].embedding)

    # ── 检索 + 父块扩展 ──

    @staticmethod
    def _filter_expr(tag_ids: list[str], document_ids: list[str]) -> str:
        expr = "is_enabled == true"
        if tag_ids:
            quoted = ", ".join(f'"{t}"' for t in tag_ids)
            expr += f" and array_contains_any(tag_id, [{quoted}])"
        if document_ids:
            quoted = ", ".join(f'"{d}"' for d in document_ids)
            expr += f" and knowledge_id in [{quoted}]"
        return expr

    async def search(
        self,
        *,
        library_ids: list[str],
        tag_ids: list[str],
        document_ids: list[str],
        query: str,
        top_k: int = 6,
    ) -> list[dict[str, Any]]:
        """范围内 HYBRID 召回 + 小块父块扩展，按 score 降序。"""
        libs = await self.scoped_libraries(library_ids)
        if not libs:
            return []
        embedding = await self._embed_query(query)
        expr = self._filter_expr(tag_ids, document_ids)
        hits: list[dict[str, Any]] = []
        for lib in libs:
            collection = lib["collection_name"]
            try:
                store = self._store(collection)
                result = store.query(
                    VectorStoreQuery(
                        query_embedding=embedding,
                        query_str=query,
                        similarity_top_k=top_k,
                        mode=VectorStoreQueryMode.HYBRID,
                    ),
                    string_expr=expr,
                )
            except Exception as exc:  # noqa: BLE001 — 单库失败不阻断其余库
                logger.warning("[research] hybrid search failed (%s): %s", collection, exc)
                continue
            for i, node in enumerate(result.nodes or []):
                meta = node.metadata or {}
                hits.append(
                    {
                        # node.node_id 不可信：MilvusVectorStore 反向映射时会把
                        # pk 放进 metadata["doc_id"] 并给 node_id 现生成 UUID，
                        # 拿它查 EK /chunks/{id} 必然 404；按 doc_id →
                        # chunk_id 字段 → node_id 的优先级取真实块 id。
                        "chunk_id": str(
                            meta.get("doc_id")
                            or meta.get("chunk_id")
                            or node.node_id
                            or ""
                        ),
                        "content": node.text or "",
                        "file_name": str(meta.get("file_name", "")),
                        "score": float((result.similarities or [0.0])[i])
                        if i < len(result.similarities or []) else 0.0,
                    }
                )
        hits.sort(key=lambda h: h["score"], reverse=True)
        top = hits[:top_k]
        for hit in top:
            if len(hit["content"]) < _SMALL_BLOCK:
                hit["content"] = await self._expand_parent(hit) or hit["content"]
        return top

    async def _expand_parent(self, hit: dict[str, Any]) -> str | None:
        """小块 → 父块（HierarchicalNodeParser 1024 上下文）。"""
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{EK_API_BASE}/chunks/{hit['chunk_id']}")
            if resp.status_code != 200:
                return None
            pid = (resp.json() or {}).get("parent_chunk_id") or ""
            if not pid:
                return None
            resp2 = await client.get(f"{EK_API_BASE}/chunks/{pid}")
            if resp2.status_code != 200:
                return None
            return (resp2.json() or {}).get("content") or None
