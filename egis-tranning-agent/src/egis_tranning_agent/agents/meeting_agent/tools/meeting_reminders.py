"""查询即将开始的会议提醒。"""

from __future__ import annotations

from typing import Any

from ark_agentic.core.tools.base import AgentTool, ToolParameter
from ark_agentic.core.types import AgentToolResult, ToolCall

from egis_tranning_agent.service.meeting_store import store


class MeetingReminderTool(AgentTool):
    """查询即将开始的会议提醒。"""

    name = "meeting_reminders"
    description = "查询即将开始的会议提醒。"
    visibility = "always"
    parameters = [
        ToolParameter(name="within_minutes", type="integer", description="未来多少分钟内的会议，默认 30。", required=False, default=30),
        ToolParameter(name="organizer", type="string", description="按组织人过滤。", required=False),
    ]

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        args = tool_call.arguments
        reminders = store.get_reminders(
            within_minutes=int(args.get("within_minutes") or 30),
            organizer=args.get("organizer") or None,
        )
        return AgentToolResult.json_result(tool_call.id, {"reminders": reminders})
