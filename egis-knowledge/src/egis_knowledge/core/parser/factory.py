"""按文件类型选 parser：pdf/office/图片 → MinerU；md/txt → 直读。"""

from __future__ import annotations

from pathlib import Path

from .base import ParseResult, Parser
from .mineru import MinerUParser

_PLAIN = {".md", ".markdown", ".txt"}


class _PlainParser:
    """纯文本直读。"""

    async def parse(self, path: Path) -> ParseResult:
        return ParseResult(
            text=path.read_text(encoding="utf-8"), meta={"parser": "plain"}
        )


def get_parser(path: Path) -> Parser:
    suffix = path.suffix.lower()
    if MinerUParser.supports(path):
        return MinerUParser()
    if suffix in _PLAIN:
        return _PlainParser()
    raise ValueError(f"不支持的文件类型: {suffix}")
