"""Contract / status-code tests for the FastAPI app.

Covers 200/201/204/404/409/422 including error precedence and the
touching-boundary (prev.end == next.start) non-conflict case.

Isolation: every test gets a fresh Store via app.dependency_overrides. Past-time
determinism: get_now is overridden to a fixed instant (NOW); booking payloads
use far-future times unless a test specifically exercises the past path.
"""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from meeting_room.dependencies import get_now, get_store
from meeting_room.main import app
from meeting_room.store import Store

# Fixed reference "now" so past-booking checks are deterministic.
NOW = datetime(2030, 1, 1, 0, 0, tzinfo=timezone.utc)
# Far-future base used for valid bookings (well after NOW).
T0 = datetime(2030, 6, 1, 9, 0, tzinfo=timezone.utc)
H = timedelta(hours=1)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


@pytest.fixture()
def store() -> Store:
    return Store()


@pytest.fixture()
def client(store: Store) -> TestClient:
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_now] = lambda: NOW
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _payload(room_id: int, start: datetime, end: datetime, **over) -> dict:
    body = {
        "room_id": room_id,
        "title": "Standup",
        "start_time": _iso(start),
        "end_time": _iso(end),
        "organizer": "alice",
    }
    body.update(over)
    return body


# ---- GET /rooms ---------------------------------------------------------
def test_list_rooms_200_seed3_id_asc(client: TestClient) -> None:
    r = client.get("/rooms")
    assert r.status_code == 200
    rooms = r.json()
    assert [room["id"] for room in rooms] == [1, 2, 3]
    # Response shape matches the Room model.
    assert set(rooms[0].keys()) == {"id", "name", "capacity"}
    assert isinstance(rooms[0]["capacity"], int)


def test_get_room_200(client: TestClient) -> None:
    r = client.get("/rooms/1")
    assert r.status_code == 200
    assert r.json()["id"] == 1


def test_get_room_404(client: TestClient) -> None:
    r = client.get("/rooms/999")
    assert r.status_code == 404


# ---- POST /bookings happy path -----------------------------------------
def test_create_booking_201(client: TestClient) -> None:
    r = client.post("/bookings", json=_payload(1, T0, T0 + H))
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 1  # server-assigned
    assert body["room_id"] == 1
    assert set(body.keys()) == {
        "id",
        "room_id",
        "title",
        "start_time",
        "end_time",
        "organizer",
    }


# ---- POST /bookings validation (422) -----------------------------------
def test_create_booking_empty_title_422(client: TestClient) -> None:
    r = client.post("/bookings", json=_payload(1, T0, T0 + H, title=""))
    assert r.status_code == 422


def test_create_booking_empty_organizer_422(client: TestClient) -> None:
    r = client.post("/bookings", json=_payload(1, T0, T0 + H, organizer=""))
    assert r.status_code == 422


def test_create_booking_inverted_time_422(client: TestClient) -> None:
    # end <= start
    r = client.post("/bookings", json=_payload(1, T0 + H, T0))
    assert r.status_code == 422


def test_create_booking_zero_length_422(client: TestClient) -> None:
    # end == start (zero-length, inverted)
    r = client.post("/bookings", json=_payload(1, T0, T0))
    assert r.status_code == 422


def test_create_booking_past_422(client: TestClient) -> None:
    # start before injected NOW (2030-01-01); use a far-past start.
    past = datetime(2020, 1, 1, 9, 0, tzinfo=timezone.utc)
    r = client.post("/bookings", json=_payload(1, past, past + H))
    assert r.status_code == 422


# ---- POST /bookings 404 / 409 ------------------------------------------
def test_create_booking_room_not_found_404(client: TestClient) -> None:
    r = client.post("/bookings", json=_payload(999, T0, T0 + H))
    assert r.status_code == 404


def test_create_booking_conflict_409(client: TestClient) -> None:
    assert client.post("/bookings", json=_payload(1, T0, T0 + 2 * H)).status_code == 201
    # Overlaps [T0, T0+2H): starts inside.
    r = client.post("/bookings", json=_payload(1, T0 + H, T0 + 3 * H))
    assert r.status_code == 409


def test_create_booking_touching_boundary_201(client: TestClient) -> None:
    # prev.end == next.start -> NOT a conflict (half-open interval).
    assert client.post("/bookings", json=_payload(1, T0, T0 + H)).status_code == 201
    r = client.post("/bookings", json=_payload(1, T0 + H, T0 + 2 * H))
    assert r.status_code == 201


def test_create_booking_different_rooms_no_conflict_201(client: TestClient) -> None:
    assert client.post("/bookings", json=_payload(1, T0, T0 + H)).status_code == 201
    # Same time, different room -> allowed.
    r = client.post("/bookings", json=_payload(2, T0, T0 + H))
    assert r.status_code == 201


# ---- Error precedence (422 -> 404 -> 409) ------------------------------
def test_precedence_validation_beats_missing_room_422(client: TestClient) -> None:
    # Invalid time (inverted) AND missing room -> 422 wins.
    r = client.post("/bookings", json=_payload(999, T0 + H, T0))
    assert r.status_code == 422


def test_precedence_valid_but_missing_room_404(client: TestClient) -> None:
    # Validation passes, room missing -> 404.
    r = client.post("/bookings", json=_payload(999, T0, T0 + H))
    assert r.status_code == 404


def test_precedence_valid_room_then_conflict_409(client: TestClient) -> None:
    assert client.post("/bookings", json=_payload(1, T0, T0 + 2 * H)).status_code == 201
    # Validation + room ok, conflict -> 409.
    r = client.post("/bookings", json=_payload(1, T0 + H, T0 + 3 * H))
    assert r.status_code == 409


# ---- GET /bookings filter ----------------------------------------------
def test_list_bookings_all_and_filter(client: TestClient) -> None:
    client.post("/bookings", json=_payload(1, T0, T0 + H))
    client.post("/bookings", json=_payload(2, T0, T0 + H))

    all_b = client.get("/bookings")
    assert all_b.status_code == 200
    assert [b["id"] for b in all_b.json()] == [1, 2]  # id asc

    room1 = client.get("/bookings", params={"room_id": 1})
    assert room1.status_code == 200
    assert [b["room_id"] for b in room1.json()] == [1]


def test_list_bookings_missing_room_empty_200(client: TestClient) -> None:
    # No booking / nonexistent room filter -> 200 empty list, not 404.
    r = client.get("/bookings", params={"room_id": 999})
    assert r.status_code == 200
    assert r.json() == []


# ---- DELETE /bookings/{id} ---------------------------------------------
def test_delete_booking_204(client: TestClient) -> None:
    created = client.post("/bookings", json=_payload(1, T0, T0 + H)).json()
    r = client.delete(f"/bookings/{created['id']}")
    assert r.status_code == 204
    assert r.content == b""  # no body


def test_delete_booking_404(client: TestClient) -> None:
    r = client.delete("/bookings/999")
    assert r.status_code == 404


def test_delete_then_no_conflict_201(client: TestClient) -> None:
    # A deleted booking must be excluded from conflict checks (live only).
    created = client.post("/bookings", json=_payload(1, T0, T0 + H)).json()
    # Same slot now conflicts.
    assert client.post("/bookings", json=_payload(1, T0, T0 + H)).status_code == 409
    assert client.delete(f"/bookings/{created['id']}").status_code == 204
    # After deletion the slot is free again.
    assert client.post("/bookings", json=_payload(1, T0, T0 + H)).status_code == 201
