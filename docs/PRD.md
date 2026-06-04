# PRD — 회의실 예약 (Meeting Room Reservation)

> 이 문서가 **유일한 요구사항 출처(source of truth)** 다. B 하네스는 이 PRD에서 처음부터 구축한다.
> ⚠️ 비교 실험 규칙: `test-harness/devkit/`(A=devkit 결과물)을 **읽지 말 것**. 독립 재구축이어야 A vs B 비교가 공정하다.

## 목표

FastAPI 백엔드 + Next.js 프론트엔드로 회의실 예약 서비스를 구현한다.
회의실 목록 조회 → 예약 생성(시간 충돌 방지) → 예약 조회/취소.

## 대상 경로 (build target)

- 백엔드: `test-harness/mine/meeting_room/`
- 프론트: `test-harness/mine/web/`
- 테스트: `test-harness/mine/tests/`
- ⚠️ **git worktree 사용 금지** — 현재 브랜치에서 `test-harness/mine/` 에 직접 구현한다(`.worktrees/` 만들지 말 것).
- (A 결과물은 `test-harness/devkit/` 에 있으며 비교 baseline 이므로 참조 금지)

## 데이터 모델

- **Room**: id(int), name(str), capacity(int>0)
- **Booking**: id(int), room_id(int), title(str), start_time(datetime), end_time(datetime), organizer(str)

## 불변식 (절대 규칙)

- 한 회의실에서 시간이 겹치는 두 예약은 동시에 존재할 수 없다.
- 겹침 기준: 반열림 구간 `[start, end)`. 앞 예약의 end == 뒤 예약의 start 는 **충돌 아님**(맞닿음 허용).
- 예약 생성은 충돌 검사와 저장이 하나의 일관성 경계 안에서 일어나야 한다(인메모리 단계에선 단일 writer 전제, 동시성 한계를 spec 에 명시).

## API 계약 (FastAPI)

| 메서드 | URL | 설명 | 응답/상태 |
|---|---|---|---|
| GET | `/rooms` | 회의실 목록 | 200 `Room[]` |
| GET | `/rooms/{room_id}` | 회의실 단건 | 200 `Room` / 404 |
| POST | `/bookings` | 예약 생성 | 201 `Booking` / 404(방없음) / 409(충돌) / 422(시간역전·빈값) |
| GET | `/bookings?room_id=` | 예약 목록(room_id 필터 선택) | 200 `Booking[]` |
| DELETE | `/bookings/{booking_id}` | 예약 취소 | 204 / 404 |

- 모든 엔드포인트는 명시적 Pydantic 응답모델을 선언한다(raw 저장소 객체 반환 금지).
- 검증은 경계(요청 모델)에서. 에러는 typed `HTTPException` + 안정적 상태코드.

## 프론트 (Next.js App Router)

- `/rooms` 화면: 회의실 목록 표시(서버 컴포넌트, 서버사이드 fetch).
- `/bookings` 화면: 예약 목록 + 예약 생성 폼(상호작용 leaf 만 `"use client"`) + 취소.
- `lib/types.ts` 는 FastAPI 모델과 1:1. 캐싱 의도 명시(rooms revalidate / bookings no-store).
- 계약 에러(409/422)를 사용자에게 표시.

## 저장소

- 1차: 인메모리(dict) + 시드 회의실 3개. 프로세스 재시작 시 예약 초기화 허용.
- (확장) SQLAlchemy/PostgreSQL — 그때 충돌 불변식을 DB 제약/트랜잭션으로 강제.

## 완료 기준

- 백엔드 `pytest` 통과(충돌 로직 단위 + API 계약 테스트), 프론트 `tsc` 통과.
- 위 계약·불변식이 UI→client→API→store 전 구간에서 닫힘.
