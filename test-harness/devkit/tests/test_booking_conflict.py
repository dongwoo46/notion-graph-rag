"""예약 충돌 로직 단위 테스트 (core 로직 — 저장소/웹 없이 순수 함수 검증)."""
from datetime import datetime

from meeting_room.models import Booking
from meeting_room.services import has_conflict, overlaps


def _dt(hour: int) -> datetime:
    return datetime(2026, 6, 4, hour, 0)


def _booking(room_id: int, start: int, end: int, bid: int = 1) -> Booking:
    return Booking(
        id=bid,
        room_id=room_id,
        title="기존 예약",
        start_time=_dt(start),
        end_time=_dt(end),
        organizer="기존",
    )


def test_overlap_true_when_ranges_intersect():
    assert overlaps(_dt(10), _dt(12), _dt(11), _dt(13)) is True


def test_no_overlap_when_touching_boundary():
    # 앞 예약 end == 뒤 예약 start → 충돌 아님
    assert overlaps(_dt(10), _dt(11), _dt(11), _dt(12)) is False


def test_conflict_in_same_room():
    existing = [_booking(room_id=1, start=10, end=12)]
    assert has_conflict(existing, room_id=1, start_time=_dt(11), end_time=_dt(13)) is True


def test_no_conflict_in_different_room():
    existing = [_booking(room_id=1, start=10, end=12)]
    assert has_conflict(existing, room_id=2, start_time=_dt(10), end_time=_dt(12)) is False


def test_no_conflict_when_adjacent_in_same_room():
    existing = [_booking(room_id=1, start=10, end=11)]
    assert has_conflict(existing, room_id=1, start_time=_dt(11), end_time=_dt(12)) is False
