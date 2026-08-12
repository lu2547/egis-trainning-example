"""分块协议与数据结构。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class Chunk:
    """一个分块：内容 + 序位 + 元数据。"""

    content: str
    index: int
    start: int = 0
    end: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ParamSpec:
    """分块参数声明：供前端动态渲染参数表单。"""

    name: str
    label: str
    type: str  # int | select
    default: Any
    desc: str = ""
    options: list[str] = field(default_factory=list)  # type=select 时的可选项


class Chunker(Protocol):
    """分块器协议：输入 markdown 文本与配置，输出有序分块。"""

    async def chunk(self, text: str, config: dict[str, Any]) -> list[Chunk]: ...


# 单块字符上限：远低于 DashScope embedding 单条 8192 token 与 Milvus varchar 65535 限制
MAX_CHUNK_CHARS = 4000


def split_oversized(chunks: list[Chunk], max_chars: int = MAX_CHUNK_CHARS) -> list[Chunk]:
    """超长块硬切兜底：无标点长段（如表格）可能被切分器切成巨块，统一硬切保护下游。"""
    out: list[Chunk] = []
    for c in chunks:
        # no_split：表格整块保留模式产生的超限块，不硬切（见 tables.py）
        if c.metadata.get("no_split") or len(c.content) <= max_chars:
            out.append(c)
            continue
        for i in range(0, len(c.content), max_chars):
            out.append(Chunk(content=c.content[i : i + max_chars], index=len(out)))
    return out


def nodes_to_chunks(nodes: list) -> list[Chunk]:
    """llama_index TextNode 列表 → Chunk 列表。"""
    return [
        Chunk(
            content=n.get_content(),
            index=i,
            start=getattr(n, "start_char_idx", 0) or 0,
            end=getattr(n, "end_char_idx", 0) or 0,
        )
        for i, n in enumerate(nodes)
        if n.get_content().strip()
    ]
