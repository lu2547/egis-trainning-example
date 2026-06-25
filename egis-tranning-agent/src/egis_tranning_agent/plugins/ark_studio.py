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

from egis_tranning_agent.service.meeting_reminder_push import build_meeting_notifications
from egis_tranning_agent.service.meeting_store import store

logger = logging.getLogger(__name__)


class TrainingNotificationsPlugin(NotificationsPlugin):
    """挂载 ark notifications REST/SSE 推送能力。"""


class TrainingSandboxPlugin(SandboxPlugin):
    """初始化 Studio 依赖的 sandbox 配置能力。"""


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
