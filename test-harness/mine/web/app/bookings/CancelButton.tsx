"use client";

// 취소 트리거 leaf — 작은 상호작용만 담당. 서버 액션(cancelBookingAction)에 위임.
// 404(이미 없음)는 서버 액션 쪽에서 무해 처리되므로 별도 분기 불필요.

import { useTransition } from "react";

import { cancelBookingAction } from "./actions";

export function CancelButton({ bookingId }: { bookingId: number }) {
  const [pending, startTransition] = useTransition();

  return (
    <button
      type="button"
      disabled={pending}
      onClick={() => startTransition(() => cancelBookingAction(bookingId))}
    >
      {pending ? "취소 중…" : "취소"}
    </button>
  );
}
