# Step 2: Backend — 도메인 모델 + 충돌 로직 + 주입형 Store
Assigned agent: backend-dev

## Working Directory
Repo root (`/Users/dongwoo/Desktop/notion-graph-rag`). 코드는 `test-harness/mine/` 하위에 작성. NO worktree, 브랜치 `devkit` 유지.
빌드/테스트는 `test-harness/devkit/.venv/bin/python` 인터프리터 사용(`CLAUDE.md` Build Verification Commands 참조). 단, **`test-harness/devkit/` 의 소스는 읽지 말 것**(비교 baseline).

## Files to Read
- CLAUDE.md
- docs/PRD.md
- docs/phase/meeting-room/reservation/spec.md
- ⚠️ Do NOT read `test-harness/devkit/**` source (가상환경 인터프리터만 사용 허용).

## Open Questions
- 없음(모든 결정 확정됨).

## Confirmed Design Choices
- datetime: 전 구간 UTC timezone-aware. 입력은 ISO-8601 offset 수용 후 내부 UTC 정규화. naive/aware 혼용 금지.
- ID: 엔티티별 단조 증가 in-memory 카운터, store가 insert 시 부여. `id: int`.
- 문자열 필드(`Room.name`, `Booking.title`, `Booking.organizer`)는 non-empty(`min_length=1`), `max_length=200`. `capacity > 0`(`gt=0`).
- 충돌: `a.start < b.end AND b.start < a.end`(반열림 `[start, end)`). 맞닿음(prev.end == next.start)은 충돌 아님.
- `end_time > start_time` 엄격. `end <= start`는 도메인 무효.
- 과거 시간 예약 거부: `start_time < now()`. "now" 기준은 **주입 가능**해야 한다(clock 파라미터/기본값). 테스트는 명시적 reference time 또는 far-future datetime 사용.
- 취소는 hard delete. status 필드 없음. 충돌 검사는 live row만 본다.
- 단일 in-memory `Store`(rooms/bookings dict + id 카운터). check-then-insert는 비원자적 — 단일 writer 전제, 락 없음, 갭에 `# RACE:` 주석.
- Seed 3 rooms at store init: 회의실 A(cap 4), 회의실 B(cap 8), 회의실 C(cap 12). bookings는 빈 상태로 시작.

## Tasks
이 step은 **프레임워크-free 도메인 계층 + Store**만. FastAPI router/import 금지(다음 step).

### 1. 파일 생성: `test-harness/mine/meeting_room/__init__.py`
- 빈 패키지 마커.

### 2. 파일 생성: `test-harness/mine/meeting_room/models.py`
Pydantic 모델 정의(프레임워크-free, FastAPI import 없음):
- `class Room` — 필드: `id: int`, `name: str (min_length=1, max_length=200)`, `capacity: int (gt=0)`.
- `class Booking` — 필드: `id: int`, `room_id: int`, `title: str (min_length=1, max_length=200)`, `start_time: datetime`, `end_time: datetime`, `organizer: str (min_length=1, max_length=200)`.
- `class BookingCreate` — 필드: `room_id: int`, `title: str (min_length=1, max_length=200)`, `start_time: datetime`, `end_time: datetime`, `organizer: str (min_length=1, max_length=200)`. (`id` 없음.)
- datetime 정규화 규칙: aware 입력을 UTC로 변환하는 validator/normalizer를 둔다. naive datetime 입력은 무효 처리(검증 실패)하거나 명시적으로 거부 — spec의 "naive/aware 혼용 금지" 준수.
- 도메인 무효 조건(시간역전 `end <= start`, 과거시간)은 모델 레벨이 아니라 **서비스/검증 계층**에서 다뤄도 되나, 시간역전은 모델 validator로 둘 수 있다. 단, 과거시간은 "now" 주입이 필요하므로 모델이 아닌 서비스 계층에서 처리한다(아래 4 참조).

### 3. 파일 생성: `test-harness/mine/meeting_room/conflict.py`
프레임워크-free 충돌 판정 모듈:
- `def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool` — 반환: `a_start < b_end and b_start < a_end`.
- `def has_conflict(new_start: datetime, new_end: datetime, existing: Iterable[Booking]) -> bool` — 동일 시간대 겹치는 기존 예약이 하나라도 있으면 True. (room 필터링은 호출측 책임 또는 인자로 전달된 existing이 이미 같은 방인 것으로 가정 — 시그니처/주석에 명시.)
- 어떤 router/FastAPI import도 없어야 한다.

