// SERVER-SIDE ONLY typed fetch client.
// 절대 client 컴포넌트("use client")에서 import 하지 말 것 — API base는 서버 환경변수에서만 읽으며
// 클라이언트 번들에 노출되면 안 된다. SSR fetch만 사용하므로 CORS 불필요.
//
// 3-way 정합(spec ↔ FastAPI 라우터 ↔ 이 client):
//   GET    /rooms             -> Room[]            (200)
//   GET    /rooms/{id}        -> Room | null       (200 / 404→null)
//   GET    /bookings?room_id= -> Booking[]         (200, room 미존재여도 빈 배열)
//   POST   /bookings          -> Booking           (201 / 422 / 404 / 409)
//   DELETE /bookings/{id}     -> 204(true) / 404(false)
// trailing slash 없음. URL/메서드/상태코드는 routers/{rooms,bookings}.py 와 정확히 일치.
//
// 주의: 이 모듈은 "use client" 컴포넌트에서 import 금지(서버 전용 규약).
// 의존성 최소화를 위해 'server-only' 패키지는 도입하지 않고 규약으로 보장한다.

import type { Booking, BookingCreate, Room } from "./types";

/**
 * API base URL. 서버사이드에서만 읽는다(process.env.API_BASE_URL).
 * 미설정 시 로컬 개발 기본값(http://localhost:8000)으로 fallback.
 * 끝의 trailing slash는 제거해 경로 결합 시 이중 슬래시를 방지한다.
 */
export function apiBase(): string {
  const base = process.env.API_BASE_URL ?? "http://localhost:8000";
  return base.replace(/\/+$/, "");
}

/**
 * GET /rooms — 회의실 목록(backend가 id asc 보장).
 * 캐싱 의도: rooms는 자주 바뀌지 않으므로 주기적 재검증(revalidate 30s).
 * 비정상 응답(2xx 아님)이면 throw — 호출 측(서버 컴포넌트)이 에러 경계로 처리.
 */
export async function getRooms(): Promise<Room[]> {
  const res = await fetch(`${apiBase()}/rooms`, {
    next: { revalidate: 30 },
  });
  if (!res.ok) {
    throw new Error(`GET /rooms failed: ${res.status} ${res.statusText}`);
  }
  return (await res.json()) as Room[];
}

/**
 * GET /rooms/{id} — 회의실 단건. 404 → null(없음). 그 외 비정상 → throw.
 */
export async function getRoom(roomId: number): Promise<Room | null> {
  const res = await fetch(`${apiBase()}/rooms/${roomId}`, {
    next: { revalidate: 30 },
  });
  if (res.status === 404) {
    return null;
  }
  if (!res.ok) {
    throw new Error(`GET /rooms/${roomId} failed: ${res.status} ${res.statusText}`);
  }
  return (await res.json()) as Room;
}

/** createBooking 결과: 201 성공 또는 예상된 HTTP 에러(422/404/409)를 객체로 분기. */
export type CreateBookingResult =
  | { ok: true; booking: Booking }
  | { ok: false; status: number; message: string };

/**
 * GET /bookings — 예약 목록(backend가 id asc 보장). roomId 지정 시 ?room_id= 필터.
 * 캐싱 의도: bookings는 항상 최신이 필요하므로 no-store.
 * 방 미존재여도 backend는 200 빈 배열을 돌려주므로 그대로 수용.
 */
export async function getBookings(roomId?: number): Promise<Booking[]> {
  const url =
    roomId === undefined
      ? `${apiBase()}/bookings`
      : `${apiBase()}/bookings?room_id=${roomId}`;
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`GET /bookings failed: ${res.status} ${res.statusText}`);
  }
  return (await res.json()) as Booking[];
}

/**
 * POST /bookings — 예약 생성. 201 → ok. 422/404/409 → 결과 객체로 분기(throw 안 함).
 * 도메인 판정(검증·충돌)은 FastAPI 책임 — 여기서는 상태코드/메시지만 추출해 UI에 위임.
 */
export async function createBooking(
  input: BookingCreate,
): Promise<CreateBookingResult> {
  const res = await fetch(`${apiBase()}/bookings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
    cache: "no-store",
  });

  if (res.status === 201) {
    return { ok: true, booking: (await res.json()) as Booking };
  }

  // 예상된 에러(422/404/409)는 throw 대신 결과로 분기. 그 외 예기치 못한 상태도 동일 처리.
  let message = `${res.status} ${res.statusText}`;
  try {
    const body = (await res.json()) as { detail?: unknown };
    if (typeof body.detail === "string") {
      message = body.detail;
    }
  } catch {
    // 본문 파싱 실패(빈 바디 등)는 무시하고 상태 텍스트를 메시지로 사용.
  }
  return { ok: false, status: res.status, message };
}

/**
 * DELETE /bookings/{id} — 예약 취소(hard delete). 204 → true, 404(이미 없음) → false.
 */
export async function cancelBooking(bookingId: number): Promise<boolean> {
  const res = await fetch(`${apiBase()}/bookings/${bookingId}`, {
    method: "DELETE",
    cache: "no-store",
  });
  if (res.status === 204) {
    return true;
  }
  if (res.status === 404) {
    return false;
  }
  throw new Error(
    `DELETE /bookings/${bookingId} failed: ${res.status} ${res.statusText}`,
  );
}
