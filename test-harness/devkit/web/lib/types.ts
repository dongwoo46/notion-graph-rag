/**
 * FastAPI 응답모델과 1:1 매칭되는 계약 타입.
 * 출처: test-harness/devkit/meeting_room/models.py (Room / Booking / BookingCreate).
 * 백엔드 계약이 진실이며 여기서 reshape 하지 않는다(3-way 대조의 한 축).
 */
export interface Room {
  id: number;
  name: string;
  capacity: number;
}

export interface Booking {
  id: number;
  room_id: number;
  title: string;
  start_time: string; // ISO 8601 (datetime)
  end_time: string; // ISO 8601 (datetime)
  organizer: string;
}

export interface BookingCreate {
  room_id: number;
  title: string;
  start_time: string;
  end_time: string;
  organizer: string;
}
