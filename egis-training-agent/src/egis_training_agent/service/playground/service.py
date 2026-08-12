"""Playground 服务层：配置读写 + 资产枚举。

通过 ``AppContext.agent_registry`` 拿到运行中的 ``PlaygroundAgent`` 实例；
写配置后立即调 ``apply_config`` 热更新（ark 三处每轮读取，天然实时生效）。
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any

from .config_store import PlaygroundConfig, PlaygroundConfigStore, get_config_store
from .mcp_hub import MCPServerStatus

logger = logging.getLogger(__name__)

#: 上传文件目录：ai-app/data/sandbox/playground-user/files/。
#: 沙盒（process 后端）会拦截工作区外的绝对路径，故上传文件直接
#: 落在 sandbox 工作区内，保证 sandbox_exec 可直接读取。
#: （service.py 位于 src/egis_training_agent/service/playground/，parents[4]=项目根，再上三级=ai-app 根）
_FILES_DIR = (
    Path(__file__).resolve().parents[4].parents[2]
    / "data" / "sandbox" / "playground-user" / "files"
)

#: 单文件内容读取上限（防止超大文件灌爆响应）
_MAX_FILE_BYTES = 512 * 1024


class PlaygroundService:
    """面向 router 的 Playground 服务；持有 agent 实例与配置仓库。"""

    def __init__(self, agent: Any, store: PlaygroundConfigStore | None = None) -> None:
        self._agent = agent
        self._store = store or get_config_store()

    # ---- 配置 ----

    def get_config(self) -> dict[str, Any]:
        """当前配置 + 各 MCP server 的运行时状态。"""
        cfg = self._store.read()
        return {
            "system_prompt": cfg.system_prompt,
            "enabled_tools": sorted(cfg.enabled_tools) if cfg.enabled_tools is not None else None,
            "enabled_skills": sorted(cfg.enabled_skills) if cfg.enabled_skills is not None else None,
            "mcp_servers": self._mcp_servers_view(cfg),
            "knowledge": cfg.knowledge.model_dump(),
            "research_enabled": cfg.research_enabled,
        }

    async def update_config(self, cfg: PlaygroundConfig) -> dict[str, Any]:
        """整体更新配置：落盘 → 热更新到 agent → 返回应用结果。"""
        self._store.write(cfg)
        await self._agent.apply_config(cfg)
        # 统一走 _mcp_servers_view：spec 的 enabled/transport + 刚 sync 的运行时状态。
        # apply_config 返回的 status 结构缺 enabled/transport，
        # 直接回给前端会导致开关状态回跳。
        return {
            "system_prompt": cfg.system_prompt,
            "enabled_tools": sorted(cfg.enabled_tools) if cfg.enabled_tools is not None else None,
            "enabled_skills": sorted(cfg.enabled_skills) if cfg.enabled_skills is not None else None,
            "mcp_servers": self._mcp_servers_view(cfg),
            "knowledge": cfg.knowledge.model_dump(),
            "research_enabled": cfg.research_enabled,
        }

    # ---- 资产枚举 ----

    def get_assets(self) -> dict[str, Any]:
        """工具池 + 技能 + MCP server 清单（含开关状态），供前端配置面板渲染。"""
        cfg = self._store.read()
        return {
            "tools": self._tools_view(),
            "skills": self._skills_view(),
            "mcp_servers": self._mcp_servers_view(cfg),
        }

    def _tools_view(self) -> list[dict[str, Any]]:
        """候选工具 = 本地工具池 + 当前 MCP 工具；enabled = 是否已注册。"""
        registry = self._agent.tool_registry
        tools: list[dict[str, Any]] = []
        for name, tool in self._agent.local_tool_pool.items():
            tools.append({
                "name": tool.name,
                "description": tool.description,
                "group": tool.group or "local",
                "source": "local",
                "enabled": registry.has(name),
            })
        for tool in self._agent.mcp_hub.all_mcp_tools():
            tools.append({
                "name": tool.name,
                "description": tool.description,
                "group": tool.group or "mcp",
                "source": "mcp",
                "enabled": registry.has(tool.name),
            })
        return tools

    def _skills_view(self) -> list[dict[str, Any]]:
        """全部已加载技能；enabled = 白名单是否放行。"""
        enabled_ids = self._agent.enabled_skill_ids
        skills: list[dict[str, Any]] = []
        loader = self._agent.skill_loader
        if loader is None:
            return skills
        for entry in loader.list_skills():
            skills.append({
                "id": entry.id,
                "name": entry.metadata.name,
                "description": entry.metadata.description,
                "enabled": enabled_ids is None or entry.id in enabled_ids,
            })
        return skills

    # ---- 技能明细 ----

    def get_skill_detail(self, skill_id: str) -> dict[str, Any]:
        """技能目录树：SKILL.md + references/ + scripts/ 等所有相对路径。"""
        entry = self._find_skill(skill_id)
        root = Path(entry.path)
        if not root.is_dir():
            raise ValueError(f"Skill directory missing: {root}")
        files: list[dict[str, Any]] = []
        for p in sorted(root.rglob("*")):
            if p.is_file() and not p.name.startswith("."):
                rel = p.relative_to(root).as_posix()
                files.append({"path": rel, "size": p.stat().st_size})
        return {
            "id": entry.id,
            "name": entry.metadata.name,
            "description": entry.metadata.description,
            "root": str(root),
            "files": files,
        }

    def get_skill_file(self, skill_id: str, rel_path: str) -> dict[str, Any]:
        """读取技能目录下指定文件内容（路径校验防越界）。"""
        entry = self._find_skill(skill_id)
        root = Path(entry.path).resolve()
        target = (root / rel_path).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise ValueError(f"Invalid file path: {rel_path}")
        size = target.stat().st_size
        if size > _MAX_FILE_BYTES:
            content = target.read_text(encoding="utf-8", errors="replace")[:_MAX_FILE_BYTES]
            truncated = True
        else:
            content = target.read_text(encoding="utf-8", errors="replace")
            truncated = False
        return {"path": rel_path, "size": size, "content": content, "truncated": truncated}

    def _find_skill(self, skill_id: str) -> Any:
        loader = self._agent.skill_loader
        if loader is None:
            raise ValueError("Skill subsystem not enabled")
        entry = loader.get_skill(skill_id)
        if entry is None:
            raise KeyError(f"Skill not found: {skill_id}")
        return entry

    # ---- 上传文件 ----

    def list_files(self) -> list[dict[str, Any]]:
        """data/files/ 目录下已上传文件清单（含绝对路径，供注入对话）。"""
        if not _FILES_DIR.is_dir():
            return []
        items: list[dict[str, Any]] = []
        for p in sorted(_FILES_DIR.iterdir()):
            if p.is_file() and not p.name.startswith("."):
                st = p.stat()
                items.append({
                    "name": p.name,
                    "size": st.st_size,
                    "mtime": int(st.st_mtime),
                    "abs_path": str(p),
                })
        return items

    def save_upload(self, filename: str, data: bytes) -> dict[str, Any]:
        """保存上传文件到 data/files/，重名自动加序号。"""
        _FILES_DIR.mkdir(parents=True, exist_ok=True)
        name = re.sub(r"[^\w.\-\u4e00-\u9fff]+", "_", os.path.basename(filename)).strip("._")
        if not name:
            raise ValueError("Invalid filename")
        target = _FILES_DIR / name
        seq = 1
        while target.exists():
            stem, dot, ext = name.rpartition(".")
            target = _FILES_DIR / f"{stem or name}_{seq}.{ext}" if dot else _FILES_DIR / f"{name}_{seq}"
            seq += 1
        target.write_bytes(data)
        return {"name": target.name, "abs_path": str(target), "size": target.stat().st_size}

    def delete_file(self, name: str) -> None:
        """删除 data/files/ 下的指定文件。"""
        target = (_FILES_DIR / name).resolve()
        if not target.is_relative_to(_FILES_DIR.resolve()) or not target.is_file():
            raise ValueError(f"Invalid file name: {name}")
        target.unlink()

    def _mcp_servers_view(self, cfg: PlaygroundConfig) -> list[dict[str, Any]]:
        """配置的 server 列表 + 运行时状态（connected / error / disabled）。"""
        status_map: dict[str, MCPServerStatus] = self._agent.mcp_hub.status()
        servers: list[dict[str, Any]] = []
        for spec in cfg.mcp_servers:
            st = status_map.get(spec.id)
            servers.append({
                "id": spec.id,
                "url": spec.url,
                "transport": spec.transport,
                "enabled": spec.enabled,
                "status": (st.status if st else ("disabled" if not spec.enabled else "pending")),
                "error": st.error if st else None,
                "tools": st.tools if st else [],
            })
        return servers
