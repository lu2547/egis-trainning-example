"""egis-tranning-agent 启动入口。"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

from .service.router import router as meeting_router

_PKG_DIR = Path(__file__).resolve().parent
_PROJECT_DIR = _PKG_DIR.parents[1]
_AGENTS_DIR = _PKG_DIR / "agents"

load_dotenv(_PROJECT_DIR / ".env", override=False)

os.environ["AGENTS_ROOT"] = str(_AGENTS_DIR)
os.environ["AGENTS_DIR"] = str(_AGENTS_DIR)
os.environ["API_PORT"] = "48081"
os.environ["CORE_SKILLS_DIR"] = str(
    _PKG_DIR.parents[3] / "egis-agent-plugins" / "src" / "egis_agent_plugins" / "core" / "skills"
)
os.environ["DB_CONNECTION_STR"] = f"sqlite:///{_PROJECT_DIR / 'data' / 'ark.db'}"
os.environ["ENABLE_STUDIO"] = "true"
os.environ["ENABLE_SANDBOX"] = "true"
os.environ["ENABLE_NOTIFICATIONS"] = "true"
os.environ["ENABLE_EGIS_STUDIO"] = "false"
os.environ["MEETING_AGENT_REACT_RUN_MODE"] = "flash"

from egis_agent_plugins import app_builder
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    await app_builder.start()
    try:
        yield
    finally:
        await app_builder.stop()


app: FastAPI = app_builder.create(lifespan=lifespan, agents_root=_AGENTS_DIR)
app.include_router(meeting_router, prefix="/api")


def serve() -> None:
    app_builder.serve()


if __name__ == "__main__":
    serve()
