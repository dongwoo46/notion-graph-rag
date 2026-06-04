"""예약 충돌 로직 (core·하중).

순수 함수로 유지한다 — 저장소/웹 계층에 의존하지 않고 models 만 import.
충돌 판정 규칙은 한 곳(여기)에서만 정의한다.
"""
from collections.abc import Iterable
from datetime import datetime

from .models import Booking


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    """반열림 구간 [start, end) 기준 겹침 판정.

    경계가 맞닿는 경우(앞 예약의 end == 뒤 예약의 start)는 충돌이 아니다.
    """
    return a_start < b_end and b_start < a_end


def has_conflict(
    existing: Iterable[Booking],
    room_id: int,
    start_time: datetime,
    end_time: datetime,
) -> bool:
    """같은 회의실에서 시간이 겹치는 기존 예약이 있으면 True."""
    for booking in existing:
        if booking.room_id != room_id:
            continue
        if overlaps(start_time, end_time, booking.start_time, booking.end_time):
            return True
    return False
