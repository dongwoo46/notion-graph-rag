"use client";

import { useActionState } from "react";
import type { Room } from "@/lib/types";
import { createBookingAction, type FormState } from "./actions";

const initial: FormState = { ok: true };

// 상호작용이 필요한 leaf 컴포넌트만 클라이언트로. server action 을 직접 form action 으로 사용.
export function BookingForm({ rooms }: { rooms: Room[] }) {
  const [state, formAction, pending] = useActionState(createBookingAction, initial);

  return (
    <form action={formAction} style={{ display: "grid", gap: 8, maxWidth: 360 }}>
      <label>
        회의실
        <select name="room_id" required style={{ width: "100%" }}>
          {rooms.map((room) => (
            <option key={room.id} value={room.id}>
              {room.name} ({room.capacity}명)
            </option>
          ))}
        </select>
      </label>
      <label>
        제목
        <input name="title" required style={{ width: "100%" }} />
      </label>
      <label>
        시작
        <input type="datetime-local" name="start_time" required style={{ width: "100%" }} />
      </label>
      <label>
        종료
        <input type="datetime-local" name="end_time" required style={{ width: "100%" }} />
      </label>
      <label>
        예약자
        <input name="organizer" required style={{ width: "100%" }} />
      </label>
      <button type="submit" disabled={pending}>
        {pending ? "예약 중…" : "예약하기"}
      </button>
      {state.ok === false && state.error ? (
        <p style={{ color: "#dc2626", margin: 0 }}>{state.error}</p>
      ) : null}
    </form>
  );
}
