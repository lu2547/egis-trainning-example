"""查询会议室列表，并可按日期、时间、容量和设备筛选可用会议室。"""

from __future__ import annotations

from typing import Any

from ark_agentic.core.tools.base import AgentTool, ToolParameter
from ark_agentic.core.types import AgentToolResult, ToolCall

from egis_tranning_agent.service.meeting_store import store


class MeetingRoomSearchTool(AgentTool):
    """查询会议室列表，并可按日期、时间、容量和设备筛选可用会议室。"""

    name = "meeting_room_search"
    description = "查询会议室列表，并可按日期、时间、容量和设备筛选可用会议室。"
    visibility = "always"
    parameters = [
        ToolParameter(name="date", type="string", description="会议日期，格式 YYYY-MM-DD；为空则只查会议室基础信息。", required=False),
        ToolParameter(name="start_time", type="string", description="开始时间，格式 HH:mm。", required=False),
        ToolParameter(name="end_time", type="string", description="结束时间，格式 HH:mm。", required=False),
        ToolParameter(name="capacity", type="integer", description="最小容量。", required=False),
        ToolParameter(
            name="equipment",
            type="array",
            description="需要的设备列表，例如 ['投影', '视频会议']。",
            required=False,
            items={"type": "string"},
        ),
    ]

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        args = tool_call.arguments
        rooms = store.list_rooms(
            date=args.get("date") or None,
            start_time=args.get("start_time") or None,
            end_time=args.get("end_time") or None,
            capacity=args.get("capacity"),
            equipment=args.get("equipment") or [],
        )
        return AgentToolResult.json_result(tool_call.id, {"rooms": rooms})
