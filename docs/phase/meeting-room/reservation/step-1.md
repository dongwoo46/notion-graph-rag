# Step 1: Feature Spec and FastAPI Contract
Assigned agent: Service Planner

## Working Directory
Repo root (`/Users/dongwoo/Desktop/notion-graph-rag`) — write code under the target path (`test-harness/mine/`); NO worktree, stay on branch `devkit`.

## Files to Read
- CLAUDE.md
- docs/PRD.md            ← requirements (source of truth)
- docs/TODO.md           ← target path + "do not read" constraints
- ⚠️ Do NOT read `test-harness/devkit/` (A=devkit 결과물). 독립 재구축이어야 공정한 비교 실험이 됨.

## Tasks
1. Structure requirements; clarify ambiguities with questions (pass A).
2. Confirm data model (Entity, VO, invariants — e.g. no overlapping bookings `[start, end)`).
3. Design FastAPI contract (endpoints, Pydantic Request/Response, status codes 201/404/409/422/204).
4. Design persistence/consistency approach (in-memory now; note transaction/locking needs).
5. Write spec.md.
6. Generate step-2.md ~ step-N.md (file paths + signatures in each step's "Files to Read").

## Two-Pass Pattern
- **Pass A (this delegation)**: Read context, produce a structured question list + recommended options ONLY. Do NOT write spec.md or step files yet.
- Orchestrator runs Q&A with user, then re-delegates Pass B with confirmed decisions.

## Acceptance Criteria
- spec.md created (contract section complete). [Pass B]
- step-2..N.md created (paths, signatures, key rules — no code). [Pass B]
- Each step file ends with "## Agent Return Protocol".
- All doc paths use main repo root.
- User approval received.

## Agent Return Protocol
When you finish, output a completion report in EXACTLY this format:
---
## Completion Report
- Status: PASS | FAIL | BLOCKED
- Summary: <one or two sentences>
- Files modified: <paths relative to repo root, under the target path>
- Test result: <passed N/N | failed N — failing cases> (if applicable)
- Blockers: <none | description>
---
