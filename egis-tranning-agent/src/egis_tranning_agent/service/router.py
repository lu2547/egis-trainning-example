"""HTTP APIs for meeting data."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .meeting_store import store


router = APIRouter(prefix="/meeting", tags=["meeting"])


class ReservationCreate(BaseModel):
    title: str
    room_id: str
    date: str
    start_time: str
    end_time: str
    organizer: str
    attendees: list[str] = Field(default_factory=list)
    reminder_minutes: int = 15


class ReservationCancel(BaseModel):
    reason: str = ""


@router.get("/rooms")
async def list_rooms(
    date: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    capacity: int | None = None,
    equipment: list[str] | None = Query(default=None),
) -> dict[str, Any]:
    return {
        "rooms": store.list_rooms(
            date=date,
            start_time=start_time,
            end_time=end_time,
            capacity=capacity,
            equipment=equipment,
        )
    }


@router.get("/reservations")
async def list_reservations(
    date: str | None = None,
    room_id: str | None = None,
    organizer: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    return {
        "reservations": store.list_reservations(
            date=date,
            room_id=room_id,
            organizer=organizer,
            status=status,
        )
    }


@router.post("/reservations")
async def reserve_room(payload: ReservationCreate) -> dict[str, Any]:
    try:
        reservation = store.reserve_room(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"reservation": reservation}


@router.delete("/reservations/{reservation_id}")
async def cancel_reservation(reservation_id: str, payload: ReservationCancel | None = None) -> dict[str, Any]:
    try:
        reservation = store.cancel_reservation(
            reservation_id,
            reason=payload.reason if payload else "",
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"reservation": reservation}


@router.get("/reminders")
async def get_reminders(
    within_minutes: int = 30,
    organizer: str | None = None,
) -> dict[str, Any]:
    return {
        "reminders": store.get_reminders(
            within_minutes=within_minutes,
            organizer=organizer,
        )
    }
