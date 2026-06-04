"""Framework-free booking conflict predicates.

Half-open interval semantics `[start, end)`: two intervals conflict iff
`a_start < b_end AND b_start < a_end`. Touching (prev.end == next.start) is
NOT a conflict. No FastAPI / router imports.
"""
from __future__ import annotations

from datetime import datetime
from typing import Iterable

from .models import Booking


def overlaps(
    a_start: datetime,
    a_end: datetime,
    b_start: datetime,
    b_end: datetime,
) -> bool:
    """True iff the half-open intervals [a_start, a_end) and [b_start, b_end)
    overlap. Touching endpoints do not overlap."""
    return a_start < b_end and b_start < a_end


def has_conflict(
    new_start: datetime,
    new_end: datetime,
    existing: Iterable[Booking],
) -> bool:
    """True iff any booking in `existing` overlaps [new_start, new_end).

    `existing` is assumed to already be filtered to the relevant room by the
    caller (room filtering is the caller's responsibility).
    """
    for booking in existing:
        if overlaps(new_start, new_end, booking.start_time, booking.end_time):
            return True
    return False
