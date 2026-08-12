"""Playground MCP 连接管理。

把前端配置的 MCP server（streamable_http）连接起来，远端工具包装为 ark
``MCPTool`` 注册进 agent 的同一个 ``tool_registry``（命名 ``mcp__<server>__<tool>``，
分组 ``mcp:<server>``），从而与本地工具一起在 Tools 列表里统一勾选开关。

连接失败不阻塞：状态（connected / error）随 assets / config API 返回前端。
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

from ark_agentic.core.tools.registry import ToolRegistry
from ark_agentic.plugins.mcp.client import MCPServerRuntime
from ark_agentic.plugins.mcp.config import MCPServerConfig
from ark_agentic.plugins.mcp.tool import MCPTool

from .config_store import MCPServerSpec

logger = logging.getLogger(__name__)


def _describe_error(exc: BaseException) -> str:
    """把异常（含 BaseExceptionGroup）压平成一句可读的错误描述。"""
    if isinstance(exc, BaseExceptionGroup):
        parts = [_describe_error(e) for e in exc.exceptions]
        return "; ".join(dict.fromkeys(parts)) or type(exc).__name__
    if isinstance(exc, asyncio.CancelledError):
        return "连接失败或超时（无法建立 MCP 会话）"
    return f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__


@dataclass
class MCPServerStatus:
    """单个 MCP server 的运行时状态（返回前端用）。"""

    id: str
    url: str
    enabled: bool
    status: str  # pending / connected / error / closed / disabled
    error: str | None = None
    tools: list[dict[str, Any]] = field(default_factory=list)


class PlaygroundMCPHub:
    """维护 MCP server 连接缓存，并把远端工具注册进 agent 的 tool registry。"""

    def __init__(self, tool_registry: ToolRegistry) -> None:
        self._registry = tool_registry
        self._runtimes: dict[str, MCPServerRuntime] = {}
        self._tools: dict[str, list[MCPTool]] = {}
        # 记录每个 server 当前生效的 url，用于检测配置变更后重连。
        self._urls: dict[str, str] = {}

    # ---- 同步配置 ----

    async def sync(self, specs: list[MCPServerSpec]) -> dict[str, MCPServerStatus]:
        """按目标配置增删 MCP 连接，返回各 server 最新状态。"""
        target: dict[str, MCPServerSpec] = {s.id: s for s in specs}

        # 1) 移除：不在目标里，或被禁用。
        for server_id in list(self._runtimes):
            spec = target.get(server_id)
            if spec is None or not spec.enabled:
                await self._remove(server_id)

        # 2) 新增 / 重连（url 变更）。
        for server_id, spec in target.items():
            if not spec.enabled:
                continue
            current_url = self._urls.get(server_id)
            if server_id in self._runtimes and current_url == spec.url:
                continue  # 已连接且未变化
            if server_id in self._runtimes:
                await self._remove(server_id)
            await self._connect(spec)

        return self.status()

    async def _connect(self, spec: MCPServerSpec) -> None:
        config = MCPServerConfig(
            id=spec.id,
            name=spec.id,
            description=f"Playground MCP server {spec.id}",
            transport=spec.transport,
            enabled=True,
            url=spec.url,
        )
        runtime = MCPServerRuntime(config)
        # 连接隔离到子任务：MCP SDK（anyio）失败时会抛 CancelledError /
        # BaseExceptionGroup，若在当前任务里直接 await 并捕获，anyio 的取消状态
        # 会"感染"当前任务（曾导致启动 lifespan 被取消、应用退出）。
        # gather(return_exceptions=True) 把异常作为返回值捕获，不会传播到本任务。
        results = await asyncio.gather(runtime.connect(), return_exceptions=True)
        exc = results[0] if results else None
        if exc is not None:
            # ark 的 connect() 仅捕获 Exception，CancelledError 会绕过它使
            # status 停留 'pending'；这里统一兜底为 error 并保留 runtime 供前端查看。
            logger.warning("MCP server '%s' connect failed: %s", spec.id, exc)
            runtime.status = "error"
            runtime.error = _describe_error(exc)
            self._runtimes[spec.id] = runtime
            self._urls[spec.id] = spec.url
            self._tools[spec.id] = []
            return

        tools = [
            MCPTool(
                server_id=spec.id,
                remote_tool=remote,
                session_provider=self._session_provider,
                timeout=config.timeout,
            )
            for remote in runtime.allowed_tools()
        ]
        # Playground 里工具始终可见（开关由 register/unregister 控制）。
        for tool in tools:
            tool.visibility = "always"
            if not self._registry.has(tool.name):
                self._registry.register(tool)

        self._runtimes[spec.id] = runtime
        self._urls[spec.id] = spec.url
        self._tools[spec.id] = tools
        logger.info(
            "MCP server '%s' connected with %d tools", spec.id, len(tools),
        )

    async def _remove(self, server_id: str) -> None:
        for tool in self._tools.pop(server_id, []):
            self._registry.unregister(tool.name)
        runtime = self._runtimes.pop(server_id, None)
        self._urls.pop(server_id, None)
        if runtime is not None:
            try:
                await runtime.close()
            except Exception as exc:  # noqa: BLE001
                logger.warning("MCP server '%s' close failed: %s", server_id, exc)

    def _session_provider(self, server_id: str) -> Any:
        runtime = self._runtimes.get(server_id)
        if runtime is None:
            raise RuntimeError(f"MCP server '{server_id}' is not connected")
        return runtime.get_session()

    # ---- 查询 ----

    def all_mcp_tools(self) -> list[MCPTool]:
        """当前所有已注册的 MCP 工具（用于工具开关 diff）。"""
        return [tool for tools in self._tools.values() for tool in tools]

    def status(self) -> dict[str, MCPServerStatus]:
        """各 server 的最新状态（含工具清单）。"""
        result: dict[str, MCPServerStatus] = {}
        for server_id, runtime in self._runtimes.items():
            result[server_id] = MCPServerStatus(
                id=server_id,
                url=runtime.config.url or "",
                enabled=True,
                status=runtime.status,
                error=runtime.error,
                tools=[
                    {
                        "name": t.remote_name,
                        "description": t.description,
                        "input_schema": getattr(t, "input_schema", None) or {},
                    }
                    for t in self._tools.get(server_id, [])
                ],
            )
        return result

    async def close_all(self) -> None:
        for server_id in list(self._runtimes):
            await self._remove(server_id)
