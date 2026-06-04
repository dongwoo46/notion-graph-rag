"""Bookings router. Thin web layer: it only orchestrates Store/conflict calls
and maps domain signals to HTTP status codes. No conflict/overlap math here.

Final paths (no trailing slash):
  POST   /bookings
  GET    /bookings?room_id=
  DELETE /bookings/{booking_id}

Error precedence for POST (spec): 422 (validation: empty/inversion/past/type)
-> 404 (room not found) -> 409 (conflict). Pydantic handles empty/type 422 at
the request boundary; inversion/past come from validate_time_range and are
remapped to 422 here.
"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response

from ..conflict import has_conflict
from ..dependencies import get_now, get_store
from ..models import Booking, BookingCreate
from ..store import Store, TimeRangeError, validate_time_range

router = APIRouter()


@router.post("/bookings", status_code=201, response_model=Booking)
def create_booking(
    data: BookingCreate,
    store: Store = Depends(get_store),
    now: datetime = Depends(get_now),
) -> Booking:
    # 1. Time-range validation (inversion / past) -> 422. Before room/conflict.
    try:
        validate_time_range(data.start_time, data.end_time, now)
    except TimeRangeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # 2. Room existence -> 404.
    if store.get_room(data.room_id) is None:
        raise HTTPException(status_code=404, detail="room not found")

    # 3. Conflict against live bookings of the same room -> 409.
    existing = store.list_bookings(room_id=data.room_id)
    if has_conflict(data.start_time, data.end_time, existing):
        raise HTTPException(status_code=409, detail="booking time conflict")

    # 4. Insert. # RACE: check-then-insert gap (single-writer assumption); see
    # Store.add_booking docstring for the remedy plan.
    return store.add_booking(data)


@router.get("/bookings", response_model=list[Booking])
def list_bookings(
    room_id: int | None = None,
    store: Store = Depends(get_store),
) -> list[Booking]:
    # Filter semantics: missing/empty room is a 200 empty list, not 404.
    return store.list_bookings(room_id=room_id)


@router.delete("/bookings/{booking_id}", status_code=204)
def delete_booking(
    booking_id: int,
    store: Store = Depends(get_store),
) -> Response:
    if not store.delete_booking(booking_id):
        raise HTTPException(status_code=404, detail="booking not found")
    return Response(status_code=204)
