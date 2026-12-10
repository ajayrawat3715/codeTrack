import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CodeTrack — Competitive Programming Dashboard",
  description:
    "Aggregate your Codeforces and LeetCode progress, ratings, streaks, and daily snapshots in one place.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased relative selection:bg-fuchsia-500/30 selection:text-white">
        <div className="aurora-bg" aria-hidden="true" />
        <div className="cyber-grid" aria-hidden="true" />
        {children}
      </body>
    </html>
  );
}
