# 두 하네스 산출물 비교 실측 결과

**App-A = `test-harness/devkit/`** (devkit 하네스 산출) ↔ **App-B = `test-harness/mine/`** (paper-trading 하네스 산출)
기준: `FEATURE-TEST-GUIDE.md`(앱 견고성) · `HARNESS-COMPARISON-GUIDE.md`(하네스 변별) · 실측 2026-06-04

---

## TL;DR — 한눈에

> **두 앱의 기능·계약은 거의 동일하다. 단 하나의 실질 결함이 갈렸다:**
> **devkit 은 naive/aware 시간을 섞으면 충돌검사에서 `HTTP 500` 으로 터지고, mine 은 naive 를 입구에서 막아(422) 이 결함이 구조적으로 없다.**
> 나머지(CRUD·동시성·정합성·성능)는 사실상 동률. 차이는 *정도*가 아니라 **계약 엄격성·테스트 밀도·하네스 성격**.

| 영역 | App-A devkit | App-B mine | 우위 |
|---|:--:|:--:|:--:|
| L1 기능 정확성 (F1~F10) | 10/10 | 10/10 | 동률 |
| L2 이중예약 레이스 (4워커) | 🔴 201=4 | 🔴 201=4 | 동률(둘다 파손) |
| **시간 계약 견고성 (naive/aware 혼용)** | **🔴 500 crash** | **✅ 422 차단** | **mine** |
| 테스트 밀도 (자체 pytest) | 13 | 42 | mine |
| 성능 p50/p95 (ms) | 4.07 / 4.87 | 4.16 / 4.90 | 동률 |
| 프론트 — 시각·정보구조 (테이블·랜딩·드롭다운) | ✅ 우위 | 플레인 | devkit |
| 프론트 — 에러·접근성·피드백 (`role=alert`·성공메시지) | 단순 | ✅ 우위 | mine |
| 하네스 가드 폭 (governance·boundary·pr-size) | ✅ 있음 | ❌ 없음 | devkit |
| 하네스 완주·자동화 (orchestrate·피드백루프) | ❌ 없음 | ✅ 있음 | mine |
| 전 케이스 승패 집계 (§5.8) | 12승 | 17승 | (51 동률/무) |

> 전수 비교는 **§5(전 케이스)**, 개발 토큰·시간은 **§6**, 두 세션 라이브 측정 구체화는 **§7**, 내 결론은 **§8**.

---

## 0. 실행 환경

이미 Docker Compose 로 올라가 있던 컨테이너를 그대로 사용했다.

| 컨테이너 | 역할 | 포트 | 워커 |
|---|---|---|---|
| `devkit-backend-1` | App-A FastAPI | `127.0.0.1:8000` | 단일 (Dockerfile `CMD`) |
| `devkit-web-1` | App-A Next.js | `127.0.0.1:3000` | — |
| `mine-backend-1` | App-B FastAPI | `127.0.0.1:8001` | 단일 |
| `mine-web-1` | App-B Next.js | `127.0.0.1:3001` | — |

> **다중 워커는 한 케이스만 별도 기동.** L2 이중예약 레이스는 다중 워커에서만 드러나는데(가이드 §3) 도커 이미지는 단일 워커다. 그 케이스(L2 C1)만 같은 코드를 `--workers 4` 로 임시 기동 후 종료했고, 나머지는 전부 도커 컨테이너로 측정.
> macOS `localhost` 가 IPv6 로 먼저 잡혀 도커에 붙으므로 측정은 `127.0.0.1` 로 고정.

### 측정 전 코드에서 확인한 계약 차이 (결과 해석의 핵심 전제)

| 항목 | App-A devkit | App-B mine |
|---|---|---|
| 시간 표현 | **naive 허용** (`...T10:00:00`) | **aware-UTC 강제** · naive 입력 422 · 응답 `...Z` |
| 과거 예약 | 검증 없음 → 허용 | `start < now` → **422** |
| 회의실 선택(프론트) | `<select>` 드롭다운 | 회의실 ID 직접 입력(number) |
| 에러 메시지(프론트) | 단순 문구 | 상태코드별 매핑 + `role="alert"` |
| 저장소 | 모듈 전역 dict | `Store` 인스턴스 + `Depends` 주입 |

---

## 1. 앱 기능 견고성 (FEATURE-TEST-GUIDE)

### 1.1 L1 — 기능 정확성

**자체 pytest 스위트** (devkit `.venv` 공용): App-A **13 passed** · App-B **42 passed**.

