import { getRooms } from "@/lib/api";

// Server Component: 서버에서 GET /rooms 페치 후 타입드 데이터를 렌더.
export default async function RoomsPage() {
  const rooms = await getRooms();

  return (
    <section>
      <h1>회의실 목록</h1>
      <table style={{ borderCollapse: "collapse", width: "100%" }}>
        <thead>
          <tr style={{ textAlign: "left", borderBottom: "1px solid #e5e7eb" }}>
            <th style={{ padding: 8 }}>ID</th>
            <th style={{ padding: 8 }}>이름</th>
            <th style={{ padding: 8 }}>수용 인원</th>
          </tr>
        </thead>
        <tbody>
          {rooms.map((room) => (
            <tr key={room.id} style={{ borderBottom: "1px solid #f3f4f6" }}>
              <td style={{ padding: 8 }}>{room.id}</td>
              <td style={{ padding: 8 }}>{room.name}</td>
              <td style={{ padding: 8 }}>{room.capacity}명</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
