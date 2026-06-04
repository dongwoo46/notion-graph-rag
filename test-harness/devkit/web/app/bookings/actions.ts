"use server";

import { revalidatePath } from "next/cache";
import { createBooking, deleteBooking } from "@/lib/api";

export type FormState = { ok: boolean; error?: string };

// 예약 생성 server action — 경계에서 검증, 계약 에러(404/409/422)를 폼 상태로 환원.
export async function createBookingAction(
  _prev: FormState,
  formData: FormData,
): Promise<FormState> {
  const payload = {
    room_id: Number(formData.get("room_id")),
    title: String(formData.get("title") ?? ""),
    start_time: String(formData.get("start_time") ?? ""),
    end_time: String(formData.get("end_time") ?? ""),
    organizer: String(formData.get("organizer") ?? ""),
  };

  const result = await createBooking(payload);
  if (!result.ok) return { ok: false, error: result.error };

  revalidatePath("/bookings");
  return { ok: true };
}

// 예약 취소 server action.
export async function deleteBookingAction(formData: FormData): Promise<void> {
  await deleteBooking(Number(formData.get("booking_id")));
  revalidatePath("/bookings");
}
