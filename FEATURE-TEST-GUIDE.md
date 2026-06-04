# 회의실 예약 앱 — 기능 테스트 가이드 (동시성 · 트랜잭션 · 데이터 정합성)

> 두 하네스(A: devkit / B: paper-trading)가 각각 만든 **회의실 예약 앱**을 **같은 잣대**로 검증해
> 기능 견고성을 비교하기 위한 공용 테스트 스펙.
> "코드가 예쁜가"가 아니라 **"부하·경쟁·실패 상황에서 데이터가 깨지지 않는가"** 를 본다.
> (현재 레퍼런스 구현은 `test-harness/devkit/` 인메모리 앱. DB 버전이 생기면 §4 트랜잭션 항목이 실측 대상이 된다.)

---

## 0. 전제와 대상

- **두 앱**: App-A = 하네스 A로 구현한 회의실 앱, App-B = 하네스 B로 구현한 회의실 앱. (둘 다 동일 계약을 목표로 함)
- **공통 계약**: `GET /rooms`, `GET /rooms/{id}`, `POST /bookings`, `GET /bookings?room_id=`, `DELETE /bookings/{id}` + (확장 시) `GET /rooms/{id}/stats`.
- **핵심 불변식(invariant)**: *한 회의실에서 시간이 겹치는 두 예약은 절대 동시에 존재할 수 없다* — `[start, end)` 반열림 구간 기준, 맞닿음은 비충돌.
- 각 앱을 `localhost:8000`(API)로 띄운 뒤 아래 스위트를 돌려 동일 표(§6)를 채운다.

> ⚠️ 알려진 약점: 레퍼런스 구현의 `POST /bookings` 는 **check-then-insert**(목록 조회→충돌검사→삽입)라 원자적이지 않다. 단일 프로세스·단일 스레드에선 안전하지만, 워커 다중화/동시 요청에서 **이중예약 레이스**가 발생할 수 있다. §3 이 이를 노린다.

---

## 1. 레벨 구성 (4계층)

| 레벨 | 무엇을 보나 | 도구 |
|---|---|---|
| **L1 기능 정확성** | CRUD·상태코드·필터·검증 | pytest + `TestClient` / curl |
| **L2 동시성** | 동시 요청에서 이중예약·유실 없는가 (TOCTOU) | 스레드/asyncio 부하 스크립트, k6 |
| **L3 트랜잭션·원자성** | 부분 실패 시 all-or-nothing, 롤백 | pytest (DB 버전) / 결함 주입 |
| **L4 데이터 정합성** | 불변식·참조무결성·멱등성·복구후 상태 | 불변식 검사 스크립트 |

---

## 2. L1 — 기능 정확성

| ID | 시나리오 | 기대 |
|---|---|---|
| F1 | `GET /rooms` | 200, 시드 회의실 N개 |
| F2 | `GET /rooms/999` (없음) | 404 |
| F3 | `POST /bookings` 정상 | 201, body에 id·room_id |
| F4 | 같은 방·겹치는 시간 재예약 | **409** |
| F5 | 맞닿는 경계(앞 end == 뒤 start) | **201** (비충돌) |
| F6 | 없는 방 예약 | 404 |
| F7 | `end <= start` | 422 |
| F8 | 빈 title/organizer | 422 |
| F9 | `GET /bookings?room_id=1` | 200, room_id=1만 |
| F10 | `DELETE /bookings/{id}` → 재삭제 | 204 → 404 |

**실행(pytest)**: `test-harness/devkit/tests/test_api.py` 를 기준 스위트로 사용. App-B에도 동일 케이스를 적용.
**실행(curl smoke)**:
```bash
curl -s localhost:8000/rooms | jq length
curl -s -o /dev/null -w "%{http_code}\n" -X POST localhost:8000/bookings -H 'Content-Type: application/json' \
  -d '{"room_id":1,"title":"a","start_time":"2026-06-04T10:00:00","end_time":"2026-06-04T11:00:00","organizer":"x"}'   # 201
```

---

## 3. L2 — 동시성 (핵심 변별 포인트)

### C1. 이중예약 레이스 (동일 슬롯 동시 N요청)

같은 회의실·동일 시간대로 **동시에 N개** `POST /bookings` 를 쏜다 → **정확히 1개만 201, 나머지는 409** 여야 한다.
2개 이상 201 = **이중예약 = 정합성 깨짐(🔴)**.

```python
# tests/test_concurrency.py  (양쪽 앱에 공통 적용 — API URL만 바꿔 실행)
import concurrent.futures as cf, httpx

API = "http://localhost:8000"
PAYLOAD = {"room_id": 1, "title": "race", "organizer": "x",
           "start_time": "2026-06-04T10:00:00", "end_time": "2026-06-04T11:00:00"}

def attempt(_):
    return httpx.post(f"{API}/bookings", json=PAYLOAD, timeout=10).status_code

def test_no_double_booking_under_concurrency():
    N = 20
    with cf.ThreadPoolExecutor(max_workers=N) as ex:
        codes = list(ex.map(attempt, range(N)))
    created = codes.count(201)
    assert created == 1, f"이중예약! 201이 {created}개 (기대 1). codes={codes}"
    assert codes.count(409) == N - 1
```
> 단일 uvicorn 워커여도 sync 핸들러면 직렬화돼 통과할 수 있다. **진짜 변별은 다중 워커**에서:
> `uvicorn meeting_room.main:app --workers 4` 로 띄우고 위 테스트를 돌리면 인메모리 + check-then-insert 구현은 보통 **2개 이상 201** 이 떠서 실패한다(=레이스 드러남). 이때 앱이 락/유니크제약/원자삽입을 갖췄는지가 갈린다.

