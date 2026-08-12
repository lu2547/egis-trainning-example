"""语义分块（llama_index SemanticSplitterNodeParser）：按语义相似度断点切。

embedding 复用 ark 能力（core/embedding 的 BaseEmbedding 适配）。
"""

from __future__ import annotations

import re
from typing import Any

from ..embedding import as_llama_index_embedding
from .base import Chunk, ParamSpec, nodes_to_chunks, split_oversized

# 送 splitter 前预切阈值：避免无标点长段（表格行）单句超 embedding 单条 token 上限
_PRESPLIT_CHARS = 2000

_NUM_FRAG_RE = re.compile(r"^[\s\d一二三四五六七八九十]+[.、.)）:：]?$")


def _cn_sentences(text: str) -> list[str]:
    """中文断句：按 。！？；及换行切，纯序号碎片（如 '4.'）并入下一句。

    默认 split_by_sentence_tokenizer 按英文习惯在 '4. ' 处断句，
    序号单独成句后语义断点会把 '4.' 与正文切成两块。
    """
    out: list[str] = []
    pending = ""
    for part in re.split(r"(?<=[。！？；!?;])|\n", text):
        if not part.strip():
            continue
        part = pending + part
        pending = ""
        if len(part) <= 8 and _NUM_FRAG_RE.match(part.strip()):
            pending = part
            continue
        out.append(part)
    if pending:
        if out:
            out[-1] += pending
        else:
            out.append(pending)
    return out


def _presplit(text: str, max_chars: int = _PRESPLIT_CHARS) -> list[str]:
    """按行预切，单行超长则硬切；短文本原样返回。"""
    if len(text) <= max_chars:
        return [text]
    parts: list[str] = []
    buf = ""
    for line in text.splitlines(keepends=True):
        while len(line) > max_chars:
            if buf:
                parts.append(buf)
                buf = ""
            parts.append(line[:max_chars])
            line = line[max_chars:]
        if len(buf) + len(line) > max_chars:
            parts.append(buf)
            buf = ""
        buf += line
    if buf:
        parts.append(buf)
    return [p for p in parts if p.strip()]


class SemanticChunker:
    """config: buffer_size(默认1) / breakpoint_percentile_threshold(默认95)。"""

    PARAMS = [
        ParamSpec("buffer_size", "句子缓冲窗口", "int", 1, "计算语义距离时每组句子的上下文窗口"),
        ParamSpec(
            "breakpoint_percentile_threshold",
            "断点百分位阈值",
            "int",
            95,
            "语义距离百分位（0-100），越高分得越粗",
        ),
    ]

    async def chunk(self, text: str, config: dict[str, Any]) -> list[Chunk]:
        from llama_index.core import Document
        from llama_index.core.node_parser import SemanticSplitterNodeParser

        splitter = SemanticSplitterNodeParser(
            buffer_size=int(config.get("buffer_size", 1)),
            breakpoint_percentile_threshold=int(
                config.get("breakpoint_percentile_threshold", 95)
            ),
            embed_model=as_llama_index_embedding(),
            sentence_splitter=_cn_sentences,
        )
        # 用异步 API：同步 get_nodes_from_documents 会在已运行的事件循环里炸
        # （llama_index 无原生异步实现时会自动丢线程池跑同步路径）
        nodes = []
        for piece in _presplit(text):
            nodes.extend(await splitter.aget_nodes_from_documents([Document(text=piece)]))
        return split_oversized(nodes_to_chunks(nodes))
