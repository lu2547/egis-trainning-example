"""命中片段高亮：把 query 中的关键字在 content 里包 <em> 标签。

中文场景按字符 bigram 提取 query 词元（与 BM25 chinese analyzer 思路对齐），
避免简单整词匹配漏召回。
"""

from __future__ import annotations

import re


def _extract_terms(query: str) -> list[str]:
    terms: set[str] = set()
    for token in re.findall(r"[A-Za-z0-9_]+|[一-鿿]+", query):
        if re.fullmatch(r"[A-Za-z0-9_]+", token):
            if len(token) >= 2:
                terms.add(token)
        else:
            if len(token) <= 4:
                terms.add(token)
            else:
                terms.update(token[i : i + 2] for i in range(len(token) - 1))
    return sorted(terms, key=len, reverse=True)


def _clean(text: str) -> str:
    """剥 HTML 标签并压缩空白，供 snippet 展示（避免窗口落在标签中间露出属性残片）。"""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


def mark_terms(content: str, query: str) -> str:
    """全文命中词元包 <em>，跳过标签内部，避免破坏 HTML 表格属性。"""
    terms = _extract_terms(query)
    if not terms:
        return content
    parts = re.split(r"(<[^>]+>)", content)
    for i, part in enumerate(parts):
        if part.startswith("<") and part.endswith(">"):
            continue
        for term in terms:
            part = part.replace(term, f"<em>{term}</em>")
        parts[i] = part
    return "".join(parts)


def highlight(content: str, query: str, max_len: int = 300) -> str:
    """截取首个命中点前后的片段，并用 <em> 包裹命中词元。"""
    clean = _clean(content)
    terms = _extract_terms(query)
    if not terms:
        return clean[:max_len]
    first_pos = -1
    for term in terms:
        pos = clean.find(term)
        if pos >= 0 and (first_pos < 0 or pos < first_pos):
            first_pos = pos
    if first_pos < 0:
        return clean[:max_len]
    start = max(0, first_pos - max_len // 3)
    snippet = mark_terms(clean[start : start + max_len], query)
    prefix = "…" if start > 0 else ""
    suffix = "…" if start + max_len < len(clean) else ""
    return prefix + snippet + suffix
