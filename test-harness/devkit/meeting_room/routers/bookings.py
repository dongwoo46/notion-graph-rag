"""예약 라우터 (완충실).

계약:
  POST   /bookings            BookingCreate -> Booking (201)   404 회의실없음 / 409 충돌
  GET    /bookings?room_id=   -> list[Booking]
  DELETE /bookings/{id}       -> 204                            404 예약없음
"""
from fastapi import APIRouter, HTTPException, Query, status

from .. import storage
from ..models import Booking, BookingCreate
from ..services import has_conflict

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=Booking, status_code=status.HTTP_201_CREATED)
def create_booking(payload: BookingCreate) -> Booking:
    if storage.get_room(payload.room_id) is None:
        raise HTTPException(status_code=404, detail="room not found")

    existing = storage.list_bookings(room_id=payload.room_id)
    if has_conflict(existing, payload.room_id, payload.start_time, payload.end_time):
        raise HTTPException(status_code=409, detail="time slot already booked")

    return storage.add_booking(
        room_id=payload.room_id,
        title=payload.title,
        start_time=payload.start_time,
        end_time=payload.end_time,
        organizer=payload.organizer,
    )


@router.get("", response_model=list[Booking])
def list_bookings(room_id: int | None = Query(default=None)) -> list[Booking]:
    return storage.list_bookings(room_id=room_id)


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(booking_id: int) -> None:
    if not storage.delete_booking(booking_id):
        raise HTTPException(status_code=404, detail="booking not found")