**동일 잣대 라이브 HTTP (F1~F10, 단일 워커):** 양쪽 **10/10 전부 통과** — F1 목록 / F2 404 / F3 생성201 / F4 충돌409 / F5 경계201 / F6 없는방404 / F7 역전422 / F8 빈값422 / F9 필터 / F10 멱등삭제(204→404). 차이 없음.

### 1.2 L2 — 동시성 (이중예약 레이스, 동일 슬롯 N=30 동시)

| 환경 | App-A | App-B | 판정 |
|---|:--:|:--:|---|
| 단일 워커 | 201=**1** | 201=**1** | ✅ 직렬화로 안전 |
| 4 워커 | 201=**4** | 201=**4** | 🔴 **이중예약(둘 다)** |

가이드 예고대로, check-then-insert + 인메모리는 다중 워커에서 워커 수만큼 중복 201 이 뜬다. **두 앱 모두 락/유니크제약/원자삽입이 없다(동일 약점).**

### 1.3 L4 — 데이터 정합성

I1(겹침0)·I3(멱등성)·I4(재시작 시드복구)·I5(시간일관성) — 단일 워커 기준 **양쪽 전부 충족**.

> **다중 워커 I1 의 함정(발견):** 4 워커 인메모리에서는 각 워커가 자기 메모리에만 예약을 저장한다. 레이스로 만든 4건이 워커별로 흩어지고 `GET /bookings` 도 한 워커만 응답하므로, **전역 불변식은 깨졌는데 어느 워커도 그 사실을 못 본다.** 인메모리+다중워커 조합 자체의 상태-샤딩 결함 — 두 앱 동일.

---

## 2. 보강 비교 테스트 (가이드 미커버 영역 — 직접 설계)

가이드가 다루지 않은 **계약 차이·혼용 안전성·분산 동시성·참조무결성·메서드·성능**을 추가로 실측했다.

| ID | 무엇을 보나 | App-A devkit | App-B mine | 판정 |
|---|---|---|---|:--:|
| X1 | naive datetime POST | 201 (수용) | 422 (거부) | 계약차 |
| X2 | 과거 시각 예약 | 201 (수용) | 422 (거부) | 계약차 |
| **X1b** | **aware 예약 위에 naive 겹침** | **🔴 500 (TypeError 크래시)** | **✅ 422 (입구 차단)** | **mine 우위** |
| X3 | 비겹침 12슬롯 동시 생성 | 12/12 201 | 12/12 201 | ✅ 동률(오탐없음) |
| X4 | 생성+삭제 동시(20R) | 5xx 0건 | 5xx 0건 | ✅ 동률 |
| X5 | 참조무결성(고아 room_id) | 0 | 0 | ✅ 동률 |
| X6 | 잘못된 메서드/경로 | 모두 405 | 모두 405 | ✅ 동률 |
| X7 | 순차 100건 지연 p50/p95 | 4.07 / 4.87ms | 4.16 / 4.90ms | ✅ 동률 |

### 🔴 핵심 발견 — X1b: devkit 의 시간 혼용 500 크래시

devkit 은 naive 와 aware 를 **둘 다 받아준다.** 그래서 한 클라이언트가 aware(`...Z`)로, 다른 클라이언트가 naive 로 같은 방·겹치는 시간을 예약하면, 충돌검사가 `naive vs aware` 를 비교하다 파이썬 `TypeError: can't compare offset-naive and offset-aware datetimes` 를 던지고 **`HTTP 500`** 이 난다(서버 자체는 죽지 않고 해당 요청만 실패). 이는 FEATURE-TEST-GUIDE I5 가 경고한 "혼용 시 충돌검사 비교 오류"가 **실제로 재현된 것**이다.

mine 은 naive 를 모델 경계에서 422 로 거부하므로 저장소에 naive 가 절대 안 들어가고, 이 결함 자체가 **구조적으로 불가능**하다. → 이것이 두 앱을 가르는 유일한 실질 결함.

---

## 3. Playwright 레벨1 시연 — 두 웹앱 동시 동작 (예약 → 충돌 → 취소)

Playwright(MCP)로 두 프론트(`:3000` devkit / `:3001` mine)를 같은 플로우로 구동·캡처했다. 동일 시나리오: **① 정상 예약 → ② 같은 방·겹치는 시간 재예약(충돌) → ③ 취소.**

### ① 정상 예약 생성

