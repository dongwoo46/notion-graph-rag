Skill: TDD — Classist (Chicago) + Khorikov Principles (FastAPI / Python + Next.js)

> Hide the implementation from the test. Hide the test from the implementation.
> Only behavior connects them.

## Red-Green-Refactor Cycle (no skipping steps)

1. Red: Write a failing test first → confirm it fails (do NOT proceed to Green without seeing red)
2. Green: Write the minimal implementation to make the test pass
3. Refactor: Remove duplication, improve readability → rerun to confirm still green

Writing production code before tests = TDD violation = forbidden.
Changing production code for test convenience = forbidden.

---

## Core Philosophy

- Test behavior, not implementation. Pure refactors must not break tests.
- Mock only at the system boundary. Everything inside is real.
- Classist TDD: wire internal collaborators for real; mock only Unmanaged external dependencies.
- Fewer meaningful tests beat many leaky ones locked to the current implementation.

---

## Mock Boundary (most critical rule)

### Mock these — Unmanaged external dependencies only

| Target | Examples | Reason |
|--------|----------|--------|
| External HTTP APIs | third-party APIs, email/SMS providers | You don't control them |
| System clock | `datetime.now()` | Non-deterministic |
| Randomness | `uuid4()`, `random` | Non-deterministic |

For an external HTTP API prefer an HTTP-level fake (e.g. `respx` / a stub server) over patching an internal function.

### Never mock these — Managed dependencies and internal collaborators

| Target | Correct approach |
|--------|-----------------|
| The app under test | Call it via FastAPI `TestClient` (real routing + serialization) |
| In-memory store / DB (Postgres later) | Use the real store; reset between tests. With a DB, use a real test DB / `pytest` fixtures |
| Domain objects, Entities, Value Objects | Use real instances |
| Internal services (same codebase) | Use real instances |
| Pure functions and utilities | Call directly |

Mocking the store/repository to test a service = forbidden. Exercise the real service against a real (reset) store.

---

## Stub vs Mock

- **Stub**: supplies data the test needs. Not a verification target → asserting it was called is forbidden.
- **Mock**: verifies an outbound side effect (e.g. an external order API was called with correct params).
- Asserting call-count/args on a stub = testing implementation details = destroys refactoring resistance.

---

## Test Layers

| Layer | Scope | Tooling | Speed | Priority |
|-------|-------|---------|-------|----------|
| Integration / Contract | App boundary: route → service → store → response | `pytest` + FastAPI `TestClient` | Sub-second | **Highest** |
| Unit | Domain methods, pure functions (conflict/overlap) | `pytest`, no app context | Milliseconds | High |
| Frontend | Typed contract + component behavior | `tsc --noEmit`, vitest/`npm test` | Seconds | As needed |
| Regression | One per past incident | Added when bugs occur | — | As needed |

- Integration/Contract: the primary layer. Drive the FastAPI app via `TestClient`; assert status code + response shape against the contract. No mocks inside the boundary.
- Unit: only where logic is non-trivial and isolated — domain methods, pure functions (`overlaps`, `has_conflict`). No unit tests for getters, DI wiring, or framework glue.
- Frontend: the type system (`tsc`) is the first contract gate; add behavior tests for non-trivial client logic.
- Regression: one focused test per past production incident. Never skip.
- Gate expensive live tests behind an env flag: `LIVE_TEST=true`.

---

## Naming

Name tests after observable behavior. Never method names or internal call sequences.

```
# Bad — implementation-flavored
test_list_bookings_called_once()
test_should_work()

# Good — behavior
test_booking_rejected_when_slot_overlaps_existing()
test_adjacent_bookings_in_same_room_do_not_conflict()
test_empty_list_returned_when_room_has_no_bookings()
```

Template: `test_<subject>_<expected behavior>_when_<condition>`

---

## Assertion Rules

- Assert on **return values** and **observable state** (HTTP status, response body, store contents).
- Do not use call-count/args (`assert mock.called`) as the primary assertion.
- Compare whole objects where practical: `assert res.json() == expected`.
- Never snapshot non-deterministic output (timestamps, generated ids, ordering-free sets).

---

## Domain Entity / Pure-Function Extraction

Extract a domain method or pure function when **any** of these are true:

- Business logic on the same data is spread across 2+ places.
- A handler does arithmetic or state transitions directly on a plain store row.
- Logic is secretly pure but cannot be tested without spinning up the app.

```python
# Before — logic buried in the router, needs the whole app to test
existing = store.list_bookings(room_id)
if any(b.start < end and start < b.end for b in existing):
    raise HTTPException(409)

# After — pure function, unit-testable in milliseconds, no app
if has_conflict(existing, room_id, start, end):
    raise HTTPException(409)
# has_conflict / overlaps are pure → fast unit tests, no drift
```

---

## Priority Order

Happy Path → Core business logic → Boundary values / exceptions

---

## When NOT to Write a Test

- Plain CRUD with no logic → one contract test covers it.
- DI wiring, routing, module setup → the framework covers this.
- Config constants → the type system / schema validator covers this.
- Code you are about to delete.
- If you cannot state the behavior the test protects in one sentence → do not write it.

---

## Concurrency Tests (this domain)

- The booking write is check-then-insert → not atomic. Add a test that fires overlapping create requests for the same slot and asserts **at most one** succeeds (the rest 409). Where true threads are impractical, assert the race is acknowledged and the consistency mechanism (lock / unique constraint) is exercised.

---

## Flaky Test Rules

1. Never commit a flaky test. If one lands, quarantine within 24h.
2. Quarantine = `@pytest.mark.skip(reason=...)` with a linked issue, owner, and deadline. No owner = delete.
3. Never fix flakiness with `sleep()`, retry loops, or higher timeouts → fix the root cause.
4. Common roots: shared global state (reset the store!), real clock, test ordering, unseeded randomness, network.

---

## PR Red Flags — Reject or Rework

- More `mock`/`patch` calls than real assertions.
- Call-count/args as the only assertion.
- Direct tests of private/internal helpers instead of observable behavior.
- Snapshots of timestamps, generated ids, or ordering-free collections.
- `skip` without a linked issue and owner.
- Test names that change every time the function is renamed (implementation leak).
- The store/repository replaced with a mock instead of a reset real store.
- New browser E2E added for logic that a contract test (`TestClient`) should cover.

---

## Absolute Prohibitions

- Writing production code before the test.
- Proceeding to Green without confirming Red.
- Directly testing private/internal helpers as the goal.
- Mocking domain objects, Entities, or internal collaborators.
- Asserting call-count/args on a Stub.
- Testing multiple behaviors in a single test.
- Changing production code for test convenience.
- Replacing the store/DB with a mock — use the real (reset) store / a real test DB.
- Adding or expanding browser E2E for service/business-logic verification.
