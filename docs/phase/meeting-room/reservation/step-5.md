# Step 5: Frontend — /bookings SSR 목록 + 생성 폼 + 취소 + 409/422 에러 UI
Assigned agent: frontend-dev

## Working Directory
Repo root (`/Users/dongwoo/Desktop/notion-graph-rag`). 코드는 `test-harness/mine/web/` 하위. NO worktree, 브랜치 `devkit`.
검증: `cd test-harness/mine/web && npm run typecheck`. `test-harness/devkit/**` 소스 읽지 말 것.

## Files to Read
- CLAUDE.md
- docs/phase/meeting-room/reservation/spec.md
- test-harness/mine/meeting_room/routers/bookings.py  ← 경로·상태코드·요청모델 source
- test-harness/mine/meeting_room/models.py             ← Booking/BookingCreate 계약
- test-harness/mine/web/lib/types.ts                   ← step4 산출(타입)
- test-harness/mine/web/lib/api.ts                     ← step4 산출(client, 확장 대상)
- test-harness/mine/web/app/rooms/page.tsx             ← step4 패턴 참고
- ⚠️ Do NOT read `test-harness/devkit/**` source.

## Open Questions
- 없음.

## Confirmed Design Choices
- `/bookings` 화면: SSR 목록 + `"use client"` 생성 폼 leaf + 취소 액션. 상호작용 leaf만 client.
- 캐싱 의도: bookings는 no-store(`cache: 'no-store'`).
- 409(충돌)/422(검증: 빈값·시간역전·과거시간)를 사용자에게 표시.
- 생성/취소 후 목록 갱신(revalidate/refresh 또는 server action 재요청).
- 프론트 컴포넌트 테스트 불필요 — tsc green이 기준.
- datetime은 ISO-8601 string. 폼에서 입력값을 ISO-8601(UTC offset 포함)로 직렬화하여 전송(spec의 aware 요구 준수).

## Tasks

### 1. `test-harness/mine/web/lib/api.ts` 확장(server-side client)
- `async function getBookings(roomId?: number): Promise<Booking[]>` — `GET {base}/bookings`(+ optional `?room_id=`). `cache: 'no-store'`. 방 미존재여도 200 빈 배열 수용.
- `async function createBooking(input: BookingCreate): Promise<{ ok: true; booking: Booking } | { ok: false; status: number; message: string }>` — `POST {base}/bookings`. 201 → ok. 409/422/404 → 상태코드와 메시지 추출(에러 표시용). throw 대신 결과 객체로 분기하는 시그니처 권장(서버 액션에서 UI 에러로 매핑하기 위함).
- `async function cancelBooking(bookingId: number): Promise<boolean>` — `DELETE {base}/bookings/{id}`. 204 → true, 404 → false.
- URL·메서드·상태코드는 backend 라우터와 정확히 일치(3-way 정합).

### 2. 파일 생성: `test-harness/mine/web/app/bookings/page.tsx` (서버 컴포넌트)
- `getBookings()` 호출 → 예약 목록 렌더(title, room_id, start/end, organizer). id asc는 backend 보장.
- 생성 폼 leaf와 취소 트리거를 배치. 목록 자체는 SSR.
- bookings no-store 의도 적용(api.ts에서).

### 3. 파일 생성: 생성 폼 leaf `test-harness/mine/web/app/bookings/BookingForm.tsx` (`"use client"`)
- 입력: room_id, title, start_time, end_time, organizer.
- submit 시 server action(또는 route handler)로 `createBooking` 호출. **route handler에 비즈니스 로직 중복 금지** — 단순 위임만(검증·충돌 판정은 FastAPI).
- 결과가 `ok:false`면 status별 사용자 메시지 표시:
  - 422 → "입력값을 확인하세요(빈값/시간 역전/과거 시간)" 류.
  - 409 → "해당 시간대에 이미 예약이 있습니다" 류.
  - 404 → "회의실을 찾을 수 없습니다" 류.
- 성공 시 목록 갱신(`router.refresh()` 또는 server action revalidate).

### 4. 취소 액션 — `test-harness/mine/web/app/bookings/` 내 (server action 또는 작은 client 트리거)
- `cancelBooking(id)` 호출 → 성공 시 목록 갱신. 404(이미 없음)는 무해 처리(메시지 또는 무시).

### 5. (선택) 서버 액션 파일 `test-harness/mine/web/app/bookings/actions.ts`
- `"use server"`로 create/cancel 위임 + revalidate. 폼/취소 트리거에서 호출. (App Router 패턴 일관성; 비즈니스 로직 없음.)

## Acceptance Criteria
```bash
cd test-harness/mine/web && npm run typecheck
```
- tsc 에러 0.
- `/bookings`가 SSR 목록 + `"use client"` 폼 leaf + 취소를 포함. 비-leaf는 client 아님.
- 409/422/404 분기가 UI 메시지로 매핑됨.
- api.ts의 bookings 경로/메서드/상태코드가 backend와 일치(3-way 대조 통과). bookings는 no-store.
- Next route handler/server action에 도메인(검증·충돌) 로직 중복 없음 — FastAPI 위임만.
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
