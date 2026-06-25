"""Meeting agent tools."""

from .meeting_reminders import MeetingReminderTool
from .meeting_reservation_cancel import MeetingReservationCancelTool
from .meeting_reservations_query import MeetingReservationQueryTool
from .meeting_room_reserve import MeetingRoomReserveTool
from .meeting_room_search import MeetingRoomSearchTool


def create_meeting_agent_tools() -> list:
    return [
        MeetingRoomSearchTool(),
        MeetingReservationQueryTool(),
        MeetingRoomReserveTool(),
        MeetingReservationCancelTool(),
        MeetingReminderTool(),
    ]


__all__ = ["create_meeting_agent_tools"]
