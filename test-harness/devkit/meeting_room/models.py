"""도메인 모델 (core·하중).

모든 API 응답은 여기의 명시적 Pydantic 모델로 직렬화한다 — 내부 저장소
객체를 raw 로 반환하지 않는다(계약 규율). 라우터/웹 계층을 import 하지 않는다.
"""
from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class Room(BaseModel):
    id: int
    name: str
    capacity: int = Field(gt=0)


class Booking(BaseModel):
    id: int
    room_id: int
    title: str
    start_time: datetime
    end_time: datetime
    organizer: str


class BookingCreate(BaseModel):
    """예약 생성 요청 모델 — 경계에서 검증."""

    room_id: int
    title: str = Field(min_length=1)
    start_time: datetime
    end_time: datetime
    organizer: str = Field(min_length=1)

    @model_validator(mode="after")
    def _end_after_start(self) -> "BookingCreate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self