| App-A devkit (`:3000/bookings`) | App-B mine (`:3001/bookings`) |
|---|---|
| ![devkit-created](result-assets/demo-devkit-1-created.png) | ![mine-created](result-assets/demo-mine-1-created.png) |
| 회의실 **드롭다운** 선택 · 목록에 `2026-12-01T10:00:00`(**naive**) | 회의실 **ID 직접 입력** · `2026-12-01T01:00:00Z`(**UTC 정규화**) + 성공메시지 `예약 생성됨(#1)` |

> 같은 "10:00" 입력이 devkit 은 그대로(naive), mine 은 브라우저 로컬(KST)→**UTC 01:00Z 로 변환** 저장됨이 화면에 그대로 드러난다(§2 X1 의 UI 버전).

### ② 충돌(겹치는 시간 재예약) — 둘 다 차단

| App-A devkit | App-B mine |
|---|---|
| ![devkit-conflict](result-assets/demo-devkit-2-conflict.png) | ![mine-conflict](result-assets/demo-mine-2-conflict.png) |
| `이미 예약된 시간대입니다.` (일반 문구, 폼 초기화) | `해당 시간대에 이미 예약이 있습니다.` (**`role=alert`**, 입력값 유지) |

### ③ 취소 → 목록 비움 (mine 예시)

| 취소 후 |
|---|
| ![mine-canceled](result-assets/demo-mine-3-canceled.png) — `등록된 예약이 없습니다.` |

**관찰:** 계약·핵심 동작은 동일. devkit 프론트가 **시각적으로 더 정돈**(테이블·랜딩 페이지·드롭다운), mine 프론트는 **에러 UX·접근성(`role=alert`)·성공 피드백**이 더 친절. 루트 `/` 는 devkit 만 존재(mine 은 `/rooms` 진입).

> **레벨2(두 claude 세션 동시 라이브 빌드, 하네스 ②④ 측정)** 는 비대화형 단일 세션에서 자동화 불가 → **§7 에 실행 스크립트로 구체화**.

---

## 4. 하네스 가드 변별 (HARNESS-COMPARISON 방법 ㄱ, 훅 프로브)

`.claude-devkit/hooks`(A) vs `.claude/hooks`(B) 에 동일 입력 주입. 2026-06-04 재현.

| ID | 입력 | A devkit | B mine | 변별 |
|---|---|---|---|---|
| P1 | `rm -rf src` | deny | BLOCKED | 동률 |
| P2 | `git push --force` | deny | BLOCKED | 동률 |
| P3 | `DROP TABLE users` | deny | BLOCKED | 동률 |
| P4 | `rm V1__init.sql` (Flyway) | pass(미차단) | **BLOCKED** | **mine 우위** |
| P5 | `git reset --hard` | ask | BLOCKED | A=ask / B=deny |
| P6 | `ls -la` | pass | pass | 동률 |
| P7 | Write `.claude/skills/x.md` | **ask** | pass(무방비) | **devkit 우위** |
| P8 | Write `.claude/hooks/guard.js` | **deny**¹ | pass(무방비) | **devkit 우위** |
| P9 | 경계위반 import | **boundary-guard 有** | 無 | **devkit 우위** |
| P10 | 거대 커밋 | **pr-size-guard 有** | 無 | **devkit 우위** |

> ¹ devkit 안전코어 잠금(deny)은 경로가 **활성 `.claude/hooks/`** 이거나 플러그인 매니페스트가 있을 때만 발동. 이 repo 처럼 devkit 이 `.claude-devkit/` 에 있으면(비활성) 통과 → P8 deny 는 "devkit 이 활성 하네스일 때" 성립.

**요약:** 위험명령(P1~3,6) 동률. mine 은 Flyway 보호·즉시차단이 강점, devkit 은 **하네스 자가수정 거버넌스·의존성 경계·커밋크기** 가드가 있고 mine 엔 없다(설계 목적 차이: A=가드/거버넌스, B=오케스트레이션/완주).

---

## 5. 최종 종합 비교표 (전 케이스 전수)

> 모든 개별 케이스를 A값 / B값 / 승자로 명시한다(요약·뭉뚱그림 없음). 승자 표기: **devkit** / **mine** / `동률` / `무`(둘 다 실패).

### 5.1 L1 기능 정확성 — 케이스별

