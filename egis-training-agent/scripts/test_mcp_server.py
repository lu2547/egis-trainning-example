"""最小 streamable_http MCP server，用于验证 Playground MCP 成功连接路径。

验证完成后可删除。启动：
    .venv/bin/python scripts/test_mcp_server.py
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("playground-test", host="127.0.0.1", port=48099)


@mcp.tool()
def add(a: int, b: int) -> int:
    """计算两个整数的和。"""
    return a + b


@mcp.tool()
def get_weather(city: str) -> str:
    """查询指定城市的天气。"""
    return f"{city}今天晴，25°C，微风。"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
