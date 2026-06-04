# Step 3: Backend — FastAPI 라우터 + main.py 배선 + 계약/상태코드 테스트
Assigned agent: backend-dev

## Working Directory
Repo root (`/Users/dongwoo/Desktop/notion-graph-rag`). 코드는 `test-harness/mine/` 하위. NO worktree, 브랜치 `devkit`.
인터프리터: `test-harness/devkit/.venv/bin/python`(소스는 읽지 말 것).

## Files to Read
- CLAUDE.md
- docs/PRD.md
- docs/phase/meeting-room/reservation/spec.md
- test-harness/mine/meeting_room/models.py        ← step 2 산출
- test-harness/mine/meeting_room/conflict.py       ← step 2 산출
- test-harness/mine/meeting_room/store.py          ← step 2 산출
- ⚠️ Do NOT read `test-harness/devkit/**` source.

## Open Questions
- 없음.

## Confirmed Design Choices
- 명시적 경로, **trailing slash 없음**: GET `/rooms`, GET `/rooms/{room_id}`, POST `/bookings`, GET `/bookings`, DELETE `/bookings/{booking_id}`.
- 리소스별 `APIRouter`(rooms, bookings)를 `main.py`에서 mount.
- Store는 FastAPI dependency로 주입(provider 함수). 테스트는 dependency override로 fresh store 주입.
- 응답은 항상 명시적 Pydantic 응답모델(raw store 객체 반환 금지). 목록은 id asc.
- **Error precedence (POST /bookings)**: 422(Pydantic 검증: 빈값/시간역전/과거시간/타입) → 404(room not found) → 409(conflict).
  - 시간역전·과거시간은 422로 매핑. 과거시간 판정의 "now"는 step 2의 주입형 기준 사용(라우터/dependency에서 주입; 테스트는 결정성 위해 far-future 사용 또는 now override).
- GET `/bookings?room_id=`: room_id optional. 미지정→전체. 지정했으나 방 없음/예약 없음 → **200 빈 리스트**(404 아님).
- DELETE → **204 no body**. 없으면 404.
- POST → 201 + 전체 `Booking`(server 부여 id).

## Tasks

### 1. 파일 생성: `test-harness/mine/meeting_room/dependencies.py` (또는 main.py 내 provider)
- `def get_store() -> Store` — FastAPI `Depends` 대상 provider. 기본은 모듈 레벨 단일 Store 인스턴스 반환(프로세스 수명 동안 유지). 테스트는 `app.dependency_overrides[get_store]`로 교체 가능해야 한다.
- 필요 시 "now" provider도 분리(`def get_now() -> datetime` 기본 `datetime.now(timezone.utc)`) → 테스트 결정성 위해 override 가능. (또는 far-future 데이터로 회피 — step 산출물에 선택 명시.)

### 2. 파일 생성: `test-harness/mine/meeting_room/routers/__init__.py`

### 3. 파일 생성: `test-harness/mine/meeting_room/routers/rooms.py`
- `router = APIRouter()` (prefix/tag는 구현 재량, 단 최종 경로가 `/rooms`로 떨어지도록).
- `GET /rooms` → `response_model=list[Room]` — `store.list_rooms()`(id asc) 반환.
- `GET /rooms/{room_id}` → `response_model=Room` — 없으면 `HTTPException(404)`.
- Store는 `Depends(get_store)`. 도메인 로직 중복 금지(store/conflict 호출만).

### 4. 파일 생성: `test-harness/mine/meeting_room/routers/bookings.py`
- `router = APIRouter()`.
- `POST /bookings` → `status_code=201, response_model=Booking`, body `BookingCreate`:
  1. (Pydantic가 빈값/타입 422 자동 처리)
  2. 시간역전(`end <= start`)·과거시간(`start < now`) → 422(`HTTPException(422)` 또는 검증기 신호를 422로 매핑). **이 검사가 방존재/충돌보다 먼저.**
  3. `store.get_room(room_id)` 없음 → 404.
  4. 같은 방의 live 예약과 `has_conflict` → 409.
  5. 통과 → `store.add_booking(data)` → 201 Booking. check-then-insert 갭 `# RACE:` 주석(step2 헬퍼 재사용 시 거기 표기로 충분).
- `GET /bookings` → `response_model=list[Booking]`, query `room_id: int | None = None` — `store.list_bookings(room_id)`(id asc). 방 미존재여도 200 빈 리스트.
- `DELETE /bookings/{booking_id}` → `status_code=204` (응답 본문 없음) — `store.delete_booking` False면 404.
- Store는 `Depends(get_store)`. now가 필요하면 `Depends(get_now)` 주입.

### 5. 파일 생성: `test-harness/mine/meeting_room/main.py`
- `app = FastAPI()`.
- `app.include_router(rooms.router)` / `app.include_router(bookings.router)` — 최종 경로가 spec 표와 정확히 일치(trailing slash 없음)하도록.
- (선택) 헬스/루트 핸들러는 추가하지 않는다(범위 외).

### 6. 계약/API 테스트 — `test-harness/mine/tests/test_api.py`
- `TestClient`(FastAPI) + `app.dependency_overrides[get_store]`로 **fresh Store per test**.
- 모든 상태코드 커버:
  - `GET /rooms` → 200, seed 3개, id asc.
  - `GET /rooms/{id}` → 200(존재) / 404(없음).
  - `POST /bookings` 정상(far-future) → 201 + id 부여된 Booking.
  - `POST /bookings` 빈 title/organizer → 422.
  - `POST /bookings` 시간역전(`end <= start`) → 422.
  - `POST /bookings` 과거시간(`start < now`) → 422 (now override 또는 far-past 데이터).
  - `POST /bookings` 없는 room_id → 404.
  - `POST /bookings` 같은 방 시간겹침 → 409. 맞닿음(prev.end == next.start) → 201(비충돌).
  - **Error precedence**: 잘못된 검증 + 없는 방 동시 → 422 우선. 검증 통과 + 없는 방 → 404. 검증·방존재 통과 + 충돌 → 409.
  - `GET /bookings` 필터: 미지정 전체 / room_id 지정 해당 방만 / 방 미존재 → 200 빈 리스트.
  - `DELETE /bookings/{id}` → 204(존재) / 404(없음). 삭제 후 충돌 검사에서 제외되는지(live only) 확인.
- 응답 JSON이 Pydantic 모델 형태와 일치(필드명/타입) 확인.

## Acceptance Criteria
```bash
test-harness/devkit/.venv/bin/python -m pytest -q test-harness/mine/tests
```
- `test_conflict.py`(step2) + `test_api.py` 전부 통과.
- 200/201/204/404/409/422 모든 상태코드가 테스트로 커버됨.
- 도메인 로직이 router에 중복되지 않음(store/conflict 호출만). router는 도메인 모듈을 import하되 도메인 모듈은 router를 import하지 않음(3-way 정합 위해 경로/메서드/상태코드 spec 표와 일치).
- 변경 파일에 미해결 TODO/FIXME 없음(`# RACE:` 주석 허용).
- **계약 동결 신호**: 이 step 완료 시 FastAPI 계약이 동결되어 프론트 step(4)이 시작 가능(index.json parallel_groups 참고).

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
