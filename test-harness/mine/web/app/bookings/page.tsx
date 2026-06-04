// /bookings — 서버 컴포넌트(기본, "use client" 미사용).
// 서버사이드 fetch(getBookings, no-store)로 예약 목록을 SSR 렌더. id asc는 backend 보장.
// 상호작용은 leaf 컴포넌트(BookingForm / CancelButton)에만 위임한다.

import { getBookings } from "../../lib/api";
import type { Booking } from "../../lib/types";
import { BookingForm } from "./BookingForm";
import { CancelButton } from "./CancelButton";

function formatRange(start: string, end: string): string {
  return `${start} ~ ${end}`;
}

export default async function BookingsPage() {
  const bookings: Booking[] = await getBookings();

  return (
    <section>
      <h1>예약 목록</h1>
      {bookings.length === 0 ? (
        <p>등록된 예약이 없습니다.</p>
      ) : (
        <ul>
          {bookings.map((b) => (
            <li key={b.id}>
              <strong>{b.title}</strong> — 회의실 {b.room_id} ·{" "}
              {formatRange(b.start_time, b.end_time)} · {b.organizer}{" "}
              <CancelButton bookingId={b.id} />
            </li>
          ))}
        </ul>
      )}
      <BookingForm />
    </section>
  );
}