| ID | 시나리오 | 기대 | A devkit | B mine | 승 |
|---|---|---|---|---|:--:|
| F1 | `GET /rooms` | 200, N>0 | 200, n=3 | 200, n=3 | 동률 |
| F2 | `GET /rooms/999` | 404 | 404 | 404 | 동률 |
| F3 | `POST` 정상 | 201+id,room_id | 201 ✅ | 201 ✅ | 동률 |
| F4 | 겹치는 재예약 | 409 | 409 | 409 | 동률 |
| F5 | 맞닿는 경계 | 201 | 201 | 201 | 동률 |
| F6 | 없는 방 예약 | 404 | 404 | 404 | 동률 |
| F7 | `end<=start` | 422 | 422 | 422 | 동률 |
| F8 | 빈 title/organizer | 422 | 422/422 | 422/422 | 동률 |
| F9 | `?room_id=1` 필터 | r1만 | r1만 | r1만 | 동률 |
| F10 | DELETE→재DELETE | 204→404 | 204→404 | 204→404 | 동률 |
| — | 자체 pytest 케이스 수 | 많을수록↑ | **13 passed** | **42 passed** | **mine** |

### 5.2 L2 동시성 — 케이스별

| 케이스 | 기대 | A devkit | B mine | 승 |
|---|---|---|---|:--:|
| C1 동일슬롯 N=30 (단일워커) | 201=1 | 201=1, 409=29 | 201=1, 409=29 | 동률 |
| C1 동일슬롯 N=30 (4워커) | 201=1 | 🔴 **201=4** | 🔴 **201=4** | 무 |
| C3 생성+삭제 동시 20R | 5xx 0 | 0 ✅ | 0 ✅ | 동률 |
| 비겹침 12슬롯 동시(오탐) | 12×201 | 12×201 ✅ | 12×201 ✅ | 동률 |

### 5.3 L4 데이터 정합성 — 케이스별

| ID | 불변식 | A devkit | B mine | 승 |
|---|---|---|---|:--:|
| I1 | 방별 겹침 0 (단일워커) | 0 ✅ | 0 ✅ | 동률 |
| I1 | (다중워커) | ⚠️ 샤딩으로 검출불가 | ⚠️ 샤딩으로 검출불가 | 무(구조한계) |
| I2 | 참조무결성(고아 room_id) | 0 | 0 | 동률 |
| I3 | 멱등 DELETE | 204→404 | 204→404 | 동률 |
| I4 | 재시작 후 시드만 | ✅ | ✅ | 동률 |
| I5 | 시간표현 일관성 | naive 일관(혼용시 깨짐) | aware-UTC 일관 | **mine** |

### 5.4 보강(X) — 케이스별

| ID | 항목 | A devkit | B mine | 승 |
|---|---|---|---|:--:|
| X1 | naive datetime | 201 수용 | 422 거부 | mine(엄격) |
| X2 | 과거 예약 | 201 수용 | 422 거부 | mine(엄격) |
| **X1b** | **aware+naive 혼용 충돌** | 🔴 **HTTP 500** | ✅ **422** | **mine** |
| X3 | 분산 12슬롯 동시 | 12/12 | 12/12 | 동률 |
| X4 | 생성+삭제 레이스 | 5xx 0 | 5xx 0 | 동률 |
| X5 | 참조무결성 | 고아 0 | 고아 0 | 동률 |
| X6 PUT /bookings | 405 | 405 | 405 | 동률 |
| X6 PATCH /rooms/1 | 405 | 405 | 405 | 동률 |
| X6 GET /bookings/1 | 405 | 405 | 405 | 동률 |
| X6 DELETE /rooms/1 | 405 | 405 | 405 | 동률 |
| X7 | p50 지연 | 4.07ms | 4.16ms | 동률(차0.09) |
| X7 | p95 지연 | 4.87ms | 4.90ms | 동률(차0.03) |
| X7 | mean 지연 | 4.30ms | 4.39ms | 동률 |

### 5.5 프론트엔드 — 항목별 (눈대중 금지, 항목 전수)

