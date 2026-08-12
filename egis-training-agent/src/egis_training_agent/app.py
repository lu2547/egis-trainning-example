"""egis-training-agent 启动入口。"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

from .service.router import router as meeting_router
from .service.playground_router import router as playground_router

_PKG_DIR = Path(__file__).resolve().parent
_PROJECT_DIR = _PKG_DIR.parents[1]
_AGENTS_DIR = _PKG_DIR / "agents"

load_dotenv(_PROJECT_DIR / ".env", override=False)

os.environ["AGENTS_ROOT"] = str(_AGENTS_DIR)
os.environ["AGENTS_DIR"] = str(_AGENTS_DIR)
os.environ["API_PORT"] = "48081"
# ark sandbox 插件读取的配置目录（CONFIG_DIR/{agent_id}/sandbox.json）。
os.environ.setdefault("CONFIG_DIR", str(_PROJECT_DIR / "data" / "ark_config"))
# sandbox 工作区：独立真实目录，不用软链。
# 历史上软链指向仓库根，清理器按配额驱逐时顺着软链递归删除了真实文件，
# 现改为 ai-app/data/sandbox 真实目录，爆炸半径仅限该目录。
_WS_ROOT = _PKG_DIR.parents[4] / "data" / "sandbox"
_WS_ROOT.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("SANDBOX_WORKSPACE", str(_WS_ROOT))

# process 后端会拦截工作区外的绝对路径，故把 skill 脚本 staged 进
# sandbox 用户目录，让 sandbox_exec 用工作区内路径即可执行。
import shutil as _shutil

_WS_USER_DIR = _WS_ROOT / "playground-user"
_SKILL_SRC = _PKG_DIR / "agents" / "playground_agent" / "skills" / "excel-reader"
_SKILL_DST = _WS_USER_DIR / "skills" / "excel-reader"
if _SKILL_SRC.is_dir():
    _shutil.copytree(_SKILL_SRC, _SKILL_DST, dirs_exist_ok=True)
(_WS_USER_DIR / "files").mkdir(parents=True, exist_ok=True)
# sandbox 的 shell 工具以 `bash -lc` 执行，命令里的 `python3` 按 PATH 解析。
# process 后端只继承 os.environ 的 PATH，因此把本项目 venv 的 bin 前置，
# 让 skill 脚本用到的依赖（如 openpyxl）在沙箱 python3 里可用。
_VENV_BIN = _PROJECT_DIR / ".venv" / "bin"
if _VENV_BIN.is_dir():
    os.environ["PATH"] = f"{_VENV_BIN}{os.pathsep}{os.environ.get('PATH', '')}"
# macOS 的 `bash -lc` 会跑 /etc/profile 的 path_helper，把前置的 venv bin
# 重排到 PATH 尾部，python3 仍解析到系统解释器（缺 openpyxl）。
# 用包装 shell：剥掉 -l 参数、重新前置 PATH 后以 -c 执行，绕开 login 重排。
_SANDBOX_BIN = _WS_ROOT / "bin"
_SANDBOX_BIN.mkdir(parents=True, exist_ok=True)
_SHELL_WRAP = _SANDBOX_BIN / "shwrap"
_SHELL_WRAP.write_text(
    "#!/bin/bash\n"
    f'export PATH="{_VENV_BIN}:$PATH"\n'
    "shift\n"
    'exec /bin/bash -c "$1"\n'
)
_SHELL_WRAP.chmod(0o755)
os.environ.setdefault("SANDBOX_SHELL", str(_SHELL_WRAP))
os.environ["CORE_SKILLS_DIR"] = str(
    _PKG_DIR.parents[4] / "egis" / "egis-agent-plugins" / "src" / "egis_agent_plugins" / "core" / "skills"
)
os.environ.setdefault(
    "DB_CONNECTION_STR",
    "postgresql+asyncpg://weknora:weknora123@localhost:5432/weknora",
)
os.environ["ENABLE_STUDIO"] = "true"
os.environ["ENABLE_SANDBOX"] = "true"
os.environ["ENABLE_NOTIFICATIONS"] = "true"
os.environ["ENABLE_EGIS_STUDIO"] = "false"
os.environ["MEETING_AGENT_REACT_RUN_MODE"] = "flash"

from egis_agent_plugins import app_builder
from fastapi import FastAPI


async def _init_playground(app: FastAPI) -> None:
    """启动时把持久化的 Playground 配置应用到 agent（含 MCP 连接）。

    失败不阻塞启动：agent 会以默认配置运行，前端仍可重新 PUT。
    """
    import logging

    from .service.playground.config_store import get_config_store

    logger = logging.getLogger(__name__)
    ctx = getattr(app.state, "ctx", None)
    if ctx is None or getattr(ctx, "agent_registry", None) is None:
        return
    try:
        agent = ctx.agent_registry.get("playground_agent")
    except KeyError:
        logger.warning("playground_agent not registered; skip playground init")
        return
    try:
        await agent.apply_config(get_config_store().read())
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to apply persisted playground config: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await app_builder.start()
    await _init_playground(app)
    try:
        yield
    finally:
        await app_builder.stop()


app: FastAPI = app_builder.create(lifespan=lifespan, agents_root=_AGENTS_DIR)
app.include_router(meeting_router, prefix="/api")
app.include_router(playground_router, prefix="/api")


def serve() -> None:
    app_builder.serve()


if __name__ == "__main__":
    serve()
