# Step 4: Frontend — TS 타입(계약 미러) + /rooms SSR 화면 + typed client
Assigned agent: frontend-dev

## Working Directory
Repo root (`/Users/dongwoo/Desktop/notion-graph-rag`). 코드는 `test-harness/mine/web/` 하위. NO worktree, 브랜치 `devkit`.
검증: `cd test-harness/mine/web && npm run typecheck`(tsc). `test-harness/devkit/**` 소스 읽지 말 것.

## Files to Read
- CLAUDE.md
- docs/PRD.md
- docs/phase/meeting-room/reservation/spec.md
- test-harness/mine/meeting_room/models.py          ← 계약(응답/요청 모델) source
- test-harness/mine/meeting_room/routers/rooms.py    ← 경로·상태코드 source
- test-harness/mine/meeting_room/routers/bookings.py ← 경로·상태코드 source(types/client 일관성용)
- ⚠️ Do NOT read `test-harness/devkit/**` source.

## Open Questions
- 없음.

## Confirmed Design Choices
- Next.js App Router. SSR fetch(서버 컴포넌트) → CORS 불필요. API base는 env var `API_BASE_URL`.
- `lib/types.ts`는 FastAPI 계약과 1:1(필드명·타입). datetime은 string(ISO-8601)로 표현.
- 캐싱 의도: rooms는 revalidate(주기적 재검증), bookings는 no-store(step 5). 이 step은 rooms revalidate 의도 적용.
- 프론트 컴포넌트 테스트 불필요 — tsc green이 기준.

## Tasks
※ web 디렉터리에 Next.js App Router 프로젝트 스캐폴드가 없다면 최소 구성(package.json, tsconfig.json, next 설정, app 디렉터리)을 생성한다. 의존성은 next/react/react-dom/typescript/@types 최소만. 추가 라이브러리 도입 금지(speculative future-proofing 금지).

### 1. 환경/설정
- `test-harness/mine/web/package.json` — scripts에 `typecheck`(`tsc --noEmit`) 포함. next/react/typescript 최소 의존성.
- `test-harness/mine/web/tsconfig.json` — strict, App Router 호환.
- `API_BASE_URL` 사용 규약: 서버사이드에서만 읽음(`process.env.API_BASE_URL`). 미설정 시 합리적 기본(예: `http://localhost:8000`)을 client 모듈에서 fallback — 주석으로 명시.

### 2. 파일 생성: `test-harness/mine/web/lib/types.ts`
계약 1:1 TS 타입(no logic):
- `type Room = { id: number; name: string; capacity: number }`.
- `type Booking = { id: number; room_id: number; title: string; start_time: string; end_time: string; organizer: string }`.
- `type BookingCreate = { room_id: number; title: string; start_time: string; end_time: string; organizer: string }`.
- (step5에서 폼이 사용할 BookingCreate도 여기 둠.)

### 3. 파일 생성: `test-harness/mine/web/lib/api.ts` (typed server-side client)
서버사이드 전용 fetch 래퍼(클라이언트 번들에 노출 금지):
- `function apiBase(): string` — `process.env.API_BASE_URL` 또는 fallback.
- `async function getRooms(): Promise<Room[]>` — `GET {base}/rooms`. 캐싱 옵션 `next: { revalidate: <초> }` 적용(rooms revalidate 의도). 비정상 응답 시 throw 또는 빈 배열 — 정책을 주석으로 명시.
- `async function getRoom(roomId: number): Promise<Room | null>` — `GET {base}/rooms/{id}`. 404 → null.
- (step5에서 getBookings/createBooking/cancelBooking 추가 예정 — 이 step에선 rooms만.)
- 시그니처/반환 타입은 `types.ts`와 일치. URL·메서드는 backend 라우터와 정확히 일치(3-way 정합).

### 4. 파일 생성: `test-harness/mine/web/app/rooms/page.tsx`
- 서버 컴포넌트(기본). `getRooms()` 호출 → 회의실 목록 렌더(name, capacity). id asc는 backend가 보장.
- 데이터 없음/에러 상태의 최소 처리(빈 목록 메시지). `"use client"` 미사용.

### 5. (선택) `test-harness/mine/web/app/layout.tsx` / 루트 page
- App Router 최소 root layout(없으면 생성). 네비게이션은 최소(rooms/bookings 링크 정도) 또는 생략.

## Acceptance Criteria
```bash
cd test-harness/mine/web && npm run typecheck
```
- tsc(`--noEmit`) 에러 0.
- `lib/types.ts`가 backend Pydantic 모델과 필드/타입 1:1(3-way 대조 통과: Room/Booking/BookingCreate).
- `lib/api.ts`의 rooms 경로·메서드가 backend 라우터와 일치(`/rooms`, `/rooms/{id}`, trailing slash 없음).
- 서버사이드 client가 클라이언트 컴포넌트에 import되지 않음(서버 전용 유지).
- 변경 파일에 미해결 TODO/FIXME 없음.

## Agent Return Protocol
When you finish, output a completion report in EXACTLY this format:
---
## Completion Report
- Status: PASS | FAIL | BLOCKED
- Summary: <one or two sentences>
- Files modified: <paths relative to repo root, under the target path>
- Test result: <passed N/N | failed N — failing cases> (typecheck 결과)
- Blockers: <none | description>
---
