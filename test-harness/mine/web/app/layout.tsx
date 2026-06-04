import type { ReactNode } from "react";

export const metadata = {
  title: "회의실 예약",
  description: "Meeting Room Reservation",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="ko">
      <body>
        <nav>
          <a href="/rooms">회의실</a>
          {" | "}
          <a href="/bookings">예약</a>
        </nav>
        <main>{children}</main>
      </body>
    </html>
  );
}
