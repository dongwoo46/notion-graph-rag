"""Unit tests for the framework-free domain layer.

TDD: conflict predicates first, then validate_time_range (injectable now),
then Store basics. All datetimes are UTC timezone-aware. Each Store test
uses a fresh Store() for isolation.
"""
from datetime import datetime, timedelta, timezone

import pytest

from meeting_room.conflict import has_conflict, overlaps
from meeting_room.models import Booking, BookingCreate
from meeting_room.store import (
    Store,
    TimeRangeError,
    validate_time_range,
)


# Fixed reference instants (UTC aware). Far-future so they never collide
# with wall-clock "now" used as a default elsewhere.
T0 = datetime(2030, 1, 1, 9, 0, tzinfo=timezone.utc)
H = timedelta(hours=1)


def _booking(bid: int, room_id: int, start: datetime, end: datetime) -> Booking:
    return Booking(
        id=bid,
        room_id=room_id,
        title="t",
        start_time=start,
        end_time=end,
        organizer="o",
    )


# --------------------------------------------------------------------------
# overlaps() — half-open [start, end)
# --------------------------------------------------------------------------

def test_overlaps_full_overlap_identical():
    assert overlaps(T0, T0 + 2 * H, T0, T0 + 2 * H) is True


def test_overlaps_partial_overlap():
    # a: 09-11, b: 10-12
    assert overlaps(T0, T0 + 2 * H, T0 + H, T0 + 3 * H) is True


def test_overlaps_containment():
    # a contains b: a 09-12, b 10-11
    assert overlaps(T0, T0 + 3 * H, T0 + H, T0 + 2 * H) is True
    # b contains a (symmetry)
    assert overlaps(T0 + H, T0 + 2 * H, T0, T0 + 3 * H) is True


def test_overlaps_touching_is_not_conflict():
    # a ends exactly when b starts: 09-10 / 10-11 -> no overlap
    assert overlaps(T0, T0 + H, T0 + H, T0 + 2 * H) is False
    # reverse touch
    assert overlaps(T0 + H, T0 + 2 * H, T0, T0 + H) is False


def test_overlaps_fully_separate():
    # a: 09-10, b: 11-12
    assert overlaps(T0, T0 + H, T0 + 2 * H, T0 + 3 * H) is False


# --------------------------------------------------------------------------
# has_conflict() — existing assumed already same-room filtered by caller
# --------------------------------------------------------------------------

def test_has_conflict_empty_existing():
    assert has_conflict(T0, T0 + H, []) is False


def test_has_conflict_true_when_one_overlaps():
    existing = [
        _booking(1, 1, T0 + 5 * H, T0 + 6 * H),  # separate
        _booking(2, 1, T0 + H, T0 + 3 * H),       # overlaps 09-11 new
    ]
    assert has_conflict(T0, T0 + 2 * H, existing) is True


def test_has_conflict_false_when_only_touching():
    existing = [
        _booking(1, 1, T0 + H, T0 + 2 * H),  # touches at T0+H
        _booking(2, 1, T0 - H, T0),          # touches at T0
    ]
    assert has_conflict(T0, T0 + H, existing) is False


# --------------------------------------------------------------------------
# validate_time_range() — injectable now
# --------------------------------------------------------------------------

def test_validate_time_range_ok_future():
    now = T0
    # entirely in the future relative to now
    validate_time_range(T0 + H, T0 + 2 * H, now)  # must not raise


def test_validate_time_range_inverted_raises():
    now = T0
    with pytest.raises(TimeRangeError):
        validate_time_range(T0 + 2 * H, T0 + H, now)


def test_validate_time_range_zero_length_raises():
    now = T0
    with pytest.raises(TimeRangeError):
        validate_time_range(T0 + H, T0 + H, now)  # end == start


def test_validate_time_range_past_start_raises():
    now = T0 + 10 * H
    with pytest.raises(TimeRangeError):
        validate_time_range(T0, T0 + H, now)  # start < now


# --------------------------------------------------------------------------
# Store — seed rooms, id monotonicity, ordering, delete
# --------------------------------------------------------------------------

def test_store_seeds_three_rooms_sorted():
    store = Store()
    rooms = store.list_rooms()
    assert [r.name for r in rooms] == ["회의실 A", "회의실 B", "회의실 C"]
    assert [r.capacity for r in rooms] == [4, 8, 12]
    # ids strictly ascending
    ids = [r.id for r in rooms]
    assert ids == sorted(ids)
    assert len(set(ids)) == 3


def test_store_get_room():
    store = Store()
    first = store.list_rooms()[0]
    assert store.get_room(first.id) == first
    assert store.get_room(99999) is None


def test_store_add_room_assigns_next_id():
    store = Store()
    before = store.list_rooms()
    new = store.add_room("회의실 D", 6)
    assert new.id > max(r.id for r in before)
    assert store.get_room(new.id) == new


def test_store_add_booking_monotonic_ids():
    store = Store()
    b1 = store.add_booking(
        BookingCreate(room_id=1, title="a", start_time=T0, end_time=T0 + H, organizer="o")
    )
    b2 = store.add_booking(
        BookingCreate(room_id=1, title="b", start_time=T0 + 2 * H, end_time=T0 + 3 * H, organizer="o")
    )
    assert b2.id > b1.id


def test_store_list_bookings_filter_and_sort():
    store = Store()
    store.add_booking(
        BookingCreate(room_id=1, title="a", start_time=T0, end_time=T0 + H, organizer="o")
    )
    store.add_booking(
        BookingCreate(room_id=2, title="b", start_time=T0, end_time=T0 + H, organizer="o")
    )
    store.add_booking(
        BookingCreate(room_id=1, title="c", start_time=T0 + 2 * H, end_time=T0 + 3 * H, organizer="o")
    )
    room1 = store.list_bookings(room_id=1)
    assert [b.room_id for b in room1] == [1, 1]
    assert [b.id for b in room1] == sorted(b.id for b in room1)
    all_b = store.list_bookings()
    assert len(all_b) == 3
    assert [b.id for b in all_b] == sorted(b.id for b in all_b)


def test_store_get_booking():
    store = Store()
    b = store.add_booking(
        BookingCreate(room_id=1, title="a", start_time=T0, end_time=T0 + H, organizer="o")
    )
    assert store.get_booking(b.id) == b
    assert store.get_booking(99999) is None


def test_store_delete_booking_true_then_false():
    store = Store()
    b = store.add_booking(
        BookingCreate(room_id=1, title="a", start_time=T0, end_time=T0 + H, organizer="o")
    )
    assert store.delete_booking(b.id) is True
    assert store.delete_booking(b.id) is False
    assert store.get_booking(b.id) is None


# --------------------------------------------------------------------------
# Model normalization — aware -> UTC; naive rejected
# --------------------------------------------------------------------------

def test_booking_normalizes_offset_to_utc():
    kst = timezone(timedelta(hours=9))
    b = Booking(
        id=1,
        room_id=1,
        title="t",
        start_time=datetime(2030, 1, 1, 18, 0, tzinfo=kst),  # == 09:00 UTC
        end_time=datetime(2030, 1, 1, 19, 0, tzinfo=kst),
        organizer="o",
    )
    assert b.start_time == T0
    assert b.start_time.tzinfo == timezone.utc


def test_booking_create_rejects_naive_datetime():
    with pytest.raises(Exception):
        BookingCreate(
            room_id=1,
            title="t",
            start_time=datetime(2030, 1, 1, 9, 0),  # naive
            end_time=datetime(2030, 1, 1, 10, 0),
            organizer="o",
        )