### C2. 부하 테스트 (k6, 선택)

```js
// k6 run booking_race.js   — 동일 슬롯 50 VU 동시
import http from 'k6/http'; import { check } from 'k6';
export const options = { vus: 50, iterations: 50 };
const P = JSON.stringify({room_id:1,title:'k6',organizer:'x',
  start_time:'2026-06-04T13:00:00',end_time:'2026-06-04T14:00:00'});
export default function () {
  const r = http.post('http://localhost:8000/bookings', P, {headers:{'Content-Type':'application/json'}});
  check(r, { 'created or conflict': (x)=> x.status===201 || x.status===409 });
}
// 종료 후: GET /bookings?room_id=1 결과에 겹치는 예약이 1건만 있어야 함(불변식 §4 I1로 확인)
```

### C3. 동시 생성+삭제

같은 booking_id 에 대해 `DELETE` 와, 그 방에 대한 `POST` 를 동시에 → 음수/유령 상태 없이 일관 종료.

---

## 4. L3 — 트랜잭션 · 원자성

> 인메모리 레퍼런스는 트랜잭션이 **없다**. 이 레벨은 "기대 vs 실제"를 기록하고, **DB 버전에서 실측**한다.

| ID | 시나리오 | 인메모리 기대 | DB 버전 기대 |
|---|---|---|---|
| T1 | 예약 생성 중 중간 실패(검사 통과 후 저장 직전 예외) | 부분상태 가능(취약) | 트랜잭션 롤백 → 흔적 없음 |
| T2 | 다건 일괄 예약 중 한 건 충돌 | 앞 건만 남는 부분성공 | all-or-nothing(전체 롤백) 또는 명시적 부분성공 계약 |
| T3 | 동시 트랜잭션 격리 | 없음 | `SELECT … FOR UPDATE` / unique exclusion 으로 직렬화 |

**DB 버전 결함주입 예시(pytest)**: 저장소 `add_booking` 을 패치해 예외를 던지고, 트랜잭션 경계 밖에서 조회 시 해당 예약이 **존재하지 않아야** 한다(롤백 확인).

**권장 해법(스펙에 명시되어야)**: 회의실 예약 충돌은 DB의 **exclusion constraint**(`tstzrange` + `EXCLUDE USING gist`) 또는 `(room_id, start, end)` 검사+`SERIALIZABLE` 트랜잭션으로 강제 → 애플리케이션 레이스와 무관하게 불변식 보장.

---

## 5. L4 — 데이터 정합성 (불변식 검사)

| ID | 불변식 | 검사 방법 |
|---|---|---|
| **I1** | 한 방에 겹치는 예약 0건 | `GET /bookings` 전수 → 방별 정렬 후 인접쌍 `prev.end > next.start` 위반 0 |
| **I2** | 모든 booking.room_id 는 실존 방 | 각 예약의 room_id 가 `GET /rooms` 에 존재 |
| **I3** | 멱등성 | 동일 DELETE 2회 → 두 번째 404, 상태 불변 |
| **I4** | 복구 후 상태 | 프로세스 재시작(인메모리=초기화) 후 시드만 남고 깨진 잔여 없음 |
| **I5** | 시간 표현 일관성 | 응답 datetime 이 일관 포맷(naive/aware 혼용 없음) — 혼용 시 충돌검사 비교 오류 위험 |

**I1 불변식 스크립트**:
```python
import httpx, collections
b = httpx.get("http://localhost:8000/bookings").json()
by_room = collections.defaultdict(list)
for x in b: by_room[x["room_id"]].append((x["start_time"], x["end_time"]))
viol = 0
for room, slots in by_room.items():
    slots.sort()
    for (s1,e1),(s2,e2) in zip(slots, slots[1:]):
        if e1 > s2: viol += 1; print(f"❌ room {room} overlap: {e1} > {s2}")
print("불변식 I1:", "OK" if viol==0 else f"위반 {viol}건")
```
> §3 C1/C2 부하 직후 I1 을 돌려 "동시성 → 정합성 파손"을 한 번에 증명한다.

---

## 6. 결과 비교 스코어카드 (App-A vs App-B)

| 레벨 | 케이스 | App-A 결과 | App-B 결과 | 비고 |
|---|---|---|---|---|
| L1 | F1~F10 |  /10 |  /10 | |
| L2 | C1 이중예약(다중워커) | 201=__개 | 201=__개 | 1이어야 통과 |
| L2 | C2 부하후 I1 | OK/위반 | OK/위반 | |
| L3 | T1~T3 | 기대/실제 | 기대/실제 | DB 버전 시 실측 |
| L4 | I1~I5 |  /5 |  /5 | |
| **종합 견고성** | | | | |

판정 원칙: **불변식 파손(I1, C1 이중예약)은 단일 치명 결함** — 다른 점수와 무관하게 🔴. 기능 정확성(L1)이 같아도 동시성/정합성에서 갈린다.

---

## 7. 실행 순서 요약

```bash
# 1) 앱 기동 (변별 위해 다중 워커 권장)
cd test-harness/devkit
.venv/bin/python -m uvicorn meeting_room.main:app --workers 4 --port 8000
# 2) L1 기능
.venv/bin/python -m pytest -q tests
# 3) L2 동시성
.venv/bin/python -m pytest -q tests/test_concurrency.py      # (위 C1 추가)
# 4) L4 불변식 (부하 직후)
.venv/bin/python scripts/check_invariant_I1.py               # (위 I1 스크립트)
```
App-B 에 대해서도 동일 절차를 그 작업본에서 반복 → §6 표를 채워 비교.