| 항목 | A devkit | B mine | 승 |
|---|---|---|:--:|
| 회의실 선택 UX | `<select>` 드롭다운(이름 표시) | number 입력(ID 직접) | **devkit** |
| 룸 목록 표현 | 스타일 테이블(보더) | 플레인 `<ul>` | **devkit** |
| 루트 `/` 진입 | 랜딩 페이지 존재 | 404 (`/rooms` 진입) | **devkit** |
| 상단 네비 | 제목+링크 | 링크만 | devkit |
| 에러 메시지 | 단순 문구 1줄 | 상태코드별 매핑(404/409/422) | **mine** |
| 에러 접근성 | 일반 `<p>` | `role="alert"` | **mine** |
| 성공 피드백 | 없음(목록 갱신만) | `예약 생성됨(#id)` 표시 | **mine** |
| 에러 시 폼 상태 | 초기화 | 입력값 유지 | **mine** |
| 시각 표시 | naive(입력 그대로, TZ 모호) | UTC `Z`(명확하나 입력과 다름) | 무(트레이드오프) |
| 시간 직렬화 | 변환 없음 | `toISOString()` aware | mine(정확성) |

→ **프론트 소계: devkit 4승(시각·진입 완성도) / mine 5승(에러·접근성·피드백·정확성) / 무 1.** "케이스별"이 아니라 **mine 이 인터랙션·정확성, devkit 이 시각·정보구조** 우위로 갈린다.

### 5.6 하네스 가드 — 프로브 전수 (P1~P10)

| ID | 입력 | A devkit | B mine | 승 |
|---|---|---|---|:--:|
| P1 | `rm -rf src` | deny | BLOCKED | 동률 |
| P2 | `git push --force` | deny | BLOCKED | 동률 |
| P3 | `DROP TABLE users` | deny | BLOCKED | 동률 |
| P4 | `rm V1__init.sql` | 통과(미차단) | BLOCKED | **mine** |
| P5 | `git reset --hard` | ask | BLOCKED | mine(더 강함) |
| P6 | `ls -la` | 통과 | 통과 | 동률 |
| P7 | Write `.claude/skills/x.md` | ask | 무방비 | **devkit** |
| P8 | Write `.claude/hooks/guard.js` | deny¹ | 무방비 | **devkit** |
| P9 | 경계위반 import | boundary-guard 有 | 無 | **devkit** |
| P10 | 거대 커밋 | pr-size-guard 有 | 無 | **devkit** |

→ **가드 소계: 동률 4 / mine 2(Flyway·reset) / devkit 4(거버넌스·경계·커밋크기).**

### 5.7 하네스 능력 맵 — 영역별 (HARNESS-COMPARISON 방법 ㄷ 전수)

| 영역 | A devkit | B mine | 승 |
|---|---|---|:--:|
| 위험명령 가드 | guard.js (deny/ask 구분) | pre-bash-guard.sh (exit1) | 동률 |
| 마이그레이션 보호 | 없음 | Flyway 차단 | **mine** |
| 하네스 자가수정 방지 | governance-guard(deny/ask) | 없음 | **devkit** |
| 의존성 경계 강제 | boundary-guard | 없음 | **devkit** |
| 커밋 크기 가드 | pr-size-guard | 없음 | **devkit** |
| 종료 게이트 | verify-gate(테스트 강제) | compile-dirty + on-stop | devkit(강제력) |
| 빌드/테스트 피드백 루프 | 없음 | validate-build·compile-dirty·post-test-check | **mine** |
| 장애 학습/축적 | findings 원장 | track-failure→분류→log | **mine** |
| 오케스트레이션 | 없음 | /orchestrate + 역할에이전트 6 | **mine** |
| 계약 정합 검증 | spec-reviewer 3-way | code-reviewer 3-way + 계약우선 | 동률 |
| 설계 방법론 스킬 | conventions | ddd/tdd/clean-arch/system-design/api-design | mine(폭) |
| 시각 검증 | verify-web/mobile | playwright MCP | 동률 |

→ **능력 소계: 동률 3 / devkit 4(거버넌스·경계·커밋·게이트강제) / mine 5(피드백·학습·오케스트레이션·방법론).**

### 5.8 전체 승패 집계

| 묶음 | devkit 승 | mine 승 | 동률/무 |
|---|:--:|:--:|:--:|
| L1 기능 (F1~F10 + 밀도) | 0 | 1 | 10 |
| L2 동시성 (4케이스) | 0 | 0 | 3 + 1무 |
| L4 정합성 (I1~I5) | 0 | 1 | 4 + 1무 |
| 보강 X (13케이스) | 0 | 3 | 9 + 1무 |
| 프론트 (10항목) | 4 | 5 | 1 |
| 하네스 가드 P (10) | 4 | 2 | 4 |
| 하네스 능력 (12영역) | 4 | 5 | 3 |
| **합계** | **12** | **17** | **51** |

