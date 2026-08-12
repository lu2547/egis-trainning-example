"""表格感知分块包装：任何切分策略送文本前先整体遮罩表格，杜绝表格被拦腰切断。

表格两种处理模式（chunking_config.split_tables）：
- False（默认）：表格整块保留，允许突破单块字符上限；
- True：大表按行切分，每段重复表头行。

兼容 MinerU 产出的单行 HTML 表与 markdown 管道表。
"""

from __future__ import annotations

import re
from typing import Any

from .base import MAX_CHUNK_CHARS, Chunk

_PH = "⟦TBL{}⟧"
_PH_RE = re.compile(r"⟦TBL(\d+)⟧")
_SPLIT_PH_RE = re.compile(r"(⟦TBL\d+⟧)")
_HTML_TABLE_RE = re.compile(r"<table\b[^>]*>.*?</table>", re.S | re.I)
_MD_SEP_RE = re.compile(r"^\s*\|(?:\s*:?-{2,}:?\s*\|)+\s*$")

# Milvus varchar 65535 硬限制保护：不切模式下超此长度仍按行切
_HARD_CAP = 60000


def mask_tables(text: str) -> tuple[str, list[str]]:
    """把表格替换成占位符行，返回 (遮罩后文本, 按占位符序号排列的表格列表)。"""
    tables: list[str] = []

    def _sub(m: re.Match[str]) -> str:
        tables.append(m.group(0).strip())
        return f"\n{_PH.format(len(tables) - 1)}\n"

    masked = _HTML_TABLE_RE.sub(_sub, text)
    return _mask_md_tables(masked, tables), tables


def _mask_md_tables(text: str, tables: list[str]) -> str:
    """遮罩 markdown 管道表：连续 | 行且第二行为分隔行、至少 3 行。"""
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        if (
            lines[i].strip().startswith("|")
            and i + 1 < len(lines)
            and _MD_SEP_RE.match(lines[i + 1])
        ):
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            if j - i >= 3:
                tables.append("\n".join(lines[i:j]))
                out.append(_PH.format(len(tables) - 1))
                i = j
                continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def char_budget(config: dict[str, Any]) -> int:
    """单块字符预算：token 参数粗换算（CJK 1 字 ≈ 1-2 token）。"""
    if config.get("chunk_size"):
        return int(config["chunk_size"]) * 2
    if config.get("max_chunk_chars"):
        return int(config["max_chunk_chars"])
    return MAX_CHUNK_CHARS


def split_table(table: str, max_chars: int) -> list[str]:
    """表格按行切分、每段重复表头；不超 max_chars 原样返回。"""
    if len(table) <= max_chars:
        return [table]
    if table.lstrip()[:1] == "<":
        return _split_html_table(table, max_chars)
    return _split_md_table(table, max_chars)


def _split_html_table(table: str, max_chars: int) -> list[str]:
    m = re.search(r"<tr\b", table, re.I)
    end = table.rfind("</table>")
    if not m or end < 0:
        return [table]
    prefix, header_area = table[: m.start()], table[m.start() : end]
    suffix = table[end:]
    rows = re.findall(r"<tr\b.*?</tr>", header_area, re.S | re.I)
    if len(rows) < 2:
        return [table]
    header, rest = rows[0], rows[1:]
    overhead = len(prefix) + len(header) + len(suffix)
    pieces: list[str] = []
    buf: list[str] = []
    size = overhead
    for row in rest:
        if buf and size + len(row) > max_chars:
            pieces.append(prefix + header + "".join(buf) + suffix)
            buf, size = [], overhead
        buf.append(row)
        size += len(row)
    if buf:
        pieces.append(prefix + header + "".join(buf) + suffix)
    return pieces or [table]


def _split_md_table(table: str, max_chars: int) -> list[str]:
    lines = [ln for ln in table.split("\n") if ln.strip()]
    if len(lines) < 3:
        return [table]
    head = "\n".join(lines[:2]) + "\n"
    overhead = len(head)
    pieces: list[str] = []
    buf: list[str] = []
    size = overhead
    for line in lines[2:]:
        if buf and size + len(line) + 1 > max_chars:
            pieces.append(head + "\n".join(buf))
            buf, size = [], overhead
        buf.append(line)
        size += len(line) + 1
    if buf:
        pieces.append(head + "\n".join(buf))
    return pieces or [table]


def restore_tables(
    chunks: list[Chunk], tables: list[str], config: dict[str, Any]
) -> list[Chunk]:
    """把占位符还原为表格：不切模式整块嵌入（可超上限），切模式按行分段补表头。"""
    split = bool(config.get("split_tables"))
    budget = char_budget(config)
    out: list[Chunk] = []
    for c in chunks:
        if not _PH_RE.search(c.content):
            out.append(c)
            continue
        buf = ""
        buf_table = False

        def flush() -> None:
            nonlocal buf, buf_table
            if buf.strip():
                meta: dict[str, Any] = {}
                if buf_table:
                    meta["table"] = True
                    if len(buf) > MAX_CHUNK_CHARS:
                        meta["no_split"] = True
                out.append(Chunk(content=buf, index=len(out), metadata=meta))
            buf, buf_table = "", False

        for part in _SPLIT_PH_RE.split(c.content):
            m = _PH_RE.fullmatch(part)
            if not m:
                buf += part
                continue
            table = tables[int(m.group(1))]
            if split:
                pieces = split_table(table, budget)
            elif len(table) <= _HARD_CAP:
                pieces = [table]
            else:
                pieces = split_table(table, _HARD_CAP)
            for p in pieces:
                if buf.strip() and len(buf) + len(p) + 1 <= budget:
                    buf += "\n" + p
                    buf_table = True
                else:
                    flush()
                    buf, buf_table = p, True
        flush()
    for i, c in enumerate(out):
        c.index = i
    return out


class TableGuardChunker:
    """包装任意切分策略：先遮罩表格再切分，切完还原，保证表格不被拦腰切断。"""

    def __init__(self, inner: Any) -> None:
        self._inner = inner

    async def chunk(self, text: str, config: dict[str, Any]) -> list[Chunk]:
        masked, tables = mask_tables(text)
        if not tables:
            return await self._inner.chunk(text, config)
        chunks = await self._inner.chunk(masked, config) if masked.strip() else []
        used: set[int] = set()
        for c in chunks:
            used.update(int(i) for i in _PH_RE.findall(c.content))
        if not chunks:
            chunks = [
                Chunk(
                    content="\n".join(_PH.format(i) for i in range(len(tables))),
                    index=0,
                )
            ]
            used = set(range(len(tables)))
        out = restore_tables(chunks, tables, config)
        # LLM 等策略可能弄丢占位符：缺失的表格单独成块兜底
        for i, t in enumerate(tables):
            if i not in used:
                meta: dict[str, Any] = {"table": True}
                if len(t) > MAX_CHUNK_CHARS:
                    meta["no_split"] = True
                out.append(Chunk(content=t, index=len(out), metadata=meta))
        for i, c in enumerate(out):
            c.index = i
        return out
