from __future__ import annotations

import json
from datetime import datetime

import pytest

from egis_training_agent.service.meeting_store import MeetingStore


def test_reserve_and_conflict(tmp_path):
    store = MeetingStore(tmp_path / "meetings.json")
    reservation = store.reserve_room(
        title="培训排期",
        room_id="room-a101",
        date="2026-06-23",
        start_time="10:00",
        end_time="11:00",
        organizer="张三",
        attendees=["李四"],
    )

    assert reservation["room_name"] == "A101 培训室"
    assert store.list_rooms(
        date="2026-06-23",
        start_time="10:30",
        end_time="11:30",
    )[0]["available"] is False

    with pytest.raises(ValueError, match="already booked"):
        store.reserve_room(
            title="冲突会议",
            room_id="room-a101",
            date="2026-06-23",
            start_time="10:30",
            end_time="11:30",
            organizer="王五",
        )


def test_cancel_and_reminders(tmp_path):
    store = MeetingStore(tmp_path / "meetings.json")
    reservation = store.reserve_room(
        title="提醒测试",
        room_id="room-b203",
        date="2026-06-23",
        start_time="10:20",
        end_time="10:50",
        organizer="张三",
    )

    reminders = store.get_reminders(
        within_minutes=30,
        organizer="张三",
        now=datetime.fromisoformat("2026-06-23T10:00:00"),
    )
    assert [item["id"] for item in reminders] == [reservation["id"]]

    deleted = store.cancel_reservation(reservation["id"], reason="改期")
    assert deleted["id"] == reservation["id"]
    assert store.list_reservations() == []
    assert store.get_reminders(
        within_minutes=30,
        organizer="张三",
        now=datetime.fromisoformat("2026-06-23T10:00:00"),
    ) == []


def test_legacy_cancelled_records_are_pruned(tmp_path):
    data_file = tmp_path / "meetings.json"
    data_file.write_text(
        json.dumps(
            {
                "rooms": [
                    {
                        "id": "room-b203",
                        "name": "B203 研讨室",
                        "floor": "2F",
                        "location": "培训中心西区",
                        "capacity": 8,
                        "equipment": ["白板"],
                        "status": "active",
                    }
                ],
                "reservations": [
                    {
                        "id": "mtg-old-cancelled",
                        "title": "旧取消记录",
                        "room_id": "room-b203",
                        "room_name": "B203 研讨室",
                        "date": "2026-06-23",
                        "start_time": "10:00",
                        "end_time": "11:00",
                        "organizer": "张三",
                        "attendees": [],
                        "reminder_minutes": 15,
                        "status": "cancelled",
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    store = MeetingStore(data_file)
    assert store.list_reservations() == []
    reservation = store.reserve_room(
        title="重新预定",
        room_id="room-b203",
        date="2026-06-23",
        start_time="10:00",
        end_time="11:00",
        organizer="张三",
    )

    assert reservation["title"] == "重新预定"
    persisted = json.loads(data_file.read_text(encoding="utf-8"))
    assert [item["id"] for item in persisted["reservations"]] == [reservation["id"]]