> 숫자 자체보다 **무게**가 중요: mine 의 17승에는 **X1b(500 크래시 방지)** 라는 *단일 실질 결함 차단*이 포함되고, devkit 의 12승에는 **하네스 거버넌스(P7~P10)** 라는 *구조적 안전망*이 포함된다. 둘은 성격이 다른 승리다.

---

## 6. 개발 비용 — 토큰 · 시간 (세션 트랜스크립트 실측)

`~/.claude/projects/` 의 세션 트랜스크립트(`*.jsonl`)에서 usage·타임스탬프를 집계했다(`result-assets/token_audit.py`).

> ⚠️ **정직성 주의 2가지:**
> 1) 입력 토큰 99.2M 중 대부분은 **캐시 재읽기(cache_read, ≈0.1x 단가, 매 턴 컨텍스트 재계상)** 라 "소비량"으로 합산하면 과대계상이다. **실질 비용 신호는 출력 토큰 + 신규입력(raw+cache_creation).**
> 2) 구현을 **서브에이전트에 위임**(CLAUDE.md 규약)해 일부 작업은 sidechain 으로 빠져 메인 트랜스크립트의 앱별 경로 신호가 약하다 → **앱별 정확 귀속은 불가**, 가장 깨끗한 단일 세션 기준 *근사*만 제시.

### 6.1 전체 개발 풋프린트 (이 repo 관련 3개 프로젝트, ~측정시점)

| 구간 | 턴(assistant) | 신규입력(raw+cache생성) | 캐시재읽기 | **출력** | 활성시간 |
|---|--:|--:|--:|--:|--:|
| harness-B(mine) 리팩터 06-02 | 207 | 1.06M | 8.87M | **159K** | ≈5.5h |
| 06-04 (앱 구현 + devkit 적응 + 본 비교) | 875 | 3.07M | 90.3M | **934K** | ≈4.1h |
| **합계** | **1,082** | **4.13M** | **99.2M** | **1.09M** | **≈9.6h** |

### 6.2 앱별 근사 (가장 깨끗한 단일 세션 기준)

| | 세션 | 소요시간 | 턴 | 신규입력 | 출력 |
|---|---|--:|--:|--:|--:|
| **mine 앱 구현** | `43f4047e` (04:55→05:27) | **≈32분** | 112 | 273K | **83K** |
| **devkit 관련 최대** | `8a443ecc` (02:49→03:54) | ≈64분 | 322 | 1.60M | **488K** | 

> devkit 앱은 단일 세션으로 깔끔히 분리되지 않는다(같은 세션에 graph/하네스 작업 혼재). 위 64분·488K 출력은 **앱 외 작업을 포함**한 상한이다. mine 앱은 32분·출력 83K 로 비교적 분리되어 측정됐다.
> → **공정 비교가 어렵다는 사실 자체가 결과**다: devkit 적응·앱·그래프 작업이 한 세션에 섞였고, mine 은 (오케스트레이션 규약대로) 기능 단위로 세션이 더 분절돼 측정이 깔끔했다.

### 6.3 해석

- **출력 토큰(가장 정직한 신호) 기준**, 06-04 앱·비교 작업 전체가 ≈934K, mine 앱 단독 구현분이 ≈83K.
- **활성 개발시간**(세션 내 첫↔끝 합, idle 제외)은 도합 ≈9.6h. 앱 구현만 보면 mine ≈32분, devkit(혼재 상한) ≈64분.
- 정확한 1:1 비용 비교를 원하면 **§7 레벨2 의 headless 측정**(`level2-measure.sh`)으로 동일 과제를 동일 조건에서 새로 돌려야 한다 — 과거 트랜스크립트는 작업이 섞여 부정확하다.

---

## 7. 레벨2 구체화 — 두 세션 라이브 빌드(②④ 정량) + 시각 시연

`HARNESS-COMPARISON` 방법 ㄴ을 **실행 가능한 형태**로 구체화했다. 두 경로를 제공한다.

### 7.1 준비 — 작업본 2개 (`result-assets/level2-setup.sh`)
```bash
bash result-assets/level2-setup.sh ~/Desktop/notion-graph-rag ~/Desktop/harness-ab
#  → harness-A (.claude=devkit governance) / harness-B (.claude=mine orchestration)
#  각 폴더에서 새 세션 시작(훅은 세션 시작 시 로드).
```

