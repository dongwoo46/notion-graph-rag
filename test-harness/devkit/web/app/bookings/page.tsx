import { getBookings, getRooms } from "@/lib/api";
import { deleteBookingAction } from "./actions";
import { BookingForm } from "./booking-form";

// Server Component: 서버에서 예약·회의실을 함께 페치(no-store 로 항상 최신).
export default async function BookingsPage() {
  const [bookings, rooms] = await Promise.all([getBookings(), getRooms()]);
  const roomName = (id: number) => rooms.find((r) => r.id === id)?.name ?? `#${id}`;

  return (
    <section style={{ display: "grid", gap: 24 }}>
      <div>
        <h1>예약하기</h1>
        <BookingForm rooms={rooms} />
      </div>

      <div>
        <h2>예약 목록</h2>
        {bookings.length === 0 ? (
          <p>예약이 없습니다.</p>
        ) : (
          <ul style={{ display: "grid", gap: 8, padding: 0, listStyle: "none" }}>
            {bookings.map((b) => (
              <li
                key={b.id}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  border: "1px solid #e5e7eb",
                  borderRadius: 8,
                  padding: 12,
                }}
              >
                <span>
                  <strong>{b.title}</strong> · {roomName(b.room_id)} · {b.organizer}
                  <br />
                  <small>
                    {b.start_time} → {b.end_time}
                  </small>
                </span>
                <form action={deleteBookingAction}>
                  <input type="hidden" name="booking_id" value={b.id} />
                  <button type="submit">취소</button>
                </form>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
