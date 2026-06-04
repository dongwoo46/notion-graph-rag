# 회의실 예약 기능 TODO

## 목표
FastAPI 기반 회의실 예약 API 구현 (devkit 하네스 테스트용)

---

## 구현 목록

### 1. 프로젝트 세팅
- [ ] `requirements.txt` 작성 (fastapi, uvicorn, pydantic)
- [ ] 디렉터리 구조 잡기

### 2. 데이터 모델
- [ ] `Room` 모델 (id, name, capacity)
- [ ] `Booking` 모델 (id, room_id, title, start_time, end_time, organizer)

### 3. API 엔드포인트
- [ ] `GET /rooms` — 회의실 목록 조회
- [ ] `GET /rooms/{room_id}` — 회의실 단건 조회
- [ ] `POST /bookings` — 예약 생성 (중복 예약 방지)
- [ ] `GET /bookings` — 예약 목록 조회 (room_id 필터)
- [ ] `DELETE /bookings/{booking_id}` — 예약 취소

### 4. 테스트
- [ ] 단위 테스트 (예약 충돌 로직)
- [ ] API 테스트
