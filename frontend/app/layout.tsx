import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PR Review Ops",
  description: "HITL, traces, and cost for ai-pr-review-agent",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="shell">
          <aside className="rail">
            <a className="brand" href="/">
              PR Review Ops
            </a>
            <nav>
              <a href="/reviews">Reviews</a>
              <a href="/hitl">HITL</a>
              <a href="/trace">Trace</a>
              <a href="/cost">Cost</a>
            </nav>
          </aside>
          <main className="main">{children}</main>
        </div>
      </body>
    </html>
  );
}
