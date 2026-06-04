"""FastAPI app wiring. Mounts resource routers so the final paths match the
spec contract exactly (no trailing slash). No health/root handler (out of scope).
"""
from __future__ import annotations

from fastapi import FastAPI

from .routers import bookings, rooms

app = FastAPI(title="Meeting Room Reservation")

app.include_router(rooms.router)
app.include_router(bookings.router)
