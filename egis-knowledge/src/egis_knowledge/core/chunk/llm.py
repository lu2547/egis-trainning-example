"""LLM 切分：提示 LLM 把文本切成语义完整的块（llama_index 无现成实现，自定义）。

长文按段落分段送 LLM（受上下文窗口限制），每段返回 JSON 数组。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from ..llm import complete
from .base import Chunk, ParamSpec

logger = logging.getLogger(__name__)

_PROMPT = """你是 RAG 知识库分块助手。请把下面文本切分为若干语义完整、可独立检索的片段：
- 每个片段表达一个完整意思，不切断句子或表格；
- 单片长度尽量不超过 {max_chars} 字符；
- 不增删、不改写原文，片段拼接后应等于原文；
- 只输出 JSON 数组（字符串数组），不要任何解释。

文本：
{text}"""


def _segments(text: str, max_chars: int) -> list[str]:
    """按段落累积分段，单段超长则硬切。"""
    segs: list[str] = []
    buf = ""
    for para in re.split(r"(\n\s*\n)", text):
        if len(buf) + len(para) > max_chars and buf:
            segs.append(buf)
            buf = ""
        if len(para) > max_chars:
            if buf:
                segs.append(buf)
                buf = ""
            for i in range(0, len(para), max_chars):
                segs.append(para[i : i + max_chars])
            continue
        buf += para
    if buf.strip():
        segs.append(buf)
    return [s for s in segs if s.strip()]


def _parse_array(resp: str) -> list[str]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", resp.strip(), flags=re.S)
    try:
        arr = json.loads(cleaned)
    except Exception:
        m = re.search(r"\[.*\]", cleaned, flags=re.S)
        arr = json.loads(m.group(0)) if m else []
    return [str(x) for x in arr if str(x).strip()] if isinstance(arr, list) else []


class LLMChunker:
    """config: max_chunk_chars(默认800) / seg_chars(默认6000)。"""

    PARAMS = [
        ParamSpec(
            "max_chunk_chars",
            "单块目标字符数",
            "int",
            800,
            "提示 LLM 控制的单片目标长度",
        ),
    ]

    async def chunk(self, text: str, config: dict[str, Any]) -> list[Chunk]:
        max_chars = int(config.get("max_chunk_chars", 800))
        out: list[Chunk] = []
        for seg in _segments(text, 6000):
            try:
                resp = await complete(
                    _PROMPT.format(max_chars=max_chars, text=seg)
                )
                parts = _parse_array(resp)
            except Exception:
                logger.exception("llm chunk segment failed, fallback to raw segment")
                parts = []
            if not parts:
                parts = [seg]
            out.extend(Chunk(content=p, index=len(out) + i) for i, p in enumerate(parts))
        for i, c in enumerate(out):
            c.index = i
        return out
