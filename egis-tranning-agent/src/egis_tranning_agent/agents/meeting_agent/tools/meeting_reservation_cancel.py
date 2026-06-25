"""删除会议预定记录。删除后该预约会从 JSON 数据中移除。"""

from __future__ import annotations

from typing import Any

from ark_agentic.core.tools.base import AgentTool, ToolParameter
from ark_agentic.core.types import AgentToolResult, ToolCall

from egis_tranning_agent.service.meeting_store import store


class MeetingReservationCancelTool(AgentTool):
    """删除会议预定记录。删除后该预约会从 JSON 数据中移除。"""

    name = "meeting_reservation_cancel"
    description = "删除会议预定记录。删除后该预约会从 JSON 数据中移除。"
    visibility = "always"
    parameters = [
        ToolParameter(name="reservation_id", type="string", description="会议预约编号。"),
        ToolParameter(name="reason", type="string", description="取消原因。", required=False),
    ]

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        args = tool_call.arguments
        try:
            reservation = store.cancel_reservation(
                str(args.get("reservation_id", "")),
                reason=str(args.get("reason", "")),
            )
        except Exception as exc:
            return AgentToolResult.error_result(tool_call.id, str(exc))
        return AgentToolResult.json_result(tool_call.id, {"reservation": reservation})
