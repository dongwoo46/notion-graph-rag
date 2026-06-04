# 회의실 예약 (Meeting Room Reservation)

## Core Feature
회의실 목록 조회 → 시간 충돌을 방지한 예약 생성 → 예약 조회/취소를 제공하는 FastAPI 백엔드 + Next.js(App Router) 프론트엔드 풀스택 서비스.

## Considerations
- **Contract-first**: FastAPI 계약(URL·메서드·파라미터·Pydantic 응답모델·상태코드)을 먼저 확정한 뒤 프론트가 소비한다.
- **도메인 순수성**: 충돌 판정 로직은 프레임워크 의존 0인 모듈에 둔다(`routers` import 금지).
- **결정성(determinism)**: 과거 시간 예약 거부는 wall-clock에 의존하므로, "현재 시각" 기준은 주입 가능(injectable)하게 설계하여 테스트가 결정적이도록 한다.
- **시간 표현 일관성**: 전 구간 UTC timezone-aware. naive/aware 혼용 금지.
- **테스트 격리**: 테스트마다 새 `Store` 인스턴스(상태 누수 방지).
- 범위 외(out of scope): 인증, 예약 수정(edit), 사용 통계, SQLAlchemy/PostgreSQL.

## Trade-offs
- **In-memory Store vs DB**: 1차는 인메모리 dict + id 카운터. DB는 확장 단계로 미룸 → 단순성 우선, 충돌 불변식은 단일 writer 전제 하에서만 보장(아래 Consistency 참조).
- **Hard delete vs soft delete(status)**: 취소는 hard delete(DELETE → 204). status 필드 없음 → 충돌 검사는 항상 live row만 본다. 모델/로직 단순화 우선.
- **GET /bookings?room_id= 의 missing room 처리**: 404가 아니라 200 빈 리스트(필터 semantics). 단건 조회(`/rooms/{id}`)만 404 → 목록 필터는 존재성 검증 책임 없음.
- **과거 시간 예약**: 거부(422). 잘못된 시점 예약을 경계에서 차단 → 단, "now" 주입으로 테스트 결정성 확보.
- **Concurrency 락 vs 무락**: 인메모리 단계는 단일 writer 전제로 락 없음. check-then-insert 갭은 `# RACE:` 주석으로 명시하고 향후 DB exclusion constraint/락/트랜잭션으로 강제.

## Data Model & Invariants

### Entities
- **Room**
  - `id: int` — store가 insert 시 부여(단조 증가 카운터).
  - `name: str` — non-empty, `min_length=1`, `max_length=200`.
  - `capacity: int` — `> 0`(`gt=0`).
- **Booking**
  - `id: int` — store가 insert 시 부여(단조 증가 카운터).
  - `room_id: int`
  - `title: str` — non-empty, `min_length=1`, `max_length=200`.
  - `start_time: datetime` — UTC timezone-aware로 정규화.
  - `end_time: datetime` — UTC timezone-aware로 정규화.
  - `organizer: str` — non-empty, `min_length=1`, `max_length=200`.

### Invariants
1. **No overlap**: 한 회의실에서 시간이 겹치는 두 예약은 동시에 존재할 수 없다.
   - 충돌 판정(반열림 `[start, end)`): `a.start < b.end AND b.start < a.end`.
   - 맞닿음(prev.end == next.start)은 충돌 아님.
2. **Time ordering**: `end_time > start_time` 엄격(zero-length 불가). `end <= start` → 422.
3. **No past booking**: `start_time < now()`(UTC, 주입된 reference) → 422.
4. **Timezone**: 모든 datetime은 UTC aware. ISO-8601 offset 입력을 받아 내부에서 UTC로 정규화.

### Consistency
- 단일 in-memory `Store`가 `rooms`/`bookings` dict + 각 id 카운터를 보유. FastAPI dependency로 router에 주입.
- 예약 생성은 check-then-insert이며 **원자적이지 않다**.
  - 인메모리 단계: **단일 writer 전제**(락 없음). 검사와 삽입 사이의 갭을 코드에 `# RACE:` 주석으로 명시.
  - 향후 remedy: DB exclusion constraint / row-level lock / transaction으로 불변식 강제.
