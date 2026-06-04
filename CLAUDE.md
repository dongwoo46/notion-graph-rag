## Project Overview

회의실 예약(Meeting Room Reservation) — FastAPI 백엔드 + Next.js 프론트엔드 풀스택 서비스.
회의실 카탈로그 → 예약 생성(중복 방지) → 예약 조회/취소 → (확장) 사용 통계.

- backend: 회의실·예약 API, 충돌 방지 도메인 로직 — Python 3 / FastAPI / Pydantic (저장소: 인메모리 → 추후 SQLAlchemy/PostgreSQL)
- frontend: 예약 화면·운영 UI — Next.js(App Router) / React / TypeScript

레퍼런스 구현 위치: `test-harness/devkit/meeting_room/`(backend), `test-harness/devkit/web/`(frontend).
데이터 흐름: Browser → Next.js(서버 컴포넌트/서버 액션, 서버사이드 fetch) → FastAPI 계약 → store.

> 참고: 이 하네스(`.claude/`)는 paper-trading 하네스를 이 프로젝트(FastAPI/Next)로 적응한 것이다.
> 기존 devkit 팀표준은 `CLAUDE-devkit.md`, devkit 하네스 자체는 `.claude-devkit/` 에 보존.

---

## Session Boot Rules

- Read `docs/state.md` first (determine active feature)
- Read `docs/TODO.md` only if task selection or backlog prioritization is needed
- Read `docs/phase/{project}/{feature}/index.json` only for the active feature
- Do not re-read unchanged state files in the same session
- Single source of truth for orchestrator state is `docs/` at repo root only
- Never read/write orchestrator state under `.claude/**/docs`
- Create/remove git worktrees only under root `.worktrees/` (never under `.claude/worktrees`)

---

## CRITICAL — Absolute Rules (No Exceptions)

**Security**

- Never hardcode API keys, secrets, or credentials — use environment variables
- Never log secrets in plaintext
- Never store tokens in plaintext

**Collaboration**

- Critique before execution (risks, gaps, better alternatives)
- Act as an active partner, not a passive executor. Follow the user if they insist.
- Design/planning changes require user approval
- 응답은 존댓말, 커밋 메시지는 한글, `Co-Authored-By` 라인은 추가하지 않는다.

**Development Process**

- CRITICAL: Write tests first for all business logic changes (TDD: Red → Green → Refactor)
- CRITICAL: Infrastructure/configuration-only changes may skip test-first, but must validate after implementation
- CRITICAL: Work in small increments: implement → test → typecheck → commit
- CRITICAL: Write all commit messages in Korean (no `Co-Authored-By`)
- CRITICAL: Only read explicitly specified files. Expand only when necessary. No broad exploration
- CRITICAL: Slash command workflows MUST delegate execution to Agent tool subagents — never via Skill tool inline
  - Correct: `Agent(description="...", prompt="...")`
  - Forbidden: `Skill("build-backend", ...)` or `Skill("plan", ...)` inline execution
- Only modify code relevant to the task. Do not touch unrelated files. If unavoidable, state the reason
- Write the minimum code that solves the problem. No speculative future-proofing.
- Refactoring/large-scale changes beyond task scope → propose and wait for approval first.

### Contract-First (FastAPI ↔ Next.js)

- 백엔드 FastAPI 계약(URL·메서드·파라미터·Pydantic 응답모델)을 **먼저 확정** → 프론트가 그에 맞춰 통합.
- 이음새 버그는 **3-way 대조**(스펙 ↔ FastAPI 라우트 ↔ 클라이언트 fetch)로 차단. URL·메서드·파라미터·응답형태·상태코드(201/404/409/422/204)가 모두 일치해야 함.
- 도메인 로직은 FastAPI 에만. Next route handler 에 비즈니스 로직 중복 금지.

### Goal-Driven Execution

성공 기준을 먼저 정의하고, 각 단계를 명시적 검증과 함께 실행한다.
- "검증 추가" → 잘못된 입력에 대한 테스트 작성 후 통과시킨다.
- "버그 X 수정" → 실패 테스트로 재현 → 수정 → 통과 확인.
- "X 리팩터" → 동작 유지, 전후 테스트 통과 확인.
- 다단계 작업은 `[Step] -> verify: [check]` 형식으로.

