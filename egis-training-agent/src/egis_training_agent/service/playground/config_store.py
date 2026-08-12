"""Playground 配置存储。

Playground 页面右侧配置面板（SystemPrompt / Skills / Tools / McpServer）的状态
集中存放在这里：进程级单例 + JSON 落盘（``data/playground_config.json``）。

前端 PUT 更新后，由 ``PlaygroundService`` 调用 ``PlaygroundAgent.apply_config``
把配置热更新到运行中的 agent 实例（ark 的 system prompt / tool registry /
skill matcher 三处均为每轮读取，天然支持实时生效）。
"""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# data/ 目录位于项目根（egis-training-agent/data）。
_PROJECT_DIR = Path(__file__).resolve().parents[4]
_CONFIG_FILE = _PROJECT_DIR / "data" / "playground_config.json"

DEFAULT_SYSTEM_PROMPT = """\
你是 Playground 调试助手，一个通用型 AI Agent。

### 工作纪律
1. 依据当前可用的工具与技能如实回答用户，不要编造工具返回之外的数据。
2. 用户提到今天、明天等相对时间时，使用服务内置时间能力获取当前日期时间。
3. 直接用自然语言回答用户，清晰、简洁、有条理。
"""


class MCPServerSpec(BaseModel):
    """单个 MCP server 的连接声明（当前仅支持 streamable_http）。"""

    id: str = Field(..., description="server 唯一标识，仅字母数字下划线连字符")
    url: str = Field(..., description="streamable_http 端点 URL")
    transport: Literal["streamable_http"] = "streamable_http"
    enabled: bool = True


class KnowledgeScope(BaseModel):
    """知识库资料范围（与 egis-knowledge 真实库/标签/文档对齐）。

    ``library_ids`` 为空视为未启用；``tag_ids`` / ``document_ids`` 为
    库内精细筛选（空 = 库内全部）。
    """

    enabled: bool = False
    library_ids: list[str] = Field(default_factory=list)
    tag_ids: list[str] = Field(default_factory=list)
    document_ids: list[str] = Field(default_factory=list)


class PlaygroundConfig(BaseModel):
    """Playground 全量配置。

    ``enabled_tools`` / ``enabled_skills`` 为 ``None`` 表示"全部放行"；
    为集合时按白名单生效（PUT 时前端总是传完整集合）。
    """

    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    enabled_tools: set[str] | None = None
    enabled_skills: set[str] | None = None
    mcp_servers: list[MCPServerSpec] = Field(default_factory=list)
    knowledge: KnowledgeScope = Field(default_factory=KnowledgeScope)
    research_enabled: bool = False


class PlaygroundConfigStore:
    """进程级单例配置仓库，负责读写 JSON 落盘。"""

    _instance: "PlaygroundConfigStore | None" = None
    _lock = threading.Lock()

    def __init__(self, config_file: Path | None = None) -> None:
        self._config_file = config_file or _CONFIG_FILE
        self._config: PlaygroundConfig = self._load()

    # ---- 单例 ----

    @classmethod
    def get(cls) -> "PlaygroundConfigStore":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    # ---- 读写 ----

    def read(self) -> PlaygroundConfig:
        """返回当前配置的深拷贝，避免外部误改内部状态。"""
        return self._config.model_copy(deep=True)

    def write(self, config: PlaygroundConfig) -> PlaygroundConfig:
        """整体替换配置并落盘，返回落盘后的配置副本。"""
        with self._lock:
            self._config = config.model_copy(deep=True)
            self._persist()
        return self.read()

    # ---- 内部 ----

    def _load(self) -> PlaygroundConfig:
        if not self._config_file.is_file():
            return PlaygroundConfig()
        try:
            data = json.loads(self._config_file.read_text("utf-8"))
            return PlaygroundConfig.model_validate(data)
        except Exception as exc:  # noqa: BLE001 — 配置损坏时回退默认，不阻塞启动
            logger.warning(
                "Failed to load playground config from %s: %s; using defaults",
                self._config_file,
                exc,
            )
            return PlaygroundConfig()

    def _persist(self) -> None:
        try:
            self._config_file.parent.mkdir(parents=True, exist_ok=True)
            self._config_file.write_text(
                self._config.model_dump_json(indent=2),
                "utf-8",
            )
        except OSError as exc:
            logger.warning("Failed to persist playground config: %s", exc)


def get_config_store() -> PlaygroundConfigStore:
    """便捷入口：获取全局配置仓库单例。"""
    return PlaygroundConfigStore.get()
