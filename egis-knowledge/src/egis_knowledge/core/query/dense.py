"""语义召回：query 向量化（ark 能力）→ Milvus dense 检索。"""

from __future__ import annotations

import asyncio
from typing import Any

from ..embedding import embed_query

_OUTPUT_FIELDS = [
    "chunk_id", "knowledge_id", "knowledge_base_id", "file_name", "content",
]


async def dense_recall(
    milvus,
    collection: str,
    query: str,
    top_k: int = 10,
    filter_expr: str = "",
) -> list[dict[str, Any]]:
    """milvus: repository.clients.milvus_client.Milvus 实例。"""
    vector = await embed_query(query)
    search_params = {
        "collection_name": collection,
        "data": [vector],
        "anns_field": "embedding",
        "limit": top_k,
        "output_fields": _OUTPUT_FIELDS,
    }
    if filter_expr:
        search_params["filter"] = filter_expr
    hits = await asyncio.to_thread(milvus.client.search, **search_params)
    results = []
    for hit in hits[0]:
        entity = hit.get("entity", {})
        entity["score"] = hit.get("distance", 0.0)
        entity["channel"] = "dense"
        results.append(entity)
    return results
