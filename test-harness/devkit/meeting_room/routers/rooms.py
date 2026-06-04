"""회의실 조회 라우터 (완충실).

계약: 모든 엔드포인트가 URL·메서드·응답모델을 명시한다.
"""
from fastapi import APIRouter, HTTPException

from .. import storage
from ..models import Room

router = APIRouter(prefix="/rooms", tags=["rooms"])


@router.get("", response_model=list[Room])
def list_rooms() -> list[Room]:
    return storage.list_rooms()


@router.get("/{room_id}", response_model=Room)
def get_room(room_id: int) -> Room:
    room = storage.get_room(room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="room not found")
    return room
