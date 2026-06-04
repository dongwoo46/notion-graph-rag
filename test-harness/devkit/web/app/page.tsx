import Link from "next/link";

// Server Component (기본). 정적 안내 페이지.
export default function HomePage() {
  return (
    <section>
      <h1>회의실 예약 시스템</h1>
      <p>devkit 하네스 테스트용 web 프론트입니다. 공유 FastAPI 계약을 소비합니다.</p>
      <ul>
        <li>
          <Link href="/rooms">회의실 목록 보기</Link>
        </li>
        <li>
          <Link href="/bookings">예약 목록 / 예약하기</Link>
        </li>
      </ul>
    </section>
  );
}
