import type { Metadata } from "next";
import { SnowEffect } from "@/components/ui/SnowEffect";
import "./globals.css";

export const metadata: Metadata = {
  title: "CodeTrack — Competitive Programming Dashboard",
  description:
    "Aggregate your Codeforces and LeetCode progress, ratings, streaks, and daily snapshots in one place.",
};

const THEME_INIT_SCRIPT = `(function(){try{var t=localStorage.getItem('codetrack_theme');if(t==='light'||t==='dark'){document.documentElement.dataset.theme=t;document.documentElement.classList.toggle('dark',t==='dark');document.documentElement.style.colorScheme=t;}}catch(e){}})();`;

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" data-theme="dark" className="dark" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="min-h-screen antialiased relative selection:bg-fuchsia-500/30 selection:text-white">
        <div className="aurora-bg" aria-hidden="true" />
        <div className="cyber-grid" aria-hidden="true" />
        <SnowEffect />
        {children}
      </body>
    </html>
  );
}
