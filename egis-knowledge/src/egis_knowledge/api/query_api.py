"""接入层：知识查询（勾选库/目录 + 关键字/语义/混合召回 + 高亮）。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(tags=["query"])


class QueryIn(BaseModel):
    library_ids: list[str] = Field(min_length=1)
    query: str = Field(min_length=1)
    tag_ids: list[str] = Field(default_factory=list)
    document_ids: list[str] = Field(default_factory=list)
    mode: str = Field(default="hybrid", pattern="^(hybrid|dense|sparse)$")
    top_k: int = Field(default=10, ge=1, le=50)


@router.post("/query")
async def query(request: Request, body: QueryIn) -> dict[str, Any]:
    try:
        return await request.app.state.query_service.query(
            library_ids=body.library_ids,
            query=body.query,
            tag_ids=body.tag_ids or None,
            document_ids=body.document_ids or None,
            mode=body.mode,
            top_k=body.top_k,
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/chunks/{chunk_id}")
async def get_chunk(request: Request, chunk_id: str) -> dict[str, Any]:
    """单块查询（research 父块扩展用）；不存在返回 404。"""
    row = await request.app.state.chunks.get(chunk_id)
    if row is None:
        raise HTTPException(404, chunk_id)
    return {
        "id_chunk": row["id_chunk"],
        "id_library": row["id_library"],
        "id_document": row["id_document"],
        "content": row["content"],
        "chunk_index": row["chunk_index"],
        "parent_chunk_id": row["parent_chunk_id"],
    }
