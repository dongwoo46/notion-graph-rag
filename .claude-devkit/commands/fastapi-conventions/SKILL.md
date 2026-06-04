---
name: fastapi-conventions
description: |
  Shared backend conventions for our FastAPI + PostgreSQL stack — reused by every frontend profile
  (mobile / web / etc.) so backend rules are defined once, not duplicated per platform.
  Triggers: fastapi, backend convention, api endpoint, pydantic, sqlalchemy, alembic, postgres, 백엔드 규약, 엔드포인트, 마이그레이션.
user-invocable: false
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - Bash
---

# FastAPI Conventions (shared backend)

## Charter (locked)
<!-- devkit:charter:locked -->
공유 백엔드 계약을 한 번 정의한다(프론트마다 중복하지 않는다). 모든 엔드포인트는 검증 가능한 계약(URL·메서드·파라미터·타입 응답모델)을 선언한다. 과설계 금지. 상시 컨텍스트라 frontmatter effort를 두지 않는다. 이 구역은 사람만 수정한다(거버넌스 보호).
<!-- /charter:locked -->

Applies whenever `backend: fastapi`. Adjust the specifics to match the actual repo; this is the starting contract.

## Structure

- Routers under `app/api/<domain>/router.py`; group by domain, not by HTTP verb.
- Request/response models are explicit Pydantic models in `app/api/<domain>/schemas.py`. Never return raw ORM objects.
- DB access through SQLAlchemy models in `app/models/`; sessions via a single dependency (`get_db`).
- Migrations via Alembic only — never mutate schema by hand. One migration per logical change with a descriptive message.

## Contract discipline (pairs with screen verification)

- Every endpoint declares URL, method, path/query/body params, and a typed response model. This is the API contract the frontend verifies against.
- Validate at the boundary (request models); trust internal calls. Do not scatter defensive checks for cases that can't happen.
- Errors: raise typed `HTTPException` with stable status codes; document them in the response model where useful.

## Verification

- Provide a runnable check: `pytest` for unit/contract tests, and an OpenAPI schema diff when the contract changes — `node $CLAUDE_PROJECT_DIR/.claude/tools/openapi-diff.js <old.json> <new.json>` flags breaking changes (removed endpoint/field, newly-required param/field) with exit 1, for a verifyCommand / CI step.
- When the frontend integrates an endpoint, cross-check three ways: design/spec ↔ FastAPI route ↔ client fetch. All three must agree on URL, method, params, and response shape.

## Avoid over-engineering

Only build what the feature needs. No speculative abstractions, no extra config surface, no helpers for one-time operations. A bug fix does not require refactoring surrounding code.

Effort: this skill intentionally does **not** set a frontmatter `effort` (it is always-on backend context, and a fixed override would clamp the whole session's effort). Routine endpoints are fine at the session default; raise effort yourself for contract/design work (`/effort xhigh`).
