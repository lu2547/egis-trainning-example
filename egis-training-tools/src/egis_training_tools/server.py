"""EGIS Training Tools - MCP Server.

创建 FastMCP 实例并注册 tools/ 目录下的所有工具。
具体工具实现见 egis_training_tools.tools 包。

传输方式通过环境变量切换：
- MCP_TRANSPORT: stdio / streamable-http(默认) / sse
- MCP_HOST: HTTP 监听地址，默认 127.0.0.1
- MCP_PORT: HTTP 监听端口，默认 58000
HTTP 模式下 MCP 端点为 http://<host>:<port>/mcp
"""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from .tools import register_all

HOST = os.getenv("MCP_HOST", "127.0.0.1")
PORT = int(os.getenv("MCP_PORT", "58000"))

mcp = FastMCP("egis-training-tools", host=HOST, port=PORT)
register_all(mcp)


def main() -> None:
    """MCP server 入口，根据 MCP_TRANSPORT 选择传输方式，默认  stdio。"""
    transport = os.getenv("MCP_TRANSPORT", "streamable-http")
    mcp.run(transport=transport)


if __name__ == "__main__":
    main()
