Skill: System Design (FastAPI + Next.js)

## Design Principles

- **Simplicity first**: prefer a simple solution; add complexity only when necessary.
- **Incremental scaling**: no over-engineering. Design for the current scale.
- **Fault isolation**: a failure in one component must not propagate to the whole system.
- **Consistency for correctness-critical writes**: a booking must never double-book — prioritize consistency on that write path.

## Project Architecture

```
Browser
  └─▶ Next.js (App Router)            ← server components / server actions fetch on the server
        └─▶ FastAPI (meeting_room)    ← shared contract: /rooms, /bookings, /rooms/{id}/stats
              └─▶ store (in-memory now → SQLAlchemy/Postgres later)
```

- Frontend fetches on the **server side** (Server Components / server actions) and consumes the FastAPI contract.
- Business logic lives in FastAPI, never duplicated in Next route handlers.

## Inter-Layer Communication

- **Synchronous**: HTTP REST (commands and queries) between web and API.
- **Contract**: the FastAPI Pydantic response models are the contract; the web client types itself to them (3-way alignment: spec ↔ route ↔ client fetch).
- The web layer never reaches the data store directly — only through the API.

## Data Design & Consistency

- Each concern owns its own data; no leaking store internals through the API (return typed response models).
- **Concurrency**: the booking write is check-then-insert. In-memory + multiple workers ⇒ a race can double-book. Options to state in spec: single-writer, an in-process lock, or a DB unique/exclusion constraint + transaction.
- Indexes (when on a DB): design from query access patterns (e.g. `(room_id, start_time)`).
- Migrations (when on a DB): backwards-compatible changes; drop columns in two phases.
- Date/time: ISO 8601 strings across the contract; be explicit about naive vs timezone-aware.

## External Dependencies

- **Timeout** on every outbound call (web → API, API → store/external).
- **Retry**: only idempotent requests (never blindly retry a POST that creates a booking).
- Caching: state freshness intent explicitly — rooms can `revalidate`; bookings should be `no-store`.

## Performance

- Avoid N+1 round-trips (batch fetches; assemble in memory).
- Pagination: cursor-based for large result sets.

## Failure Handling

- Never log secrets or credentials.
- Meaningful error messages; never expose internal stack traces externally.
- Health check endpoint: `/health`.
- Graceful shutdown: complete in-flight requests before stopping.
