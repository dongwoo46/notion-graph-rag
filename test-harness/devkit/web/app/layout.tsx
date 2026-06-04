import type { ReactNode } from "react";
import Link from "next/link";

export const metadata = {
  title: "회의실 예약",
  description: "devkit 하네스 테스트용 회의실 예약 web",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="ko">
      <body style={{ fontFamily: "system-ui, sans-serif", margin: 0 }}>
        <header
          style={{
            display: "flex",
            gap: 16,
            padding: "16px 24px",
            borderBottom: "1px solid #e5e7eb",
          }}
        >
          <strong>회의실 예약</strong>
          <nav style={{ display: "flex", gap: 12 }}>
            <Link href="/rooms">회의실</Link>
            <Link href="/bookings">예약</Link>
          </nav>
        </header>
        <main style={{ padding: 24, maxWidth: 720 }}>{children}</main>
      </body>
    </html>
  );
}
