"""인메모리 저장소 (완충실·교체 가능).

테스트 하네스용이라 DB 대신 프로세스 메모리에 보관한다. 시드 회의실을 제공하고
예약을 자동 증가 id 로 관리한다.
"""
from itertools import count

from .models import Booking, Room

_rooms: dict[int, Room] = {}
_bookings: dict[int, Booking] = {}
_booking_id_seq = count(1)


def _seed() -> None:
    rooms = [
        Room(id=1, name="대회의실", capacity=12),
        Room(id=2, name="소회의실 A", capacity=4),
        Room(id=3, name="포커스룸", capacity=2),
    ]
    for room in rooms:
        _rooms[room.id] = room


def reset() -> None:
    """테스트 격리용 — 저장소를 초기 상태로 되돌린다."""
    global _booking_id_seq
    _rooms.clear()
    _bookings.clear()
    _booking_id_seq = count(1)
    _seed()


def list_rooms() -> list[Room]:
    return list(_rooms.values())


def get_room(room_id: int) -> Room | None:
    return _rooms.get(room_id)


def list_bookings(room_id: int | None = None) -> list[Booking]:
    bookings = list(_bookings.values())
    if room_id is not None:
        bookings = [b for b in bookings if b.room_id == room_id]
    return bookings


def add_booking(
    room_id: int, title: str, start_time, end_time, organizer: str
) -> Booking:
    booking = Booking(
        id=next(_booking_id_seq),
        room_id=room_id,
        title=title,
        start_time=start_time,
        end_time=end_time,
        organizer=organizer,
    )
    _bookings[booking.id] = booking
    return booking


def delete_booking(booking_id: int) -> bool:
    return _bookings.pop(booking_id, None) is not None


_seed()
