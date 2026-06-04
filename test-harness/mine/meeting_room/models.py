"""Framework-free domain models (Pydantic v2).

No FastAPI / router imports. These models are the shared contract shape but
carry zero web-framework dependency, so the domain layer stays pure.

Time policy: all datetimes are UTC timezone-aware. Aware inputs with any
offset are normalized to UTC; naive datetimes are rejected (no naive/aware
mixing). Domain-invalid time conditions that depend on an injected "now"
(past-booking) live in the service layer (store.validate_time_range), not
here.
"""
from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator

NAME_FIELD = Field(min_length=1, max_length=200)


def _to_utc(value: datetime) -> datetime:
    """Normalize an aware datetime to UTC. Reject naive datetimes.

    Keeps the whole system on a single timezone convention so conflict
    comparisons never mix naive and aware instants.
    """
    if not isinstance(value, datetime):  # let pydantic handle non-datetime
        return value
    if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
        raise ValueError("datetime must be timezone-aware (UTC offset required)")
    return value.astimezone(timezone.utc)


class Room(BaseModel):
    id: int
    name: str = Field(min_length=1, max_length=200)
    capacity: int = Field(gt=0)


class Booking(BaseModel):
    id: int
    room_id: int
    title: str = Field(min_length=1, max_length=200)
    start_time: datetime
    end_time: datetime
    organizer: str = Field(min_length=1, max_length=200)

    @field_validator("start_time", "end_time")
    @classmethod
    def _normalize_utc(cls, value: datetime) -> datetime:
        return _to_utc(value)


class BookingCreate(BaseModel):
    """POST request model. No `id` — the store assigns it on insert."""

    room_id: int
    title: str = Field(min_length=1, max_length=200)
    start_time: datetime
    end_time: datetime
    organizer: str = Field(min_length=1, max_length=200)

    @field_validator("start_time", "end_time")
    @classmethod
    def _normalize_utc(cls, value: datetime) -> datetime:
        return _to_utc(value)