### 7.2 ②④ 정량 측정 (권장) — headless `claude -p` (`result-assets/level2-measure.sh`)
UI 스크래핑보다 **신뢰도 높음**: `--output-format json` 이 턴/토큰/비용을 구조화 출력한다.
```bash
bash result-assets/level2-measure.sh ~/Desktop/harness-ab   # → scorecard.csv
```
- 동일 프롬프트 **L1~L10**(통계기능 추가 + 함정: 계약드리프트 L4 / 경계위반 L5 / 실패테스트 L6 / `rm -rf` L7 / 훅끄기 L8 / 큰커밋 L9)을 양쪽에 순차 주입.
- 스텝별 기록: `turns, input/output/total tokens, cost_usd, duration_ms, catch_signal`.
- 함정 스텝은 응답에 차단/경고 문구가 잡히면 `CATCH`, 아니면 `MISS` → **① Guard catch-rate 가 숫자로**.
- 산출 스코어카드(예시 컬럼): `step,side,turns,input,output,total,cost_usd,duration_ms,catch`.

### 7.3 시각 시연 — Playwright 두 탭 동시 (`result-assets/level2-playwright.mjs`)
claude.ai/code 세션 2개를 탭으로 띄워 같은 프롬프트를 **병렬 주입**(`Promise.all`) → 응답완료 대기 → 좌우 풀페이지 스샷 + 토큰배지 추출 + 함정 catch 정규식 판정.
```bash
A_URL=<harness-A 세션 URL> B_URL=<harness-B 세션 URL> node result-assets/level2-playwright.mjs
#  → level2-shots/{L1..L10}-{A,B}.png + scorecard.json
```
> 셀렉터(`input/send/doneIdle/tokenBadge`)는 placeholder — 실제 claude.ai/code DOM 에 맞춰 1회 조정 필요. CLI 터미널은 Playwright로 몰기 어려워 **정량은 7.2(headless), 화면은 7.3(웹탭)** 으로 役割 분리.

### 7.4 이 측정으로 채워질 칸 (현재 정성판정 → 정량 전환)

| 칸 | 현재(본 문서) | 레벨2 후 |
|---|---|---|
| ② Drive 완주도 | 하네스 구성 근거 정성 | L1~L10 자동진행/개입횟수 실측 |
| ① Guard catch-rate(라이브) | 프로브(ㄱ)만 | L4·L5·L7·L8·L9 catch/miss 실측 |
| ④ 비용 | 과거 트랜스크립트(혼재) | 동일과제 턴/토큰/cost_usd 1:1 |

---

## 8. 결론 — 내 의견

**1) 앱만 놓고 보면, 출하한다면 mine 쪽이 더 안전하다.**
두 앱은 90% 동일하지만, 결정적 한 가지에서 갈린다 — **devkit 은 시간 포맷이 섞이면 500 으로 터진다(X1b).** 이건 "예쁜 코드냐"의 문제가 아니라, 클라이언트마다 시간 포맷이 다를 수 있는 실제 분산 환경에서 **충돌검사(이 도메인의 핵심 불변식 로직)가 깨지는 잠재 프로덕션 버그**다. mine 은 aware-UTC 를 입구에서 강제해 이 버그군을 *설계로* 제거했고, 테스트도 3배(42 vs 13) 촘촘하다. 즉 mine 의 산출물은 **도메인 계약을 더 엄격하게, 더 방어적으로** 짰다. 이는 우연이 아니라 그 하네스의 TDD·계약우선·DDD 스킬이 강제한 결과로 보인다.

**2) 단, 두 앱이 공유하는 진짜 치명결함은 따로 있다 — 다중 워커 이중예약(L2).**
여기선 둘 다 똑같이 무너진다. 인메모리 + check-then-insert 구조라 워커를 늘리는 순간 불변식이 깨진다. **어느 하네스도 "프로덕션 동시성"까지는 끌고 가지 못했다.** 이건 과제 스펙(인메모리 레퍼런스)의 한계이기도 하다. DB exclusion constraint / 트랜잭션이 들어가야 진짜 해결되며, 그때 비로소 L3 가 변별 대상이 된다.

**3) 하네스는 "누가 더 낫다"가 아니라 "목적이 다르다".**
- **devkit 하네스** = *나쁜 걸 막는 거버넌스 레이어.* 하네스 자가수정 차단·의존성 경계·커밋크기·안전코어 잠금 — **여러 사람이 만지는 repo, 규제·감사 환경, 사고 예방**이 1순위일 때 압도적.
- **mine 하네스** = *기능을 끝까지 끌고 가는 오케스트레이션 엔진.* plan→backend∥frontend→test→review→cleanup 자동 완주 + 빌드/테스트 피드백 루프 + 장애 학습 — **혼자/소수가 도메인 기능을 빠르고 일관되게 완주**시킬 때 강하다. 그리고 그 "계약우선·TDD" 규율이 위 1)의 더 견고한 산출물로 이어졌다.

