// /rooms — 서버 컴포넌트(기본, "use client" 미사용).
// 서버사이드 fetch(getRooms)로 회의실 목록을 SSR 렌더한다. id asc는 backend가 보장.

import { getRooms } from "../../lib/api";
import type { Room } from "../../lib/types";

export default async function RoomsPage() {
  const rooms: Room[] = await getRooms();

  return (
    <section>
      <h1>회의실 목록</h1>
      {rooms.length === 0 ? (
        <p>등록된 회의실이 없습니다.</p>
      ) : (
        <ul>
          {rooms.map((room) => (
            <li key={room.id}>
              {room.name} (정원 {room.capacity}명)
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
