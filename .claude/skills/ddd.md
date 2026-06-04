Skill: DDD (Domain-Driven Design) — FastAPI / Python

## Core Concepts

- **Entity**: Identity by ID. Mutable through domain methods only.
- **Value Object**: Identity by value. Immutable.
- **Aggregate**: Consistency boundary. All state changes go through the Root. Internal entities are not accessible from outside.
- **Repository**: One per Aggregate Root. Never for internal entities.
- **Domain Service**: Logic that doesn't belong to any single Entity or VO (e.g. booking-conflict detection across a room's bookings).
- **Domain Event**: Immutable record of something that happened. Past tense (e.g. `BookingCreated`).
- **Bounded Context**: Explicit boundary where a model is valid. Each BC owns its Ubiquitous Language.
- **ACL (Anti-Corruption Layer)**: Translation layer between Bounded Contexts. Prevents external models from leaking in.

## Context Map Patterns

- **ACL**: Translation layer between BCs; keeps external models out of the internal domain.
- **Shared Kernel**: A small model shared by two BCs; changes need agreement from both.
- **Customer-Supplier**: Upstream (Supplier) accommodates the downstream (Customer).

## Strategic Design

- **Core Domain**: Competitive advantage — maximum investment. (This project: booking scheduling / conflict-free reservation.)
- **Supporting Subdomain**: Supports the Core. Build directly, keep simple (e.g. room catalog).
- **Generic Subdomain**: Well-known problem space. Prefer libraries.

## Implementation Rules (Python)

- Domain layer (`models.py`, domain functions in `services.py`) has **zero framework dependencies** — no FastAPI imports, no DB driver.
  - Pydantic for plain domain dataclasses is acceptable as a serialization aid, but business rules must not depend on FastAPI/HTTP types.
- All state changes go through domain methods / pure functions (`booking.cancel()`, `has_conflict(...)`).
- Business-rule violations raise immediately inside the domain (mapped to HTTP status at the router boundary).
- Never create a Repository for an internal Entity — only for Aggregate Roots.
- Cross-Aggregate references use ID only, never object references.
- ORM models (when added) and DDD Entities are separate — SQLAlchemy/ORM annotations must not appear in the domain layer.

## Do Not Repeat

- **Repository for internal Entity** → violation. Internal entities are reached only through the Root's collection.
- **Cross-Aggregate object reference**: `Booking.room: Room` is a violation → use `Booking.room_id: int`.

## Project-Specific (meeting-room)

- Bounded Contexts: `rooms` (catalog) and `bookings` (scheduling) — keep models separate; reference rooms from bookings by `room_id` only.
- Aggregate Roots: `Room`, `Booking`.
- Invariant (Booking aggregate): no two bookings for the same room overlap in `[start_time, end_time)`. The conflict check + insert must be one consistency boundary.
- Domain code (`models.py` / conflict logic in `services.py`) must not import `routers` (web layer).
