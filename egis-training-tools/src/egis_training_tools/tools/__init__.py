"""工具集合包。

每个工具模块提供一个 `register(mcp)` 函数，用于把该模块的工具注册到
FastMCP 实例上。新增工具时：

1. 在本目录下新建一个模块（如 `weather.py`）。
2. 实现 `register(mcp)` 并在其中用 `@mcp.tool()` 注册工具。
3. 在下方 `REGISTRARS` 中登记该模块的 `register`。
"""

from __future__ import annotations

from collections.abc import Callable

from mcp.server.fastmcp import FastMCP

from . import phone

# 所有工具模块的注册函数，server 启动时依次调用
REGISTRARS: list[Callable[[FastMCP], None]] = [
    phone.register,
]


def register_all(mcp: FastMCP) -> None:
    """把所有工具模块注册到给定的 FastMCP 实例。"""
    for register in REGISTRARS:
        register(mcp)