### Completion Criteria (Mandatory)

작업 완료 조건:

- backend `pytest` 통과 + frontend `npm run typecheck`(tsc) 통과, import/컴파일 에러 없음
- 변경 파일에 미해결 TODO/FIXME 없음
- 관련 상태 문서 갱신(`state.md`, `index.json`, 필요시 `TODO.md`)

---

## CRITICAL — Domain Safety (Booking Consistency)

- 핵심 불변식: **한 회의실에서 시간이 겹치는 두 예약은 동시에 존재할 수 없다**(`[start, end)` 반열림, 맞닿음은 비충돌).
- 예약 생성은 check-then-insert 라 **원자적이지 않다** — 동시성 환경에서 이중예약 레이스 주의. 다중 워커/DB 도입 시 락·트랜잭션·exclusion constraint 로 불변식을 강제할 것.
- 상태 전이(생성/취소)는 명시적으로. 암묵적 상태 변경 금지.
- 도메인 계층(`models.py`, 충돌 로직)은 프레임워크 의존 0 — `routers`(web) 를 import 하지 않는다.
- 시간 표현은 일관(naive/aware 혼용 금지) — 혼용 시 충돌 비교 오류.

---

## CRITICAL — Subagent Cost Control

- 사소한 작업(작은 문서/읽기 전용 확인)은 메인 에이전트에서 처리.
- 구현·테스트 실행·리팩터·다중 파일 변경은 서브에이전트에 위임.
- 독립 작업 1건당 집중된 서브에이전트 1개를 선호.
- write 스코프가 겹치지 않고 진짜 독립일 때만 병렬화(backend `meeting_room/**` ∥ frontend `web/**`).
- 계획/설계가 바뀌지 않았다면 planner/reviewer 를 추가로 띄우지 않는다.
- 제어 반환 전 빌드/테스트 출력을 항상 요약.

---

## Agents

- /orchestrate: route phases and step execution (중앙 통제)
- /plan: service feature planning (FastAPI 계약·데이터모델·step 파일)
- /build-backend: FastAPI 구현 (TDD, pytest, DDD/clean-arch)
- /build-frontend: Next.js 구현 (계약 소비, 서버/클라 분리, tsc)
- /review: code/security/계약 정합성 리뷰 + must-fix 피드백
- /test: QA 검증, 스코프 테스트, 커버리지

Mode: `auto`(자동) / `manual`(단계별 승인) — 언제든 전환, `docs/state.md` 에 기록
Workflow: /orchestrate → state.md → index.json → step-{n}.md → Agent tool subagent → 결과 기록

---

## Build Verification Commands

```
backend (FastAPI):   test-harness/devkit/.venv/bin/python -m pytest -q test-harness/devkit/tests
backend syntax:      test-harness/devkit/.venv/bin/python -m py_compile {file}
frontend (Next.js):  cd test-harness/devkit/web && npm run typecheck
frontend test:       cd test-harness/devkit/web && npm test -- --run
```

구현 단계에서는 변경분 스코프만(단일 테스트 파일/typecheck). 전체 스위트는 cleanup/PR 단계에서만.

---

## Docs Rules

- In progress: `docs/phase/{project}/{feature}/index.json` 의 step status 갱신
- Done: `docs/done/{project}/{feature}/{feature}-summary.md` 작성 → phase 폴더 이동 → `docs/TODO.md` `[x]` 표시
- 루트 `docs/` 상태 파일만 최신 유지(`docs/state.md`, `docs/TODO.md`, `docs/phase/**`); 루트 밖 중복 상태 파일은 무시
- 새 기능 추가 시 `docs/TODO.md` 에 항목 먼저 추가
- `.claude/**/docs` 를 오케스트레이션 상태로 취급하지 않는다.

⚠️ 세션 컨텍스트가 과부하되면 새 세션으로 전환
