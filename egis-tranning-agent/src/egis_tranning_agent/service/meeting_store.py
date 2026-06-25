"""JSON-backed meeting room service."""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import RLock
from typing import Any


DEFAULT_ROOMS: list[dict[str, Any]] = [
    {
        "id": "room-a101",
        "name": "A101 培训室",
        "floor": "1F",
        "location": "培训中心东区",
        "capacity": 18,
        "equipment": ["投影", "白板", "视频会议"],
        "status": "active",
    },
    {
        "id": "room-b203",
        "name": "B203 研讨室",
        "floor": "2F",
        "location": "培训中心西区",
        "capacity": 8,
        "equipment": ["白板", "电视"],
        "status": "active",
    },
    {
        "id": "room-c305",
        "name": "C305 大会议室",
        "floor": "3F",
        "location": "总部办公区",
        "capacity": 36,
        "equipment": ["投影", "视频会议", "电话会议", "白板"],
        "status": "active",
    },
    {
        "id": "room-d401",
        "name": "D401 董事会议室",
        "floor": "4F",
        "location": "总部办公区",
        "capacity": 14,
        "equipment": ["视频会议", "电子白板", "电话会议"],
        "status": "active",
    },
]


@dataclass(frozen=True)
class MeetingInterval:
    start: datetime
    end: datetime


