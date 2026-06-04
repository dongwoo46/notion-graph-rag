"""Rooms router. Thin web layer over the Store — no domain logic here.

Final paths (no trailing slash): GET /rooms, GET /rooms/{room_id}.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_store
from ..models import Room
from ..store import Store

router = APIRouter()


@router.get("/rooms", response_model=list[Room])
def list_rooms(store: Store = Depends(get_store)) -> list[Room]:
    return store.list_rooms()


@router.get("/rooms/{room_id}", response_model=Room)
def get_room(room_id: int, store: Store = Depends(get_store)) -> Room:
    room = store.get_room(room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="room not found")
    return room
