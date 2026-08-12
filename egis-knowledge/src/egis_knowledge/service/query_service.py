"""知识查询业务层：库/目录过滤 + 关键字(BM25)+语义(dense) 混合召回 + 高亮。

经验库走同一套召回（向量建在 question 上），结果按文档/经验条目分组返回。
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from ..core.query.dense import dense_recall
from ..core.query.highlight import highlight, mark_terms
from ..core.query.hybrid import hybrid_merge
from ..core.query.sparse import sparse_recall
from ..repository.clients.milvus_client import Milvus
from ..repository.chunk_repo import ChunkRepo
from .library_service import LibraryService

logger = logging.getLogger(__name__)

# 小块阈值：命中块小于该字数时展示父块上下文
_SMALL_BLOCK = 350


class QueryService:
    def __init__(
        self, milvus: Milvus, libraries: LibraryService, chunks: ChunkRepo
    ) -> None:
        self._milvus = milvus
        self._libraries = libraries
        self._chunks = chunks

    @staticmethod
    def _build_filter(
        tag_ids: list[str] | None, document_ids: list[str] | None = None
    ) -> str:
        base = "is_enabled == true"
        if tag_ids:
            quoted = ", ".join(f'"{t}"' for t in tag_ids)
            base += f" and array_contains_any(tag_id, [{quoted}])"
        if document_ids:
            quoted = ", ".join(f'"{d}"' for d in document_ids)
            base += f" and knowledge_id in [{quoted}]"
        return base

    async def query(
        self,
        library_ids: list[str],
        query: str,
        tag_ids: list[str] | None = None,
        document_ids: list[str] | None = None,
        mode: str = "hybrid",
        top_k: int = 10,
    ) -> dict[str, Any]:
        if not library_ids:
            raise ValueError("至少勾选一个库")
        collections: dict[str, str] = {}
        for lib_id in library_ids:
            lib = await self._libraries.get_library(lib_id)
            collections[lib_id] = lib["collection_name"]

        filter_expr = self._build_filter(tag_ids, document_ids)
        per_collection = await asyncio.gather(
            *(self._recall(c, query, mode, top_k, filter_expr)
              for c in set(collections.values()))
        )
        merged = hybrid_merge(
            [i for pair in per_collection for i in pair[0]],
            [i for pair in per_collection for i in pair[1]],
            top_k=top_k,
        )
        # 只保留勾选库的命中（共享 collection 会混其他库数据）
        allowed = set(library_ids)
        hits = [i for i in merged if i.get("knowledge_base_id") in allowed]

        # 拍平为块级列表（前端块级折叠展示），按 final_score 降序
        blocks = await asyncio.gather(*(self._display_block(h) for h in hits))
        views = []
        for hit, (block, chunk_index) in zip(hits, blocks):
            views.append(
                {
                    "chunk_id": hit.get("chunk_id", ""),
                    "document_id": hit.get("knowledge_id", ""),
                    "file_name": hit.get("file_name", ""),
                    "channel": hit.get("channel", ""),
                    "score": round(hit["final_score"], 4),
                    "chunk_index": chunk_index,
                    "snippet": highlight(hit.get("content", ""), query),
                    "block": mark_terms(block, query),
                }
            )
        return {"query": query, "mode": mode, "total": len(views), "hits": views}

    async def _display_block(self, hit: dict[str, Any]) -> tuple[str, int]:
        """展示块 + 块号：<350 字的小块命中时展示其父块（HierarchicalNodeParser 1024 上下文）。"""
        content = hit.get("content", "")
        row = await self._chunks.get(hit.get("chunk_id", ""))
        chunk_index = int((row or {}).get("chunk_index", -1))
        if len(content) >= _SMALL_BLOCK or not row:
            return content, chunk_index
        pid = row.get("parent_chunk_id") or ""
        parent = await self._chunks.get(pid) if pid else None
        return (parent["content"] if parent else content), chunk_index

    async def _recall(
        self,
        collection: str,
        query: str,
        mode: str,
        top_k: int,
        filter_expr: str,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """单 collection 双路召回，返回 (dense, sparse)；按 mode 裁剪。"""
        if not self._milvus.has_collection(collection):
            return [], []
        dense, sparse = [], []
        if mode in ("hybrid", "dense"):
            dense = await dense_recall(
                self._milvus, collection, query, top_k, filter_expr
            )
        if mode in ("hybrid", "sparse"):
            sparse = await sparse_recall(
                self._milvus, collection, query, top_k, filter_expr
            )
        return dense, sparse
