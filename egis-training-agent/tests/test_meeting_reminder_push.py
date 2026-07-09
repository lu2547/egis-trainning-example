from __future__ import annotations

from egis_training_agent.service.meeting_reminder_push import build_meeting_notifications


def test_build_meeting_notifications_for_luyang():
    notifications = build_meeting_notifications(
        [
            {
                "id": "mtg-1",
                "title": "AI培训",
                "room_name": "A101 培训室",
                "date": "2026-06-22",
                "start_time": "09:00",
                "end_time": "10:00",
                "organizer": "路洋",
            }
        ],
        user_id="training-demo-user",
        organizer="路洋",
    )

    assert len(notifications) == 1
    assert notifications[0].agent_id == "meeting_agent"
    assert notifications[0].user_id == "training-demo-user"
    assert notifications[0].priority == "normal"
    assert "路洋的会议安排提醒" == notifications[0].title
    assert "AI培训" in notifications[0].body
