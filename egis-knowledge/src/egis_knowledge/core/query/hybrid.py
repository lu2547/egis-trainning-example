"""两路召回融合：min-max 归一化后加权合并，按 chunk_id 去重取高分。"""

from __future__ import annotations

from typing import Any


def _normalize(items: list[dict[str, Any]]) -> None:
    if not items:
        return
    scores = [i["score"] for i in items]
    lo, hi = min(scores), max(scores)
    if hi == lo:
        # 单结果或同分场景：全部视为等权最高分
        for i in items:
            i["norm_score"] = 1.0
        return
    span = hi - lo
    for i in items:
        i["norm_score"] = (i["score"] - lo) / span


def hybrid_merge(
    dense: list[dict[str, Any]],
    sparse: list[dict[str, Any]],
    dense_weight: float = 0.6,
    top_k: int = 10,
) -> list[dict[str, Any]]:
    _normalize(dense)
    _normalize(sparse)
    merged: dict[str, dict[str, Any]] = {}
    for item, weight in ((d, dense_weight) for d in dense):
        key = item.get("chunk_id") or item.get("id", "")
        item["final_score"] = item["norm_score"] * weight
        merged[key] = item
    for item in sparse:
        key = item.get("chunk_id") or item.get("id", "")
        score = item["norm_score"] * (1 - dense_weight)
        if key in merged:
            merged[key]["final_score"] += score
            merged[key]["channel"] = "hybrid"
        else:
            item["final_score"] = score
            merged[key] = item
    results = sorted(merged.values(), key=lambda x: x["final_score"], reverse=True)
    return results[:top_k]
