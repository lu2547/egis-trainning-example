"""递归切分（llama_index SentenceSplitter）：按段落→句子递归分隔符切分，超限时再细分。"""

from __future__ import annotations

from typing import Any

from .base import Chunk, ParamSpec, nodes_to_chunks


class SentenceChunker:
    """config: chunk_size(默认512) / chunk_overlap(默认64)，单位 token。"""

    PARAMS = [
        ParamSpec("chunk_size", "分块大小", "int", 512, "每个分块的最大 token 数"),
        ParamSpec("chunk_overlap", "重叠长度", "int", 64, "相邻分块重叠的 token 数"),
    ]

    async def chunk(self, text: str, config: dict[str, Any]) -> list[Chunk]:
        from llama_index.core import Document
        from llama_index.core.node_parser import SentenceSplitter

        splitter = SentenceSplitter(
            chunk_size=int(config.get("chunk_size", 512)),
            chunk_overlap=int(config.get("chunk_overlap", 64)),
        )
        nodes = splitter.get_nodes_from_documents([Document(text=text)])
        return nodes_to_chunks(nodes)
