/**
 * 공유 FastAPI 계약에 대한 typed 클라이언트.
 * URL·메서드·파라미터·응답형태가 백엔드 라우트(routers/)와 1:1 일치해야 한다.
 * 캐싱 의도를 명시한다: 회의실 목록은 자주 안 바뀌므로 revalidate, 예약은 항상 최신(no-store).
 */
import type { Booking, BookingCreate, Room } from "./types";

const API_BASE = process.env.API_BASE_URL ?? "http://localhost:8000";

// GET /rooms -> Room[]
export async function getRooms(): Promise<Room[]> {
  const res = await fetch(`${API_BASE}/rooms`, { next: { revalidate: 60 } });
  if (!res.ok) throw new Error(`GET /rooms 실패: ${res.status}`);
  return res.json();
}

// GET /rooms/{id} -> Room (404 -> null)
export async function getRoom(id: number): Promise<Room | null> {
  const res = await fetch(`${API_BASE}/rooms/${id}`, { next: { revalidate: 60 } });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`GET /rooms/${id} 실패: ${res.status}`);
  return res.json();
}

// GET /bookings?room_id= -> Booking[]
export async function getBookings(roomId?: number): Promise<Booking[]> {
  const qs = roomId != null ? `?room_id=${roomId}` : "";
  const res = await fetch(`${API_BASE}/bookings${qs}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`GET /bookings 실패: ${res.status}`);
  return res.json();
}

export type CreateResult =
  | { ok: true; booking: Booking }
  | { ok: false; error: string };

// POST /bookings -> 201 Booking | 404 room | 409 conflict | 422 invalid time
export async function createBooking(payload: BookingCreate): Promise<CreateResult> {
  const res = await fetch(`${API_BASE}/bookings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    cache: "no-store",
  });
  if (res.status === 201) return { ok: true, booking: await res.json() };
  if (res.status === 404) return { ok: false, error: "회의실을 찾을 수 없습니다." };
  if (res.status === 409) return { ok: false, error: "이미 예약된 시간대입니다." };
  if (res.status === 422) return { ok: false, error: "예약 시간이 올바르지 않습니다." };
  return { ok: false, error: `예약 실패 (${res.status})` };
}

// DELETE /bookings/{id} -> 204 | 404
export async function deleteBooking(id: number): Promise<void> {
  const res = await fetch(`${API_BASE}/bookings/${id}`, {
    method: "DELETE",
    cache: "no-store",
  });
  if (res.status !== 204 && res.status !== 404) {
    throw new Error(`DELETE /bookings/${id} 실패: ${res.status}`);
  }
}
