"""命中块上下文扩展：<350 字的块沿 pre/next 链上下扩到 1024 字。

邻块本身 >1024 时整块接上、不截断（保证表格等大块的完整性）。
"""

from __future__ import annotations

from ...repository.chunk_repo import ChunkRepo

_SMALL = 350
_TARGET = 1024


async def expand_block(repo: ChunkRepo, chunk_id: str, content: str) -> str:
    """返回扩展后的块正文；命中块 >=350 字时原样返回。"""
    if len(content) >= _SMALL:
        return content
    cur = await repo.get(chunk_id)
    if not cur:
        return content
    prev_parts: list[str] = []
    next_parts: list[str] = []
    total = len(content)
    prev_id = cur.get("pre_chunk_id") or ""
    next_id = cur.get("next_chunk_id") or ""
    while prev_id and total < _TARGET:
        p = await repo.get(prev_id)
        if not p:
            break
        prev_parts.insert(0, p["content"])
        total += len(p["content"])
        prev_id = p.get("pre_chunk_id") or ""
        if len(p["content"]) > _TARGET:
            break
    while next_id and total < _TARGET:
        n = await repo.get(next_id)
        if not n:
            break
        next_parts.append(n["content"])
        total += len(n["content"])
        next_id = n.get("next_chunk_id") or ""
        if len(n["content"]) > _TARGET:
            break
    return "\n\n".join(prev_parts + [content] + next_parts)
