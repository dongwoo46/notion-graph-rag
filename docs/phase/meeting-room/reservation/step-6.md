# Step 6: 코드/보안/계약 정합성 리뷰
Assigned agent: code-reviewer

## Working Directory
Repo root (`/Users/dongwoo/Desktop/notion-graph-rag`). 리뷰 대상 코드는 `test-harness/mine/`. NO worktree, 브랜치 `devkit`.
백엔드 검증 인터프리터: `test-harness/devkit/.venv/bin/python`. 프론트: `cd test-harness/mine/web && npm run typecheck`.
⚠️ `test-harness/devkit/**` 소스 읽지 말 것(비교 baseline).

## Files to Read
- CLAUDE.md
- docs/PRD.md
- docs/phase/meeting-room/reservation/spec.md
- test-harness/mine/meeting_room/models.py
- test-harness/mine/meeting_room/conflict.py
- test-harness/mine/meeting_room/store.py
- test-harness/mine/meeting_room/dependencies.py (있으면)
- test-harness/mine/meeting_room/routers/rooms.py
- test-harness/mine/meeting_room/routers/bookings.py
- test-harness/mine/meeting_room/main.py
- test-harness/mine/tests/test_conflict.py
- test-harness/mine/tests/test_api.py
- test-harness/mine/web/lib/types.ts
- test-harness/mine/web/lib/api.ts
- test-harness/mine/web/app/rooms/page.tsx
- test-harness/mine/web/app/bookings/page.tsx
- test-harness/mine/web/app/bookings/BookingForm.tsx (및 actions.ts 있으면)

## Open Questions
- 없음.

## Confirmed Design Choices (review 기준선)
- spec.md의 계약·불변식·error precedence·캐싱 의도가 review의 기준.

## Tasks (리뷰 체크리스트 — must-fix 도출)

### 1. 3-way 계약 정합성 (spec ↔ FastAPI 라우트 ↔ web client)
- 경로/메서드 일치: GET `/rooms`, GET `/rooms/{room_id}`, POST `/bookings`, GET `/bookings?room_id=`, DELETE `/bookings/{booking_id}`. **trailing slash 없음**.
- 상태코드 일치: 200/201/204/404/409/422. DELETE는 204 no-body.
- 요청/응답 모델 1:1: Room / Booking / BookingCreate(필드명·타입). `types.ts` ↔ Pydantic 대조.
- GET `/bookings` 방 미존재 → 200 빈 리스트(404 아님) 확인.
- error precedence: 422 → 404 → 409 순서가 router에 반영되었는지.

### 2. 도메인 불변식 & 안전성
- 충돌 판정 반열림 `[start, end)` 정확성, 맞닿음 비충돌.
- `end > start` 강제, 과거시간 거부, "now" 주입형(테스트 결정성) 확인.
- datetime 전 구간 UTC aware, naive 혼용 없음.
- hard delete 후 충돌 검사가 live row만 보는지.
- check-then-insert 비원자 갭에 `# RACE:` 주석 존재 + 단일 writer 전제가 spec에 명시됐는지.

### 3. 아키텍처 경계 & 코드 품질
- 도메인 계층(models/conflict/store)이 router/FastAPI를 import하지 않음.
- Next route handler/server action에 도메인 로직 중복 없음(FastAPI 위임만).
- 서버 전용 client가 클라이언트 번들에 노출되지 않음. `"use client"`는 상호작용 leaf에 한정.

### 4. 보안/시크릿
- 하드코딩된 시크릿/키 없음. `API_BASE_URL`은 env var.
- 시크릿 로깅 없음.

### 5. 완료 기준 검증(실행)
- backend `pytest` 전체 통과.
- frontend `tsc` 통과.
- 변경 파일에 미해결 TODO/FIXME 없음(`# RACE:` 허용).

### 6. 산출
- must-fix / nice-to-have로 분류한 리뷰 코멘트 목록을 Completion Report Summary 및 Blockers에 명확히 기재.
- must-fix가 있으면 Status=FAIL(orchestrator가 해당 step으로 되돌림). 없으면 PASS → orchestrator가 cleanup/PR 진행.

## Acceptance Criteria
```bash
test-harness/devkit/.venv/bin/python -m pytest -q test-harness/mine/tests
cd test-harness/mine/web && npm run typecheck
```
- 두 명령 모두 통과.
- 3-way 계약 정합성 위반 0(또는 must-fix로 보고).
- 보안 위반 0.

## Agent Return Protocol
When you finish, output a completion report in EXACTLY this format:
---
## Completion Report
- Status: PASS | FAIL | BLOCKED
- Summary: <one or two sentences (must-fix 요약 포함)>
- Files modified: <paths relative to repo root, under the target path | none — review-only>
- Test result: <passed N/N | failed N — failing cases>
- Blockers: <none | must-fix 목록>
---
