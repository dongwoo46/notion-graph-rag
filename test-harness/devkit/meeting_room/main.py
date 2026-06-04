"""회의실 예약 API 진입점.

라우터를 도메인별로 묶어 등록한다. 실행: uvicorn meeting_room.main:app --reload
"""
from fastapi import FastAPI

from .routers import bookings, rooms

app = FastAPI(title="회의실 예약 API")
app.include_router(rooms.router)
app.include_router(bookings.router)


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok"}
