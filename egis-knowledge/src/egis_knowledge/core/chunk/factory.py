"""按 chunking_config.method 选 chunker。

五种切分策略（对齐 5 Chunking Strategies For RAG）：
fixed(固定大小) / recursive(递归) / semantic(语义) / structure(文档结构) / llm(LLM)。
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .base import Chunker
from .fixed import FixedChunker
from .llm import LLMChunker
from .markdown import MarkdownChunker
from .semantic import SemanticChunker
from .sentence import SentenceChunker
from .tables import TableGuardChunker

_CHUNKERS: dict[str, type] = {
    "fixed": FixedChunker,
    "recursive": SentenceChunker,
    "semantic": SemanticChunker,
    "structure": MarkdownChunker,
    "llm": LLMChunker,
}

# 旧配置兼容：历史 method 名 → 新策略
_ALIASES = {
    "sentence": "recursive",
    "markdown": "structure",
    "summary_prefix": "recursive",
}

_METHOD_LABELS = {
    "fixed": "固定大小切分",
    "recursive": "递归切分",
    "semantic": "语义切分",
    "structure": "文档结构切分",
    "llm": "LLM 切分",
}


def available_methods() -> list[str]:
    return sorted(_CHUNKERS)


def method_specs() -> list[dict[str, Any]]:
    """各分块方法的参数 schema（供前端动态渲染参数表单）。"""
    return [
        {
            "method": method,
            "label": _METHOD_LABELS.get(method, method),
            "params": [asdict(p) for p in cls.PARAMS],
        }
        for method, cls in sorted(_CHUNKERS.items())
    ]


def get_chunker(method: str | None) -> Chunker:
    key = _ALIASES.get(method or "", method or "recursive")
    cls = _CHUNKERS.get(key or "recursive")
    if cls is None:
        raise ValueError(
            f"未知分块方法: {method}，可选: {available_methods()}"
        )
    # 统一包一层表格保护：任何策略都不会把表格拦腰切断
    return TableGuardChunker(cls())