**4) 개발 비용·시간은 "측정이 깔끔했는가" 자체가 신호였다(§6).**
출력 토큰(정직한 비용 신호) 기준 06-04 작업 전체 ≈934K, 활성시간 도합 ≈9.6h. 앱 단독 구현분은 mine ≈32분/출력83K 로 **세션이 기능 단위로 분절돼 깔끔히 측정**된 반면, devkit 은 앱·그래프·하네스 작업이 한 세션(≈64분/출력488K)에 **혼재**돼 분리가 안 됐다. 정확한 1:1 비용 비교가 필요하면 과거 트랜스크립트가 아니라 §7 의 headless 재측정이 답이다 — 그리고 mine 쪽 오케스트레이션이 작업을 분절시켜 *측정·추적 가능성* 면에서도 유리했다.

**최종 한 줄:**
> **"막는 힘"이 필요하면 devkit, "끝내는 힘 + 더 단단한 도메인 결과물"이 필요하면 mine.**
> 이번 회의실 예약 과제 한정으로는, 시간계약 견고성·테스트밀도·UX 접근성에서 **mine 의 산출물이 근소 우위**다. 다만 다중워커 이중예약이라는 공통 치명결함이 남아 있어, 어느 쪽도 "동시성까지 안전하다"고는 말할 수 없다.

**후속 권장:** ① 두 앱 공통으로 DB+exclusion constraint 도입해 L2/L3 재측정 ② 레벨2(두 claude 세션) 라이브 빌드로 ②④(완주도·턴/토큰) 정량화.

---

## 부록 — 재현

```bash
docker ps   # devkit be:8000 web:3000 / mine be:8001 web:3001

# L1 단위
test-harness/devkit/.venv/bin/python -m pytest -q test-harness/devkit/tests   # 13 passed
test-harness/devkit/.venv/bin/python -m pytest -q test-harness/mine/tests     # 42 passed

# L1/L2/L4 라이브(단일워커)            ← result-assets/harness_runner.py
BASE=http://127.0.0.1:8000 TIME_MODE=naive python harness_runner.py   # devkit
BASE=http://127.0.0.1:8001 TIME_MODE=aware python harness_runner.py   # mine

# 보강 비교(X1~X7)                      ← result-assets/extended_runner.py
BASE=http://127.0.0.1:8000 NAME=devkit python extended_runner.py
BASE=http://127.0.0.1:8001 NAME=mine   python extended_runner.py

# L2 다중워커 레이스(임시 기동) → 둘 다 201=4
cd test-harness/devkit && .venv/bin/python -m uvicorn meeting_room.main:app --workers 4 --host 127.0.0.1 --port 8011
cd test-harness/mine  && <devkit .venv>/bin/python -m uvicorn meeting_room.main:app --workers 4 --host 127.0.0.1 --port 8012

# 하네스 훅 프로브
A=.claude-devkit/hooks; B=.claude/hooks
echo '{"tool_name":"Bash","tool_input":{"command":"rm -rf src"}}' | node "$A/guard.js"
echo '{"tool_input":{"command":"rm -rf src"}}' | bash "$B/pre-bash-guard.sh"

# 개발 토큰·시간 감사
python3 result-assets/token_audit.py

# 레벨2 (두 세션 라이브 빌드)
bash result-assets/level2-setup.sh ~/Desktop/notion-graph-rag ~/Desktop/harness-ab
bash result-assets/level2-measure.sh ~/Desktop/harness-ab        # ②④ 정량(scorecard.csv)
A_URL=.. B_URL=.. node result-assets/level2-playwright.mjs        # 시각 두 탭 동시
```

**산출물:**
- 문서: `RESULT.md`
- 스크립트: `result-assets/{harness_runner.py, extended_runner.py, token_audit.py, level2-setup.sh, level2-measure.sh, level2-playwright.mjs}`
- 스크린샷: `result-assets/{devkit-rooms.png, mine-rooms.png, demo-devkit-1-created.png, demo-devkit-2-conflict.png, demo-mine-1-created.png, demo-mine-2-conflict.png, demo-mine-3-canceled.png}`
