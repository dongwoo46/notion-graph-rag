"""API 계약 테스트 (FastAPI TestClient).

3-way 대조 정신: 라우트 URL·메서드·응답형태가 계약과 일치하는지 확인.
"""
from fastapi.testclient import TestClient

from meeting_room.main import app

client = TestClient(app)


def _payload(room_id: int = 1, start: str = "2026-06-04T10:00:00", end: str = "2026-06-04T11:00:00"):
    return {
        "room_id": room_id,
        "title": "주간 회의",
        "start_time": start,
        "end_time": end,
        "organizer": "dongwoo",
    }


def test_list_rooms_returns_seed():
    res = client.get("/rooms")
    assert res.status_code == 200
    rooms = res.json()
    assert len(rooms) == 3
    assert {r["name"] for r in rooms} == {"대회의실", "소회의실 A", "포커스룸"}


def test_get_room_404_for_unknown():
    assert client.get("/rooms/999").status_code == 404


def test_create_booking_success():
    res = client.post("/bookings", json=_payload())
    assert res.status_code == 201
    body = res.json()
    assert body["id"] >= 1
    assert body["room_id"] == 1


def test_create_booking_conflict_returns_409():
    assert client.post("/bookings", json=_payload()).status_code == 201
    # 같은 방·겹치는 시간 → 409
    dup = _payload(start="2026-06-04T10:30:00", end="2026-06-04T11:30:00")
    assert client.post("/bookings", json=dup).status_code == 409


def test_create_booking_unknown_room_returns_404():
    assert client.post("/bookings", json=_payload(room_id=999)).status_code == 404


def test_create_booking_invalid_time_returns_422():
    bad = _payload(start="2026-06-04T11:00:00", end="2026-06-04T10:00:00")
    assert client.post("/bookings", json=bad).status_code == 422


def test_list_bookings_filtered_by_room():
    client.post("/bookings", json=_payload(room_id=1))
    client.post("/bookings", json=_payload(room_id=2))
    res = client.get("/bookings", params={"room_id": 1})
    assert res.status_code == 200
    assert all(b["room_id"] == 1 for b in res.json())
    assert len(res.json()) == 1


def test_delete_booking():
    created = client.post("/bookings", json=_payload()).json()
    assert client.delete(f"/bookings/{created['id']}").status_code == 204
    assert client.delete(f"/bookings/{created['id']}").status_code == 404