### 4. 파일 생성: `test-harness/mine/meeting_room/store.py`
in-memory Store + "now" 주입형 검증 유틸:
- `class Store`:
  - 내부: `_rooms: dict[int, Room]`, `_bookings: dict[int, Booking]`, `_room_seq: int`, `_booking_seq: int`.
  - `__init__`: 카운터 0(또는 1 시작), seed 3 rooms(회의실 A cap4 / B cap8 / C cap12)를 `add_room` 경로로 삽입. bookings 빈 상태.
  - `add_room(name: str, capacity: int) -> Room` — 다음 id 부여 후 저장, 저장된 Room 반환.
  - `list_rooms() -> list[Room]` — id 오름차순.
  - `get_room(room_id: int) -> Room | None`.
  - `list_bookings(room_id: int | None = None) -> list[Booking]` — room_id 주어지면 해당 방만, 아니면 전체. id 오름차순.
  - `get_booking(booking_id: int) -> Booking | None`.
  - `add_booking(data: BookingCreate) -> Booking` — 다음 id 부여 후 저장, 저장된 Booking 반환. (충돌/방존재 검사는 호출 전제 — 또는 아래 create 헬퍼가 담당. 책임 경계를 주석으로 명시.)
  - `delete_booking(booking_id: int) -> bool` — 존재 시 삭제 후 True, 없으면 False.
- "now" 주입형 검증 함수(서비스 헬퍼) — `store.py` 또는 별도지만 프레임워크-free 모듈에:
  - `def validate_time_range(start: datetime, end: datetime, now: datetime) -> None` 또는 bool/예외 형태 — 시간역전(`end <= start`)·과거시간(`start < now`) 위반을 호출측이 422로 매핑할 수 있도록 신호(예: 도메인 예외 또는 (ok, reason) 반환). 시그니처를 명확히 하고 router가 상태코드로 변환하도록 한다.
  - **now는 반드시 파라미터로 주입**(기본값으로 `datetime.now(timezone.utc)` 허용하되 테스트는 명시 주입).
- create 경로(충돌 포함)를 store 또는 서비스 헬퍼로 둘 경우:
  - 검사 순서를 spec error precedence(검증→방존재→충돌)와 맞춘다.
  - check-then-insert 비원자 갭에 `# RACE: check-then-insert is not atomic; single-writer assumption. Future: DB exclusion constraint / row lock / transaction.` 주석을 단다.

### 5. 테스트(TDD: 충돌 predicate 단위 우선) — `test-harness/mine/tests/`
- `test-harness/mine/tests/__init__.py`(필요 시) + `test-harness/mine/tests/test_conflict.py`:
  - Red → Green 순으로 `overlaps`/`has_conflict` 단위 테스트 작성:
    - 완전 겹침, 부분 겹침, 포함, 맞닿음(prev.end == next.start) **비충돌**, 완전 분리 비충돌.
  - `validate_time_range`(주입 now): 시간역전, 과거시간(far-past vs 주입 now), 정상(far-future) 케이스.
  - Store 기본 동작: seed 3 rooms 존재/정렬, add_booking id 단조 증가, list 정렬, delete True/False.
- 모든 테스트는 fresh `Store()`로 격리. datetime은 UTC aware 사용.

## Acceptance Criteria
```bash
test-harness/devkit/.venv/bin/python -m pytest -q test-harness/mine/tests/test_conflict.py
```
- 위 단위 테스트 전부 통과.
- `meeting_room/conflict.py`, `meeting_room/models.py`, `meeting_room/store.py` 어디에도 FastAPI/router import 없음(프레임워크-free 확인).
- 변경 파일에 미해결 TODO/FIXME 없음(`# RACE:` 의도된 주석은 허용).

## Agent Return Protocol
When you finish, output a completion report in EXACTLY this format:
---
## Completion Report
- Status: PASS | FAIL | BLOCKED
- Summary: <one or two sentences>
- Files modified: <paths relative to repo root, under the target path>
- Test result: <passed N/N | failed N — failing cases>
- Blockers: <none | description>
---
