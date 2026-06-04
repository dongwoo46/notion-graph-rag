"use client";

// 생성 폼 leaf — 입력 상태/제출/에러 표시만 담당하는 상호작용 컴포넌트.
// submit 시 server action(createBookingAction)에 위임한다.
// ⚠️ 검증/충돌 판정 같은 도메인 로직은 여기 없음 — 전부 FastAPI. 에러는 상태코드로 매핑만.

import { useState, useTransition } from "react";

import { createBookingAction } from "./actions";

// datetime-local 입력값("YYYY-MM-DDTHH:mm")을 ISO-8601(UTC offset 포함, aware)로 직렬화.
// new Date()는 입력을 로컬 시각으로 해석하고 toISOString()이 UTC 'Z' offset을 부여한다.
function toIso(localValue: string): string {
  return new Date(localValue).toISOString();
}

// 예상된 HTTP 에러(422/404/409)를 사용자 메시지로 매핑.
function messageForStatus(status: number, detail: string): string {
  switch (status) {
    case 422:
      return "입력값을 확인하세요(빈값/시간 역전/과거 시간).";
    case 409:
      return "해당 시간대에 이미 예약이 있습니다.";
    case 404:
      return "회의실을 찾을 수 없습니다.";
    default:
      return `예약에 실패했습니다(${status}: ${detail}).`;
  }
}

export function BookingForm() {
  const [roomId, setRoomId] = useState("");
  const [title, setTitle] = useState("");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [organizer, setOrganizer] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  function reset() {
    setRoomId("");
    setTitle("");
    setStartTime("");
    setEndTime("");
    setOrganizer("");
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSuccess(null);

    startTransition(async () => {
      const result = await createBookingAction({
        room_id: Number(roomId),
        title,
        start_time: toIso(startTime),
        end_time: toIso(endTime),
        organizer,
      });

      if (result.ok) {
        setSuccess(`예약이 생성되었습니다 (#${result.booking.id}).`);
        reset();
      } else {
        setError(messageForStatus(result.status, result.message));
      }
    });
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2>예약 생성</h2>
      <p>
        <label>
          회의실 ID{" "}
          <input
            type="number"
            value={roomId}
            onChange={(e) => setRoomId(e.target.value)}
            required
          />
        </label>
      </p>
      <p>
        <label>
          제목{" "}
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            required
          />
        </label>
      </p>
      <p>
        <label>
          시작{" "}
          <input
            type="datetime-local"
            value={startTime}
            onChange={(e) => setStartTime(e.target.value)}
            required
          />
        </label>
      </p>
      <p>
        <label>
          종료{" "}
          <input
            type="datetime-local"
            value={endTime}
            onChange={(e) => setEndTime(e.target.value)}
            required
          />
        </label>
      </p>
      <p>
        <label>
          주최자{" "}
          <input
            type="text"
            value={organizer}
            onChange={(e) => setOrganizer(e.target.value)}
            required
          />
        </label>
      </p>
      <button type="submit" disabled={pending}>
        {pending ? "생성 중…" : "예약 생성"}
      </button>
      {error && <p role="alert">{error}</p>}
      {success && <p>{success}</p>}
    </form>
  );
}
