"""In-memory Store + injectable-"now" time validation.

Framework-free (no FastAPI / router imports). The Store holds rooms/bookings
dicts plus monotonic id counters and is seeded with 3 rooms on init.

Responsibility boundary:
- `Store.add_booking` is a pure insert: it assigns an id and stores the row.
  It does NOT check time validity, room existence, or conflicts — the caller
  (router / service) is responsible for running those checks first, in the
  spec error precedence order (validation -> room exists -> conflict).
- `validate_time_range` signals time-inversion / past-booking violations so
  the caller can map them to HTTP 422. "now" is injected for determinism.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .models import Booking, BookingCreate, Room


class TimeRangeError(ValueError):
    """Domain signal for an invalid time range (inversion or past start).

    Callers map this to HTTP 422. `reason` is one of: "inverted", "past".
    """

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


def validate_time_range(start: datetime, end: datetime, now: datetime) -> None:
    """Raise TimeRangeError if the range is invalid.

    Invalid when:
    - `end <= start` (time inversion / zero-length) -> reason="inverted"
    - `start < now`  (past booking)                 -> reason="past"

    `now` MUST be passed explicitly by callers that need determinism (tests).
    Both `start`/`end` are expected UTC-aware (model-normalized).
    """
    if end <= start:
        raise TimeRangeError("inverted", "end_time must be after start_time")
    if start < now:
        raise TimeRangeError("past", "start_time must not be in the past")


class Store:
    """Single in-memory store. Single-writer assumption (no locks)."""

    def __init__(self) -> None:
        self._rooms: dict[int, Room] = {}
        self._bookings: dict[int, Booking] = {}
        self._room_seq: int = 0
        self._booking_seq: int = 0
        # Seed 3 rooms via the add_room path so id assignment stays consistent.
        self.add_room("회의실 A", 4)
        self.add_room("회의실 B", 8)
        self.add_room("회의실 C", 12)

    # ---- rooms ----------------------------------------------------------
    def add_room(self, name: str, capacity: int) -> Room:
        self._room_seq += 1
        room = Room(id=self._room_seq, name=name, capacity=capacity)
        self._rooms[room.id] = room
        return room

    def list_rooms(self) -> list[Room]:
        return [self._rooms[k] for k in sorted(self._rooms)]

    def get_room(self, room_id: int) -> Room | None:
        return self._rooms.get(room_id)

    # ---- bookings -------------------------------------------------------
    def list_bookings(self, room_id: int | None = None) -> list[Booking]:
        items = [self._bookings[k] for k in sorted(self._bookings)]
        if room_id is not None:
            items = [b for b in items if b.room_id == room_id]
        return items

    def get_booking(self, booking_id: int) -> Booking | None:
        return self._bookings.get(booking_id)

    def add_booking(self, data: BookingCreate) -> Booking:
        """Pure insert. Caller must have already validated time range, room
        existence, and conflict (see module docstring).

        # RACE: check-then-insert is not atomic; single-writer assumption.
        # Future: DB exclusion constraint / row lock / transaction.
        """
        self._booking_seq += 1
        booking = Booking(
            id=self._booking_seq,
            room_id=data.room_id,
            title=data.title,
            start_time=data.start_time,
            end_time=data.end_time,
            organizer=data.organizer,
        )
        self._bookings[booking.id] = booking
        return booking

    def delete_booking(self, booking_id: int) -> bool:
        """Hard delete. True if it existed, False otherwise."""
        return self._bookings.pop(booking_id, None) is not None