- 테스트는 매번 fresh store 사용(상태 격리).

## API (FastAPI contract)

명시적 경로, **trailing slash 없음**. 리소스별 `APIRouter`를 `main.py`에서 mount.

| 메서드 | 경로 | 설명 | 성공 | 에러 |
|---|---|---|---|---|
| GET | `/rooms` | 회의실 목록(id asc) | 200 `Room[]` | — |
| GET | `/rooms/{room_id}` | 회의실 단건 | 200 `Room` | 404(없음) |
| POST | `/bookings` | 예약 생성 | 201 `Booking` | 422(검증) / 404(방없음) / 409(충돌) |
| GET | `/bookings?room_id=` | 예약 목록(room_id 필터 선택, id asc) | 200 `Booking[]` | — |
| DELETE | `/bookings/{booking_id}` | 예약 취소(hard delete) | 204(no body) | 404(없음) |

### Pydantic 모델
- `Room { id: int, name: str, capacity: int }` — 응답 모델.
- `Booking { id: int, room_id: int, title: str, start_time: datetime, end_time: datetime, organizer: str }` — 응답 모델.
- `BookingCreate { room_id: int, title: str, start_time: datetime, end_time: datetime, organizer: str }` — POST 요청 모델. `id` 없음(server 부여).
  - 필드 제약: `title`/`organizer` `min_length=1, max_length=200`; datetime은 aware ISO-8601 수용 후 UTC 정규화.

### Error precedence (POST /bookings)
순서: **422 (Pydantic 검증: 빈값/시간역전/과거시간/타입) → 404 (room not found) → 409 (conflict)**.
- 시간역전(`end <= start`), 과거시간(`start < now`)은 422로 분류(요청 검증 경계).
- 방 존재 검사는 검증 통과 후. 충돌 검사는 방 존재 확인 후.

### Query/Ordering semantics
- `GET /bookings`: `room_id` 미지정 → 전체. 지정했으나 해당 방에 예약 없음(혹은 방 미존재) → **200 빈 리스트**(404 아님).
- 목록 응답(`/rooms`, `/bookings`)은 `id` 오름차순 정렬.

## Implementation Approach
- **models / domain** (`meeting_room/`): Pydantic 모델(`Room`, `Booking`, `BookingCreate`), 프레임워크-free 충돌 판정 함수, 주입 가능한 "now" 기준. `Store`(dict + 카운터, seed 3 rooms).
- **routers** (`meeting_room/routers/`): 리소스별 `APIRouter`(rooms, bookings). 도메인 함수를 호출하고 상태코드 매핑. `Store`는 FastAPI dependency 주입.
- **app** (`meeting_room/main.py`): FastAPI 인스턴스 + router mount + store dependency provider.
- **web client** (`web/lib/`): 계약을 1:1 미러링한 TS 타입(`types.ts`) + 서버사이드 typed fetch client.
- **screens** (`web/app/`): `/rooms`(SSR 목록), `/bookings`(SSR 목록 + `"use client"` 생성 폼 leaf + 취소 액션). 409/422 에러 노출. rooms revalidate / bookings no-store 캐싱 의도.

## Workflow
1. Browser → Next.js `/rooms` 서버 컴포넌트 → server-side fetch `GET /rooms` → FastAPI → Store(rooms, id asc) → 응답 → SSR 렌더.
2. Browser → `/bookings` 서버 컴포넌트 → `GET /bookings` 렌더. 생성 폼(`"use client"` leaf) submit → server action/route → `POST /bookings`(BookingCreate) → FastAPI: 422→404→409 precedence → Store check-then-insert(`# RACE:`) → 201 Booking. 에러는 UI에 노출.
3. 취소: cancel 액션 → `DELETE /bookings/{id}` → 204 → 목록 갱신.

## Out of Scope
- 인증/인가
- 예약 수정(edit/PATCH)
- 사용 통계/리포트
- SQLAlchemy/PostgreSQL 영속화
- CORS(현 단계 SSR fetch만, API base는 env var `API_BASE_URL`)
- 프론트엔드 컴포넌트 테스트(tsc green이 기준)
