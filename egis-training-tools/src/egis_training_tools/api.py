"""工具的独立 REST HTTP 接口（与 MCP 无关）。

MCP 归 MCP（server.py），这里用 FastAPI 把同一套工具函数
再包一层普通 REST 接口，方便用浏览器 / Hoppscotch / curl 直接调用。

启动：
    uv run egis-training-tools-api
    # 或指定地址端口
    API_HOST=0.0.0.0 API_PORT=8080 uv run egis-training-tools-api

环境变量：
- API_HOST: 监听地址，默认 127.0.0.1
- API_PORT: 监听端口，默认 8100
接口文档（Swagger）：http://<host>:<port>/docs
"""

from __future__ import annotations

import os

from fastapi import FastAPI
from pydantic import BaseModel

from .tools.phone import _load_contacts, lookup_phone

app = FastAPI(
    title="egis-training-tools HTTP API",
    description="工具的普通 REST 接口（与 MCP 独立）",
    version="0.1.0",
)


class PhoneRequest(BaseModel):
    """查电话请求体。"""

    name: str


@app.get("/health")
def health() -> dict[str, str]:
    """健康检查。"""
    return {"status": "ok"}


@app.get("/contacts")
def contacts() -> list[str]:
    """列出所有可查询的联系人姓名。"""
    return list(_load_contacts().keys())


@app.post("/phone")
def phone(req: PhoneRequest) -> str:
    """根据姓名查电话号码。

    示例：POST /phone   body: {"name": "张三"}
    """
    return lookup_phone(req.name)


def main() -> None:
    """REST HTTP 服务入口。"""
    import uvicorn

    host = os.getenv("API_HOST", "127.0.0.1")
    port = int(os.getenv("API_PORT", "58001"))
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
