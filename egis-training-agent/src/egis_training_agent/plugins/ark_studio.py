"""将 ark-agentic Studio 挂到当前 agent 服务。"""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import suppress
from typing import Any

from ark_agentic.core.protocol.plugin import BasePlugin
from ark_agentic.core.utils.env import env_flag
from ark_agentic.plugins.notifications.plugin import NotificationsPlugin
from ark_agentic.plugins.sandbox.plugin import SandboxPlugin
from ark_agentic.plugins.studio.plugin import StudioPlugin

from egis_training_agent.service.meeting_reminder_push import build_meeting_notifications
from egis_training_agent.service.meeting_store import store

logger = logging.getLogger(__name__)


class TrainingNotificationsPlugin(NotificationsPlugin):
    """挂载 ark notifications REST/SSE 推送能力。"""


class TrainingSandboxPlugin(SandboxPlugin):
    """初始化 Studio 依赖的 sandbox 配置能力。

    SQL 引擎激活时，sandbox 配置只从 DB（sandbox_* 表）读取，
    ``CONFIG_DIR/{agent_id}/sandbox.json`` 文件会被完全忽略。因此这里
    在 manager 启动后把 playground_agent 的 sandbox 配置种入 DB 并
    ``refresh_agent``，保证 ``sandbox_exec`` shell 工具被注入工具注册表。

    安全熔断：workspace 用户目录是指向仓库根的软链（见 app.py），
    清理器一旦按默认配额（100MB）驱逐就会顺着软链递归删除真实文件。
    因此这里强制 ttl / 配额全为 None，让周期性清理成为 no-op。
    """

    _PLAYGROUND_SANDBOX_CONFIG: dict[str, Any] = {
        "enabled": True,
        "default_backend": "process",
        # ttl_seconds / max_*_bytes 显式 null = 关闭 TTL 与配额驱逐（熔断）。
        "workspace": {
            "enabled": True,
            "scope": "user",
            "access": "read_write",
            "ttl_seconds": None,
            "max_total_bytes": None,
            "max_user_bytes": None,
        },
        "shell": {
            "enabled": True,
            "tool_name": "sandbox_exec",
            # 包装 shell：绕开 macOS login shell 的 PATH 重排（app.py 生成）。
            "shell": os.environ.get("SANDBOX_SHELL", "bash"),
            "timeout": 120,
            "max_output_bytes": 50000,
        },
        # process 后端用 python3；workspace root 走 SANDBOX_WORKSPACE env（app.py 设置）。
        "backends": {"process": {"python": "python3"}},
    }

    async def start(self, ctx: Any) -> Any:
        manager = await super().start(ctx)
        await self._ensure_playground_sandbox(manager)
        return manager

    async def _ensure_playground_sandbox(self, manager: Any) -> None:
        from ark_agentic.plugins.sandbox.config import parse_agent_sandbox_config
        from ark_agentic.plugins.sandbox.repository import (
            resolve_sandbox_config_repository,
        )

        agent_id = "playground_agent"
        repo = resolve_sandbox_config_repository()
        try:
            existing = await repo.load(agent_id)
            if existing is None:
                parsed = parse_agent_sandbox_config(dict(self._PLAYGROUND_SANDBOX_CONFIG))
                await repo.save(agent_id, parsed)
                await manager.refresh_agent(agent_id)
                logger.info(
                    "Seeded sandbox config for %s and injected sandbox_exec", agent_id,
                )
                return
            # 已有配置：强制熔断字段为 None，防止清理器驱逐软链工作区。
            # （WorkspaceConfig 是 frozen dataclass，需 object.__setattr__。）
            ws = existing.workspace
            expected_root = os.environ.get("SANDBOX_WORKSPACE", "")
            dirty = ws.ttl_seconds is not None or ws.max_total_bytes is not None or ws.max_user_bytes is not None
            if dirty:
                for _f in ("ttl_seconds", "max_total_bytes", "max_user_bytes"):
                    object.__setattr__(ws, _f, None)
            # root 在 DB 里是种入时的旧值，env 变更不会自动生效，这里校准。
            if expected_root and str(ws.root) != expected_root:
                object.__setattr__(ws, "root", expected_root)
                dirty = True
            # shell 同样校准（包装 shell 路径变化时同步）。
            expected_shell = os.environ.get("SANDBOX_SHELL", "")
            if expected_shell and existing.shell.shell != expected_shell:
                object.__setattr__(existing.shell, "shell", expected_shell)
                dirty = True
            if dirty:
                await repo.save(agent_id, existing)
                # 清理器用的是 manager 内存配置，必须 reload 才能生效。
                await manager.refresh_agent(agent_id)
                logger.info("Patched sandbox workspace config for %s (fuse+root)", agent_id)
        except Exception:
            logger.exception("Failed to seed sandbox config for %s", agent_id)


class TrainingStudioPlugin(StudioPlugin):
    """挂载 ark-agentic Studio 到 /studio。"""


class MeetingReminderPushPlugin(BasePlugin):
    """项目启动后定时推送路洋组织的会议提醒。"""

    name = "meeting_reminder_push"

    def __init__(self) -> None:
        self._task: asyncio.Task[None] | None = None

    def is_enabled(self) -> bool:
        return env_flag("MEETING_REMINDER_PUSH_ENABLED", default=True)

    async def start(self, ctx: Any) -> None:
        notifications = getattr(ctx, "notifications", None)
        if notifications is None:
            logger.warning("Meeting reminder push skipped: notifications plugin is not enabled")
            return None

        interval = int(os.getenv("MEETING_REMINDER_INTERVAL_SECONDS", "300"))
        organizer = os.getenv("MEETING_REMINDER_ORGANIZER", "路洋")
        user_id = os.getenv("MEETING_NOTIFICATION_USER_ID", "training-demo-user")

        self._task = asyncio.create_task(
            self._run_loop(
                notifications.service,
                interval=max(10, interval),
                organizer=organizer,
                user_id=user_id,
            ),
            name="meeting-reminder-push",
        )
        logger.info(
            "Meeting reminder push started organizer=%s interval=%ss user_id=%s",
            organizer,
            interval,
            user_id,
        )
        return None

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with suppress(asyncio.CancelledError):
            await self._task
        self._task = None

    async def _run_loop(
        self,
        notifications_service: Any,
        *,
        interval: int,
        organizer: str,
        user_id: str,
    ) -> None:
        while True:
            await self._push_once(
                notifications_service,
                organizer=organizer,
                user_id=user_id,
            )
            await asyncio.sleep(interval)

    async def _push_once(
        self,
        notifications_service: Any,
        *,
        organizer: str,
        user_id: str,
    ) -> None:
        reminders = store.list_reservations(status="booked", organizer=organizer)
        if not reminders:
            logger.debug("Meeting reminder push: no reminders for organizer=%s", organizer)
            return

        payloads = build_meeting_notifications(
            reminders,
            user_id=user_id,
            organizer=organizer,
            job_id=self.name,
        )
        result = await notifications_service.broadcast(payloads)
        logger.info(
            "Meeting reminder push delivered count=%d pushed=%d stored=%d",
            len(payloads),
            result.get("pushed", 0),
            result.get("stored", 0),
        )
