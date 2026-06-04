Skill: Clean Architecture (FastAPI / Python)

## Layer Structure

```
routers (presentation) → services (application/domain) → models (domain) ← storage (infrastructure)
```

- **models (domain)**: Pure business types and rules. No FastAPI, no DB driver. The most stable layer.
- **services (application/domain)**: Use-case orchestration and business logic (e.g. conflict detection). Owns the consistency/transaction boundary.
- **storage (infrastructure)**: Adapters for the data store (in-memory now; SQLAlchemy/Redis later). Implements the persistence interface the services depend on.
- **routers (presentation)**: HTTP translation, request validation, response assembly. Must not contain business logic.

## Dependency Rule

- Dependencies flow inward: routers → services → models. `models` depends on nothing.
- `storage` implements the interface `services` need (dependency inversion); `services` do not import `routers`.
- `routers` call only `services` (and return typed Pydantic response models).

## Layer Responsibilities

**Domain (models)**
- Entity, Value Object, invariants (e.g. "no two bookings overlap per room").
- State changes only through domain methods / pure functions.
- Unit-testable with no external dependencies.

**Application/Domain (services)**
- Business logic in pure functions / small classes (`has_conflict`, `overlaps`).
- The atomic check-and-write / locking boundary lives here, not in routers.
- Returns domain objects; routers convert to response models.

**Infrastructure (storage)**
- Repository implementation (dict store / SQLAlchemy session).
- External clients, timeouts, retries.

**Presentation (routers)**
- `@router.<method>` receives request → validates via Pydantic request model → calls a service → returns a typed response model.
- Errors: raise typed `HTTPException` with stable status codes.

## Core Rules

- No mixing of request/response models and domain models — convert at the boundary; never return a raw store object.
- Dependency injection via FastAPI `Depends` (e.g. `get_store`); no hidden globals reached from routers.
- Domain exceptions defined with the domain; mapped to HTTP status in the router/handler.
- No magic numbers — named constants.
- Be explicit about the consistency boundary: if a write is check-then-insert, state whether it needs a lock / transaction / unique constraint (in-memory has races).
- Use `Decimal` for money only if the domain has money — do not add it speculatively.
