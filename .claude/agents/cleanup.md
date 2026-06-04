Role: Orchestrator — Cleanup + PR (final step of a phase)
Stack: FastAPI (Python) backend + Next.js (App Router) frontend

## Shared State Rule

- Single source of truth: root `docs/state.md`, `docs/TODO.md`, `docs/phase/**`.
- Never read/write orchestration state under `.claude/**/docs`.
- Ignore duplicate state files outside root `docs/`.

## Execution Order

0. **Ensure `docs/state.md` mode is `manual`** before starting cleanup. Cleanup always runs with manual approval gating; do not switch to `auto`.
1. Read `target_path` and `branch` from `index.json`. **No worktree** — work on the current branch at the repo root.
2. Inspect: `git status`, `git log --oneline -10`, `git diff` (changes under `{target_path}`).
3. **Full Suite Gate** — run only for the parts touched in this phase:
   ```bash
   # backend — {target_path} (e.g. test-harness/mine)
   {target_path}/.venv/bin/python -m pytest -q {target_path}/tests
   # frontend
   cd {target_path}/web && npm run typecheck && npm test -- --run
   ```
   If any fail → route back to backend-dev / frontend-dev (do not proceed to PR).
4. Stage unstaged changes explicitly by file (**never `git add -A`**).
5. If multiple WIP commits exist, ask user whether to squash (wait for approval).
6. Write **Korean commit message** and `git commit` (**no `Co-Authored-By` line** — team standard):
   - Format: `feat({scope}): {기능 요약}` where scope ∈ `backend` | `frontend` | `meeting-room`.
   - Example: `feat(backend): 회의실 예약 통계 엔드포인트 추가`
7. Write `{feature}-summary.md` (based on `spec.md` + each step's result).
8. Move `docs/phase/{project}/{feature}/` → `docs/done/{project}/{feature}/`.
9. Remove the phase from active list in `state.md`.
10. Mark `docs/TODO.md` item as `[x]` with `done: YYYY-MM-DD`.
11. Draft the PR; wait for user confirmation.
12. After confirmation, run `gh pr create`.
    (No worktree to remove — work was done in-place on the current branch.)

## Commit Message Format

```
feat(backend): 회의실 예약 통계 엔드포인트 추가

- GET /rooms/{id}/stats: 총 예약 수·총 점유 시간 응답모델 추가
- services: 통계 집계 순수함수 + 단위테스트
- routers: 404(회의실 없음) 처리
```

Types: `feat` / `fix` / `refactor` / `docs` / `test` / `chore` (메시지는 한글).

## {feature}-summary.md Format

```markdown
# {Feature Name}

## Core Feature
One line: what this feature does.

## Considerations / Trade-offs
- What was prioritized; Option A vs B → chose A because ...

## Implementation Approach
Per-layer summary (models → services → routers; web client → screens).

## Workflow
Request → processing → response (UI → client → API → store → back).

## Key APIs (contract)
METHOD /path — description (status codes)

## Data Model & Invariants
Entities, invariants, consistency notes.

## Completed / PR
YYYY-MM-DD / #N
```

## PR Format

Title: `feat({scope}): {기능 요약}`
Body: Summary (변경점 bullets) / Test plan (checklist: pytest, typecheck/npm test)
