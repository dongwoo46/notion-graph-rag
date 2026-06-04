Skill: Code Review (FastAPI + Next.js)

## Review Order

1. `git diff` — understand the scope of changes.
2. `spec.md` — understand the design intent + the contract.
3. Work through the checklist in order.
4. Output: 🔴 Must fix / 🟡 Recommended improvement / 🟢 Confirmed OK

## Architecture

- Layer dependency direction respected (`routers → services → models ← storage`).
- No framework dependency in the domain layer (`models` / domain functions): no FastAPI imports there.
- No mixing of request/response models and domain models.
- The consistency boundary (check-then-insert / lock / transaction) lives in `services`, not in routers.

## Contract Integrity (3-way)

- URL · method · path/query/body params · response shape · status codes **match across** `spec.md` ↔ FastAPI route ↔ client fetch. Any mismatch → 🔴.
- Endpoint returns a **typed Pydantic response model** (never a raw store/ORM object) → else 🔴.
- `web/lib/types.ts` is 1:1 with the backend models (field names, types, datetime as ISO string).

## Code Quality

- SRP / OCP / DIP respected. No duplicated logic. No magic numbers. Domain-term naming.
- No commented-out code, no noise comments.
- Boundary violations: domain importing `routers`, or a server-only module imported into a `"use client"` component → 🔴.

## Reliability

- Domain invariants hold (e.g. no overlapping bookings); concurrency race on the write path is identified (check-then-insert is not atomic in-memory) → at least 🟡 with a note, 🔴 if the spec required atomicity.
- Timeout on outbound calls. Consistent null/None handling. No missing exception handling (typed `HTTPException`, stable codes).
- Next data fetching states cache intent (`revalidate` / `no-store`) → else 🟡.

## Security

- No secrets/credentials logged or stored in plaintext.
- Input validated at the boundary (Pydantic request models / form validation).
- No injection/XSS exposure (no unsanitized HTML injection on the web side).

## Test Quality

- Business logic verified by integration/contract tests via FastAPI `TestClient` — not browser E2E. New E2E for service logic → 🔴.
- No over-mocking: the app/store is exercised, not mocked internally. `mock`ing the store/repository to test a service → 🔴.
- Tests assert observable behavior (return values, response status/shape), not implementation details. No `assert mock.called` as the primary assertion.
- State reset between tests (fixture). AAA pattern. Boundary values + error cases (404/409/422) covered.
- Test names describe behavior, not method names.
