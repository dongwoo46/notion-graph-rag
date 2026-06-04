"use server";

// 서버 액션: server-only typed client(create/cancel)로 단순 위임 + 목록 revalidate.
// ⚠️ 비즈니스 로직(검증·충돌 판정) 없음 — 전부 FastAPI 책임. 여기서는 호출/캐시 무효화만.

import { revalidatePath } from "next/cache";

import {
  cancelBooking,
  createBooking,
  type CreateBookingResult,
} from "../../lib/api";
import type { BookingCreate } from "../../lib/types";

/** 폼 제출 → POST /bookings 위임. 성공 시 /bookings 재검증. 결과 객체를 그대로 폼에 반환. */
export async function createBookingAction(
  input: BookingCreate,
): Promise<CreateBookingResult> {
  const result = await createBooking(input);
  if (result.ok) {
    revalidatePath("/bookings");
  }
  return result;
}

/** 취소 트리거 → DELETE /bookings/{id} 위임. 204/404 모두 무해 — 목록만 갱신. */
export async function cancelBookingAction(bookingId: number): Promise<void> {
  await cancelBooking(bookingId);
  revalidatePath("/bookings");
}
