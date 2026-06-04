# 회의실 예약 (devkit 하네스 테스트 빌드)

`.claude/` devkit 하네스가 실제로 동작하는지 검증하기 위한 풀스택 예제입니다.
백엔드(FastAPI 계약) + 프론트(Next.js, 계약 소비)로 구성되며, contract-first 로 통합되어 있습니다.

## 구조

```
test-harness/devkit/
├── meeting_room/        FastAPI 백엔드 (계약·도메인)
│   ├── main.py          앱 진입점 (uvicorn meeting_room.main:app)
│   ├── models.py        Room / Booking / BookingCreate (core·계약)
│   ├── services.py      예약 충돌 로직 (core·하중, 순수함수)
│   ├── storage.py       인메모리 저장소 (완충실)
│   └── routers/         rooms.py, bookings.py
├── tests/               pytest (충돌 로직 + API 계약) — verify-gate 가 Stop 시 실행
├── web/                 Next.js App Router 프론트
│   ├── lib/             types.ts(계약 타입), api.ts(typed 클라이언트)
│   └── app/             rooms/, bookings/ 화면 + server actions
├── docker-compose.yml   백+프론트 통합 실행
├── Dockerfile           백엔드 이미지
└── web/Dockerfile       프론트 이미지
```

## API 계약

| 메서드 | URL | 설명 | 응답 |
|---|---|---|---|
| GET | `/rooms` | 회의실 목록 | `Room[]` |
| GET | `/rooms/{id}` | 회의실 단건 | `Room` / 404 |
| POST | `/bookings` | 예약 생성 (중복 방지) | 201 `Booking` / 404 방없음 / 409 충돌 / 422 시간오류 |
| GET | `/bookings?room_id=` | 예약 목록 (필터) | `Booking[]` |
| DELETE | `/bookings/{id}` | 예약 취소 | 204 / 404 |

---

## 실행 방법 1 — Docker Compose (권장)

백엔드와 프론트를 한 번에 띄웁니다.

```bash
cd test-harness/devkit
docker compose up --build
```

- 백엔드: http://localhost:8000  (문서: http://localhost:8000/docs)
- 프론트: http://localhost:3000

종료:

```bash
docker compose down
```

### 동작 확인

1. 브라우저로 http://localhost:3000 접속 → "회의실" / "예약" 메뉴 확인
2. **회의실 목록**: http://localhost:3000/rooms → 시드 3개(대회의실/소회의실 A/포커스룸) 표시
3. **예약하기**: http://localhost:3000/bookings → 폼에서 회의실·시간 선택 후 예약 → 목록에 추가
4. **중복 방지 확인**: 같은 회의실·겹치는 시간으로 다시 예약 → "이미 예약된 시간대입니다." 에러 표시
5. **취소**: 예약 항목의 "취소" 버튼 → 목록에서 제거

### API 직접 확인 (curl)

```bash
# 회의실 목록
curl http://localhost:8000/rooms

# 예약 생성
curl -X POST http://localhost:8000/bookings \
  -H "Content-Type: application/json" \
  -d '{"room_id":1,"title":"주간회의","start_time":"2026-06-04T10:00:00","end_time":"2026-06-04T11:00:00","organizer":"dongwoo"}'

# 중복 예약 → 409
curl -i -X POST http://localhost:8000/bookings \
  -H "Content-Type: application/json" \
  -d '{"room_id":1,"title":"중복","start_time":"2026-06-04T10:30:00","end_time":"2026-06-04T11:30:00","organizer":"someone"}'

# 예약 목록 (room_id 필터)
curl "http://localhost:8000/bookings?room_id=1"
```

> 저장소는 **인메모리**입니다 — 컨테이너를 내리면 예약이 초기화됩니다(시드 회의실만 복구).

---

## 실행 방법 2 — 로컬 (Docker 없이)

### 백엔드

```bash
cd test-harness/devkit
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m uvicorn meeting_room.main:app --reload --port 8000
```

### 프론트 (별도 터미널)

```bash
cd test-harness/devkit/web
npm install
API_BASE_URL=http://localhost:8000 npm run dev
```

→ http://localhost:3000 접속.

---

## 테스트

```bash
# 백엔드 (프로젝트 루트에서 — verify-gate 와 동일 명령)
test-harness/devkit/.venv/bin/python -m pytest -q test-harness/devkit/tests

# 프론트 타입체크 스모크
cd test-harness/devkit/web && npm run typecheck
```

---

## 하네스 메모

- 이 프로젝트는 `.claude/stack-profile.json` 이 **T2** 로 설정되어 있고,
  `verifyCommand` 가 위 pytest 명령으로 등록되어 있습니다 → **세션 종료(Stop) 시 verify-gate 가 자동 실행**, 실패하면 종료가 차단됩니다.
- `boundaries` 규칙: 백엔드 `services.py`(core)가 `routers`(web 계층)를 import 하지 못하도록 boundary-guard 가 강제합니다.
- 프론트 시각 검증(`/verify-web`, Playwright)은 `.claude/settings.local.json` 에서 `playwright` MCP 를 활성화해야 동작합니다.
