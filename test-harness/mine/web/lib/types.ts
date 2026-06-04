// FastAPI 계약 1:1 미러 (pure types, no logic).
// Source of truth: test-harness/mine/meeting_room/models.py
//   - Room, Booking, BookingCreate (Pydantic v2 응답/요청 모델)
// datetime(start_time/end_time)은 ISO-8601 문자열로 직렬화되어 전달된다.

/** GET /rooms, GET /rooms/{id} 응답. */
export type Room = {
  id: number;
  name: string;
  capacity: number;
};

/** POST /bookings (201), GET /bookings 응답. start_time/end_time은 ISO-8601(UTC). */
export type Booking = {
  id: number;
  room_id: number;
  title: string;
  start_time: string;
  end_time: string;
  organizer: string;
};

/** POST /bookings 요청 본문. id 없음(server가 부여). step5 폼에서 사용. */
export type BookingCreate = {
  room_id: number;
  title: string;
  start_time: string;
  end_time: string;
  organizer: string;
};
