"""Meeting reminder notification helpers."""

from __future__ import annotations

from typing import Any

from ark_agentic.plugins.notifications.models import Notification


def build_meeting_notifications(
    reminders: list[dict[str, Any]],
    *,
    user_id: str,
    organizer: str,
    job_id: str = "meeting_reminder_push",
) -> list[Notification]:
    """Convert meeting reminders to ark notification payloads."""
    notifications: list[Notification] = []
    for item in reminders:
        title = f"{organizer}的会议安排提醒"
        body = (
            f"会议 **{item.get('title', '未命名会议')}** 已在会议安排中。\n\n"
            f"- 会议室：{item.get('room_name', '')}\n"
            f"- 时间：{item.get('date', '')} {item.get('start_time', '')}-{item.get('end_time', '')}\n"
            f"- 组织人：{item.get('organizer', '')}"
        )
        notifications.append(
            Notification(
                user_id=user_id,
                agent_id="meeting_agent",
                job_id=job_id,
                title=title,
                body=body,
                data={"reservation": item},
                priority="normal",
            )
        )
    return notifications
