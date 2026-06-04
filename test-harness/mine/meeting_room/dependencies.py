"""FastAPI dependency providers for the web layer.

Keeps the Store lifecycle and the "now" reference out of the routers so tests
can override them via ``app.dependency_overrides``. This module belongs to the
web/infra wiring, not the domain — domain modules never import it.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .store import Store

# Process-lifetime single Store. The in-memory data lives as long as the
# process (bookings reset on restart, per spec). Tests override get_store with
# a fresh Store() per test for isolation.
_store = Store()


def get_store() -> Store:
    """Provider for ``Depends(get_store)``. Returns the process-wide Store."""
    return _store


def get_now() -> datetime:
    """Provider for ``Depends(get_now)``. UTC-aware wall clock by default.

    Injectable so past-booking tests stay deterministic (override or use
    far-future data).
    """
    return datetime.now(timezone.utc)
