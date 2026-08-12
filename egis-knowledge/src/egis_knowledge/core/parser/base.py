"""文档解析协议与结果结构。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass
class ParseResult:
    """解析产物：统一为 markdown 文本 + 附加信息。"""

    text: str
    meta: dict[str, Any] = field(default_factory=dict)


class Parser(Protocol):
    """解析器协议：输入文件路径，输出 ParseResult。"""

    async def parse(self, path: Path) -> ParseResult: ...
