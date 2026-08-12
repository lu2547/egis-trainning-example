"""Markdown 结构分块（llama_index MarkdownNodeParser）：按标题层级切。"""

from __future__ import annotations

from typing import Any

from .base import Chunk, nodes_to_chunks


class MarkdownChunker:
    """config: 无参数；适合 MinerU 产出的 markdown。"""

    PARAMS: list = []

    async def chunk(self, text: str, config: dict[str, Any]) -> list[Chunk]:
        from llama_index.core import Document
        from llama_index.core.node_parser import MarkdownNodeParser

        parser = MarkdownNodeParser()
        nodes = parser.get_nodes_from_documents([Document(text=text)])
        return nodes_to_chunks(nodes)