class MeetingStore:
    """Stores rooms and reservations in one JSON file."""

    def __init__(self, data_file: str | Path | None = None) -> None:
        if data_file is None:
            data_file = os.getenv("MEETING_DATA_FILE", "data/meeting_data.json")
        self.data_file = Path(data_file)
        if not self.data_file.is_absolute():
            self.data_file = Path.cwd() / self.data_file
        self._lock = RLock()
        self._ensure_file()

    def list_rooms(
        self,
        *,
        date: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        capacity: int | None = None,
        equipment: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        data = self._read()
        interval = self._interval(date, start_time, end_time) if date and start_time and end_time else None
        reservations = data["reservations"]
        equipment_set = {item for item in equipment or [] if item}

        rooms: list[dict[str, Any]] = []
        for room in data["rooms"]:
            if room.get("status") != "active":
                continue
            if capacity and int(room.get("capacity", 0)) < capacity:
                continue
            if equipment_set and not equipment_set.issubset(set(room.get("equipment", []))):
                continue

            enriched = dict(room)
            enriched["available"] = True if interval else None
            if interval:
                conflicts = [
                    r for r in reservations
                    if r.get("room_id") == room["id"]
                    and r.get("status") == "booked"
                    and self._overlaps(interval, self._reservation_interval(r))
                ]
                enriched["available"] = len(conflicts) == 0
                enriched["conflicts"] = conflicts
            rooms.append(enriched)
        return rooms

    def list_reservations(
        self,
        *,
        date: str | None = None,
        room_id: str | None = None,
        organizer: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        data = self._read()
        rooms = {room["id"]: room for room in data["rooms"]}
        result = []
        for item in data["reservations"]:
            if date and item.get("date") != date:
                continue
            if room_id and item.get("room_id") != room_id:
                continue
            if organizer and organizer not in item.get("organizer", ""):
                continue
            if status and item.get("status") != status:
                continue
            enriched = dict(item)
            enriched["room"] = rooms.get(item["room_id"])
            result.append(enriched)
        return sorted(result, key=lambda r: (r.get("date", ""), r.get("start_time", "")))

    def reserve_room(
        self,
        *,
        title: str,
        room_id: str,
        date: str,
        start_time: str,
        end_time: str,
        organizer: str,
        attendees: list[str] | None = None,
        reminder_minutes: int = 15,
    ) -> dict[str, Any]:
        if not title.strip():
            raise ValueError("title is required")
        if not organizer.strip():
            raise ValueError("organizer is required")
        interval = self._interval(date, start_time, end_time)
        if interval.end <= interval.start:
            raise ValueError("end_time must be after start_time")

        with self._lock:
            data = self._read()
            room = next((r for r in data["rooms"] if r["id"] == room_id and r.get("status") == "active"), None)
            if room is None:
                raise ValueError(f"room not found or inactive: {room_id}")

            conflicts = [
                r for r in data["reservations"]
                if r.get("room_id") == room_id
                and r.get("status") == "booked"
                and self._overlaps(interval, self._reservation_interval(r))
            ]
            if conflicts:
                names = ", ".join(f"{c['title']}({c['start_time']}-{c['end_time']})" for c in conflicts)
                raise ValueError(f"room is already booked: {names}")

            now = datetime.now(timezone.utc).isoformat()
            reservation = {
                "id": f"mtg-{uuid.uuid4().hex[:10]}",
                "title": title.strip(),
                "room_id": room_id,
                "room_name": room["name"],
                "date": date,
                "start_time": start_time,
                "end_time": end_time,
                "organizer": organizer.strip(),
                "attendees": attendees or [],
                "reminder_minutes": reminder_minutes,
                "status": "booked",
                "created_at": now,
                "updated_at": now,
            }
            data["reservations"].append(reservation)
            self._write(data)
            return dict(reservation)

    def cancel_reservation(self, reservation_id: str, *, reason: str = "") -> dict[str, Any]:
        with self._lock:
            data = self._read()
            for index, item in enumerate(data["reservations"]):
                if item["id"] == reservation_id:
                    deleted = dict(item)
                    data["reservations"].pop(index)
                    self._write(data)
                    return deleted
        raise ValueError(f"reservation not found: {reservation_id}")

    def get_reminders(
        self,
        *,
        within_minutes: int = 30,
        organizer: str | None = None,
        now: datetime | None = None,
    ) -> list[dict[str, Any]]:
        now = now or datetime.now()
        if now.tzinfo is not None:
            now = now.replace(tzinfo=None)
        until = now + timedelta(minutes=within_minutes)

        reminders = []
        for item in self.list_reservations(status="booked"):
            if organizer and organizer not in item.get("organizer", ""):
                continue
            start = self._reservation_interval(item).start
            if now <= start <= until:
                minutes_left = max(0, int((start - now).total_seconds() // 60))
                reminder = dict(item)
                reminder["minutes_left"] = minutes_left
                reminders.append(reminder)
        return reminders

    def _ensure_file(self) -> None:
        with self._lock:
            self.data_file.parent.mkdir(parents=True, exist_ok=True)
            if self.data_file.exists():
                return
            self._write({"rooms": DEFAULT_ROOMS, "reservations": []})

    def _read(self) -> dict[str, Any]:
        with self._lock:
            with self.data_file.open("r", encoding="utf-8") as f:
                data = json.load(f)
            data.setdefault("rooms", DEFAULT_ROOMS)
            data.setdefault("reservations", [])
            active_reservations = [
                item for item in data["reservations"]
                if item.get("status", "booked") == "booked"
            ]
            if len(active_reservations) != len(data["reservations"]):
                data["reservations"] = active_reservations
                self._write(data)
            return data

    def _write(self, data: dict[str, Any]) -> None:
        with self._lock:
            self.data_file.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.data_file.with_suffix(".tmp")
            with tmp.open("w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            tmp.replace(self.data_file)

    @staticmethod
    def _interval(date: str, start_time: str, end_time: str) -> MeetingInterval:
        start = datetime.fromisoformat(f"{date}T{start_time}:00")
        end = datetime.fromisoformat(f"{date}T{end_time}:00")
        return MeetingInterval(start=start, end=end)

    @staticmethod
    def _reservation_interval(item: dict[str, Any]) -> MeetingInterval:
        return MeetingStore._interval(item["date"], item["start_time"], item["end_time"])

    @staticmethod
    def _overlaps(left: MeetingInterval, right: MeetingInterval) -> bool:
        return left.start < right.end and right.start < left.end


store = MeetingStore()
