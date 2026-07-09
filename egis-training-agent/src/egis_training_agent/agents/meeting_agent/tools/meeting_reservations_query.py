"""查询会议预定记录，可按日期、会议室、组织人和状态过滤。"""

from __future__ import annotations

from typing import Any

from ark_agentic.core.tools.base import AgentTool, ToolParameter
from ark_agentic.core.types import AgentToolResult, ToolCall

from egis_training_agent.service.meeting_store import store


class MeetingReservationQueryTool(AgentTool):
    """查询会议预定记录，可按日期、会议室、组织人和状态过滤。"""

    name = "meeting_reservations_query"
    description = "查询会议预定记录，可按日期、会议室、组织人和状态过滤。"
    visibility = "always"
    parameters = [
        ToolParameter(name="date", type="string", description="会议日期，格式 YYYY-MM-DD。", required=False),
        ToolParameter(name="room_id", type="string", description="会议室 ID。", required=False),
        ToolParameter(name="organizer", type="string", description="组织人姓名或关键词。", required=False),
        ToolParameter(name="status", type="string", description="状态：booked。删除后的预约不会保留记录。", required=False, enum=["booked"]),
    ]

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        args = tool_call.arguments
        reservations = store.list_reservations(
            date=args.get("date") or None,
            room_id=args.get("room_id") or None,
            organizer=args.get("organizer") or None,
            status=args.get("status") or None,
        )
        return AgentToolResult.json_result(tool_call.id, {"reservations": reservations})
