"""预定会议室。必须在 meeting_booking skill 指导下使用。"""

from __future__ import annotations

from typing import Any

from ark_agentic.core.tools.base import AgentTool, ToolParameter
from ark_agentic.core.types import AgentToolResult, ToolCall

from egis_tranning_agent.service.meeting_store import store


class MeetingRoomReserveTool(AgentTool):
    """预定会议室。必须在 meeting_booking skill 指导下使用。"""

    name = "meeting_room_reserve"
    description = "预定会议室。必须在 meeting_booking skill 指导下使用。"
    visibility = "always"
    parameters = [
        ToolParameter(name="title", type="string", description="会议主题。"),
        ToolParameter(name="room_id", type="string", description="会议室 ID。"),
        ToolParameter(name="date", type="string", description="会议日期，格式 YYYY-MM-DD。"),
        ToolParameter(name="start_time", type="string", description="开始时间，格式 HH:mm。"),
        ToolParameter(name="end_time", type="string", description="结束时间，格式 HH:mm。"),
        ToolParameter(name="organizer", type="string", description="组织人。"),
        ToolParameter(
            name="attendees",
            type="array",
            description="参会人列表。",
            required=False,
            items={"type": "string"},
        ),
        ToolParameter(name="reminder_minutes", type="integer", description="提前提醒分钟数，默认 15。", required=False, default=15),
    ]

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        args = tool_call.arguments
        try:
            reservation = store.reserve_room(
                title=args.get("title", ""),
                room_id=args.get("room_id", ""),
                date=args.get("date", ""),
                start_time=args.get("start_time", ""),
                end_time=args.get("end_time", ""),
                organizer=args.get("organizer", ""),
                attendees=args.get("attendees") or [],
                reminder_minutes=int(args.get("reminder_minutes") or 15),
            )
        except Exception as exc:
            return AgentToolResult.error_result(tool_call.id, str(exc))
        return AgentToolResult.json_result(tool_call.id, {"reservation": reservation})
