"""摘要前缀增强：把文档摘要拼到每个分片头部（独立开关，叠加在任意切分策略上）。"""

from __future__ import annotations

from .base import Chunk


async def apply_summary_prefix(chunks: list[Chunk], summary: str) -> list[Chunk]:
    """为每个分片拼接【文档摘要】前缀并打 metadata 标记。"""
    for c in chunks:
        c.content = f"【文档摘要】{summary}\n\n{c.content}"
        c.metadata["summary_prefix"] = True
    return chunks
