"""关键字召回：Milvus BM25 sparse 检索（chinese analyzer 在建 collection 时已配置）。"""

from __future__ import annotations

import asyncio
from typing import Any

_OUTPUT_FIELDS = [
    "chunk_id", "knowledge_id", "knowledge_base_id", "file_name", "content",
]


async def sparse_recall(
    milvus,
    collection: str,
    query: str,
    top_k: int = 10,
    filter_expr: str = "",
) -> list[dict[str, Any]]:
    search_params = {
        "collection_name": collection,
        "data": [query],
        "anns_field": "content_sparse",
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
        entity["channel"] = "sparse"
        results.append(entity)
    return results
