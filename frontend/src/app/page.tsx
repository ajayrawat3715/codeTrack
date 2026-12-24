"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  Calendar,
  CheckCircle2,
  Flame,
  Map,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Zap,
} from "lucide-react";
import { getToken } from "@/lib/api";
import { SnowToggle } from "@/components/ui/SnowEffect";
import { ThemeToggle } from "@/components/ui/ThemeToggle";

type PreviewTab = "unified" | "leetcode" | "codeforces" | "atcoder";

const PREVIEW_DATA: Record<
  PreviewTab,
  {
    label: string;
    handle: string;
    solved: number;
    streak: number;
    ratingLabel: string;
    ratingValue: string;
    easy: number;
    medium: number;
    hard: number;
    pillClass: string;
    recent: { title: string; diff: "Easy" | "Medium" | "Hard"; tag: string }[];
  }
> = {
  unified: {
    label: "All Unified",
    handle: "4 platforms synced",
    solved: 742,
    streak: 19,
    ratingLabel: "Peak Rating",
    ratingValue: "1,846",
    easy: 310,
    medium: 342,
    hard: 90,
    pillClass: "bg-orange-100 text-orange-700 border-orange-200",
    recent: [
      { title: "Set Matrix Zeroes", diff: "Medium", tag: "Matrix · Array" },
      { title: "Merge Intervals", diff: "Medium", tag: "Sorting" },
      { title: "Shortest Path in Grid", diff: "Hard", tag: "BFS · Graph" },
    ],
  },
  leetcode: {
    label: "LeetCode",
    handle: "@ajayrawat3715",
    solved: 499,
    streak: 19,
    ratingLabel: "Contest Rating",
    ratingValue: "1,712",
    easy: 248,
    medium: 233,
    hard: 18,
    pillClass: "bg-amber-100 text-amber-800 border-amber-200",
    recent: [
      { title: "Generate Parentheses", diff: "Medium", tag: "Backtracking" },
      { title: "Task Scheduler", diff: "Medium", tag: "Greedy · Heap" },
      { title: "Min Cost to Connect Points", diff: "Medium", tag: "MST · Graph" },
    ],
  },
  codeforces: {
    label: "Codeforces",
    handle: "@cf_grinder",
    solved: 186,
    streak: 11,
    ratingLabel: "CF Rating",
    ratingValue: "1,548",
    easy: 44,
    medium: 92,
    hard: 50,
    pillClass: "bg-sky-100 text-sky-800 border-sky-200",
    recent: [
      { title: "1950D · Binary Cut", diff: "Medium", tag: "DP · Strings" },
      { title: "1945C · Left & Right Houses", diff: "Easy", tag: "Prefix Sums" },
      { title: "1932E · Final Countdown", diff: "Hard", tag: "Math" },
    ],
  },
  atcoder: {
    label: "AtCoder",
    handle: "@abc_solver",
    solved: 57,
    streak: 6,
    ratingLabel: "AC Rating",
    ratingValue: "1,120",
    easy: 18,
    medium: 17,
    hard: 22,
    pillClass: "bg-emerald-100 text-emerald-800 border-emerald-200",
    recent: [
      { title: "ABC350 D · New Friends", diff: "Medium", tag: "DSU" },
      { title: "ABC349 C · Airport Code", diff: "Easy", tag: "Strings" },
      { title: "ABC348 E · Minimize Sum", diff: "Hard", tag: "Tree DP" },
    ],
  },
};

const MINI_HEATMAP = [
  0, 1, 3, 2, 0, 4, 2, 1, 3, 4,
  1, 2, 4, 3, 1, 2, 0, 3, 4, 2,
  2, 0, 1, 4, 3, 2, 1, 2, 3, 4,
  0, 3, 2, 1, 4, 3, 2, 4, 4, 3,
];

export default function HomePage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<PreviewTab>("unified");
  const [hoveredHeatIdx, setHoveredHeatIdx] = useState<number | null>(null);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });

  useEffect(() => {
    if (getToken()) {
      router.replace("/dashboard");
    }
  }, [router]);

  const preview = PREVIEW_DATA[activeTab];
  const totalBreakdown = Math.max(1, preview.easy + preview.medium + preview.hard);

  const handleHeroMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const nx = (e.clientX - rect.left) / rect.width - 0.5;
    const ny = (e.clientY - rect.top) / rect.height - 0.5;
    setTilt({ x: nx * 14, y: -ny * 14 });
  };

  return (
    <main className="relative min-h-screen overflow-hidden bg-gradient-to-br from-[#FFF9F3] via-[#FFF0E4] to-[#F3F8FF] text-stone-900">
      {/* Soft pastel ambient glows inspired by warm studio 3D lighting */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-28 left-1/2 h-[540px] w-[760px] -translate-x-1/2 rounded-full bg-gradient-to-tr from-orange-200/60 via-amber-100/50 to-sky-200/45 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute bottom-0 left-[-10%] h-[420px] w-[420px] rounded-full bg-rose-200/35 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute top-1/3 right-[-8%] h-[380px] w-[380px] rounded-full bg-sky-200/40 blur-3xl"
      />

      {/* Top clean bar */}
      <header className="relative z-20 mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
        <Link href="/" className="group flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-orange-500 to-amber-500 text-white shadow-md shadow-orange-500/25 transition-transform group-hover:rotate-6 group-hover:scale-105">
            <Zap className="h-4 w-4 text-white" />
          </span>
          <span className="text-lg font-extrabold tracking-tight text-stone-900">
            code<span className="text-orange-600">track</span>
          </span>
        </Link>

        <div className="flex items-center gap-2 sm:gap-3">
          <SnowToggle />
          <ThemeToggle />
          <Link
            href="/login"
            className="hidden sm:inline-flex rounded-xl border border-stone-200/90 bg-white/80 px-4 py-2 text-xs font-semibold text-stone-700 shadow-sm backdrop-blur-md transition hover:border-orange-300 hover:text-orange-600"
          >
            Sign in
          </Link>
          <Link
            href="/login"
            className="btn-peach inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold"
          >
            Get Started
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </header>

      <div className="relative z-10 mx-auto max-w-6xl px-4 pb-20 pt-4 sm:px-6 sm:pt-8">
        {/* Hero Centerpiece with Frosted 3D Glass Sculpture + Bold Wordmark */}
        <section
          onMouseMove={handleHeroMouseMove}
          onMouseLeave={() => setTilt({ x: 0, y: 0 })}
          className="relative mx-auto flex max-w-4xl flex-col items-center text-center py-6 sm:py-10 animate-fade-up"
        >
          {/* Floating pastel tags */}
          <div className="mb-6 flex flex-wrap items-center justify-center gap-2 text-xs font-semibold">
            <span className="animate-float-slow inline-flex items-center gap-1.5 rounded-full border border-orange-200/90 bg-white/85 px-3.5 py-1 text-orange-700 shadow-sm backdrop-blur">
              <Flame className="h-3.5 w-3.5 text-orange-500" />
              Streak Sync
            </span>
            <span
              className="animate-float-slow inline-flex items-center gap-1.5 rounded-full border border-sky-200/90 bg-white/85 px-3.5 py-1 text-sky-700 shadow-sm backdrop-blur"
              style={{ animationDelay: "0.8s" }}
            >
              <CheckCircle2 className="h-3.5 w-3.5 text-sky-500" />
              4 Platforms Unified
            </span>
            <span
              className="animate-float-slow inline-flex items-center gap-1.5 rounded-full border border-emerald-200/90 bg-white/85 px-3.5 py-1 text-emerald-700 shadow-sm backdrop-blur"
              style={{ animationDelay: "1.6s" }}
            >
              <Map className="h-3.5 w-3.5 text-emerald-500" />
              AI Study Roadmaps
            </span>
          </div>

          {/* 3D Frosted Geometric Block + Overlaid Wordmark (hover tilts smoothly!) */}
          <div className="relative flex flex-col items-center justify-center py-6 sm:py-8 w-full select-none">
            <div
              className="pointer-events-none relative flex items-center justify-center transition-transform duration-300 ease-out"
              style={{
                transform: `perspective(900px) rotateX(${tilt.y}deg) rotateY(${tilt.x}deg)`,
              }}
            >
              {/* Soft ground shadow */}
              <div
                aria-hidden="true"
                className="absolute -bottom-5 h-10 w-56 rounded-full bg-orange-400/25 blur-2xl"
              />
              {/* Frosted 3D L-Prism Sculpture SVG */}
              <svg
                viewBox="0 0 360 320"
                className="h-52 w-60 sm:h-64 sm:w-72 drop-shadow-[0_28px_38px_rgba(234,88,12,0.18)]"
                aria-hidden="true"
              >
                <defs>
                  <linearGradient id="glassFaceLight" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#FFF7EE" stopOpacity="0.96" />
                    <stop offset="55%" stopColor="#FFD8B8" stopOpacity="0.82" />
                    <stop offset="100%" stopColor="#FDBA8C" stopOpacity="0.88" />
                  </linearGradient>
                  <linearGradient id="glassSideLeft" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#FED7AA" stopOpacity="0.85" />
                    <stop offset="100%" stopColor="#FB923C" stopOpacity="0.52" />
                  </linearGradient>
                  <linearGradient id="glassSideInner" x1="0%" y1="0%" x2="0%" y2="100%">
                    <stop offset="0%" stopColor="#FFFFFF" stopOpacity="0.9" />
                    <stop offset="100%" stopColor="#FDBA74" stopOpacity="0.65" />
                  </linearGradient>
                </defs>
                {/* Left extruded depth */}
                <path
                  d="M78 72 L114 38 L114 148 L78 178 Z"
                  fill="url(#glassSideLeft)"
                  stroke="rgba(255,255,255,0.75)"
                  strokeWidth="1.5"
                />
                {/* Bottom horizontal overhang */}
                <path
                  d="M78 178 L184 198 L216 164 L114 148 Z"
                  fill="url(#glassSideInner)"
                  stroke="rgba(255,255,255,0.8)"
                  strokeWidth="1.5"
                />
                {/* Inner vertical step face */}
                <path
                  d="M174 176 L210 144 L210 250 L174 284 Z"
                  fill="url(#glassSideLeft)"
                  stroke="rgba(255,255,255,0.75)"
                  strokeWidth="1.5"
                />
                {/* Front frosted 3D corner block */}
                <path
                  d="M114 38 Q114 30 124 32 L276 60 Q286 62 286 72 L286 244 Q286 254 276 256 L216 286 Q210 288 210 278 L210 166 L120 150 Q114 148 114 140 Z"
                  fill="url(#glassFaceLight)"
                  stroke="rgba(255,255,255,0.9)"
                  strokeWidth="2"
                />
                {/* Specular highlight edge */}
                <path
                  d="M124 36 L274 64 L274 240"
                  fill="none"
                  stroke="rgba(255,255,255,0.85)"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                />
              </svg>
            </div>

            {/* Crisp Overlaid Wordmark */}
            <h1 className="relative -mt-32 sm:-mt-40 text-5xl sm:text-7xl font-black tracking-tight text-stone-900">
              <span className="text-[#E6480F] drop-shadow-[0_4px_20px_rgba(255,255,255,0.85)]">
                code
              </span>
              <span className="text-stone-900 drop-shadow-[0_4px_20px_rgba(255,255,255,0.85)]">
                track
              </span>
            </h1>

            <p className="relative mt-16 sm:mt-20 max-w-2xl text-base sm:text-xl font-medium text-stone-600 leading-relaxed">
              One warm, fast hub for{" "}
              <span className="font-bold text-amber-700">LeetCode</span>,{" "}
              <span className="font-bold text-sky-700">Codeforces</span>,{" "}
              <span className="font-bold text-emerald-700">AtCoder</span>, and{" "}
              <span className="font-bold text-violet-700">CodeChef</span> — live rating curves, daily streaks, topic mastery, and AI study roadmaps.
            </p>
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-center gap-3.5">
            <Link
              href="/login"
              className="btn-peach group inline-flex items-center gap-2 rounded-2xl px-7 py-3.5 text-sm font-bold"
            >
              <Sparkles className="h-4 w-4" />
              Get Started Free
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
            </Link>
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-2xl border border-stone-200/90 bg-white/85 px-6 py-3.5 text-sm font-bold text-stone-800 shadow-sm backdrop-blur-md transition hover:-translate-y-0.5 hover:border-orange-300 hover:bg-white"
            >
              Open Dashboard
            </Link>
          </div>
        </section>

        {/* Interactive Light Pastel Dashboard Preview */}
        <section className="mt-10 rounded-3xl border border-white/90 bg-white/75 p-5 sm:p-7 shadow-[0_24px_60px_-24px_rgba(120,75,40,0.22)] backdrop-blur-xl animate-fade-up">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-stone-200/70 pb-4 mb-5">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-orange-100 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-orange-700">
                <Sparkles className="h-3 w-3" />
                Live Interactive Preview
              </span>
              <h2 className="mt-1.5 text-lg font-extrabold text-stone-900">
                Switch platforms to explore your workspace
              </h2>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {(Object.keys(PREVIEW_DATA) as PreviewTab[]).map((tab) => {
                const active = activeTab === tab;
                return (
                  <button
                    key={tab}
                    type="button"
                    onClick={() => setActiveTab(tab)}
                    className={`rounded-xl px-3.5 py-1.5 text-xs font-bold transition active:scale-95 ${
                      active
                        ? "btn-peach"
                        : "border border-stone-200 bg-stone-50/90 text-stone-600 hover:bg-orange-50 hover:text-orange-700"
                    }`}
                  >
                    {PREVIEW_DATA[tab].label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid gap-5 lg:grid-cols-12">
            {/* Left Pastel Metrics & Heatmap */}
            <div className="lg:col-span-7 space-y-4">
              <div className="grid grid-cols-3 gap-3">
                <div className="rounded-2xl border border-orange-100 bg-gradient-to-br from-orange-50/90 to-white p-4 shadow-sm transition hover:-translate-y-0.5">
                  <div className="text-[11px] font-semibold text-stone-500">Problems Solved</div>
                  <div className="mt-1 text-2xl sm:text-3xl font-black text-stone-900">
                    {preview.solved}
                  </div>
                  <div className="mt-0.5 text-[11px] font-semibold text-orange-600 truncate">
                    {preview.handle}
                  </div>
                </div>

                <div className="rounded-2xl border border-amber-100 bg-gradient-to-br from-amber-50/90 to-white p-4 shadow-sm transition hover:-translate-y-0.5">
                  <div className="text-[11px] font-semibold text-stone-500">Streak</div>
                  <div className="mt-1 text-2xl sm:text-3xl font-black text-amber-600 flex items-center gap-1">
                    {preview.streak}d
                    <Flame className="h-5 w-5 text-orange-500 animate-flame" />
                  </div>
                  <div className="mt-0.5 text-[11px] text-stone-500">Daily auto-sync</div>
                </div>

                <div className="rounded-2xl border border-sky-100 bg-gradient-to-br from-sky-50/90 to-white p-4 shadow-sm transition hover:-translate-y-0.5">
                  <div className="text-[11px] font-semibold text-stone-500">
                    {preview.ratingLabel}
                  </div>
                  <div className="mt-1 text-2xl sm:text-3xl font-black text-sky-700 flex items-center gap-1">
                    {preview.ratingValue}
                    <TrendingUp className="h-4 w-4 text-sky-500" />
                  </div>
                  <div className="mt-0.5 text-[11px] text-stone-500">Contest curve</div>
                </div>
              </div>

              {/* Difficulty bar */}
              <div className="rounded-2xl border border-stone-200/80 bg-white/90 p-4 space-y-2.5 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-bold text-stone-800">Difficulty Mix</span>
                  <div className="flex items-center gap-3 text-[11px] font-semibold">
                    <span className="text-emerald-600">Easy {preview.easy}</span>
                    <span className="text-amber-600">Medium {preview.medium}</span>
                    <span className="text-rose-600">Hard {preview.hard}</span>
                  </div>
                </div>
                <div className="flex h-3 w-full overflow-hidden rounded-full bg-stone-100 gap-0.5">
                  <div
                    className="h-full bg-emerald-400 transition-all duration-500"
                    style={{ width: `${(preview.easy / totalBreakdown) * 100}%` }}
                  />
                  <div
                    className="h-full bg-amber-400 transition-all duration-500"
                    style={{ width: `${(preview.medium / totalBreakdown) * 100}%` }}
                  />
                  <div
                    className="h-full bg-rose-400 transition-all duration-500"
                    style={{ width: `${(preview.hard / totalBreakdown) * 100}%` }}
                  />
                </div>
              </div>

              {/* Pastel Hover Heatmap */}
              <div className="rounded-2xl border border-stone-200/80 bg-white/90 p-4 shadow-sm">
                <div className="flex items-center justify-between text-xs mb-2.5">
                  <span className="font-bold text-stone-800">Activity Pulse (Hover squares)</span>
                  <span className="text-[11px] font-medium text-stone-500">
                    {hoveredHeatIdx !== null
                      ? `${MINI_HEATMAP[hoveredHeatIdx]} solves on day ${hoveredHeatIdx + 1}`
                      : "40-day streak preview"}
                  </span>
                </div>
                <div className="grid grid-cols-10 gap-1.5">
                  {MINI_HEATMAP.map((level, idx) => {
                    const cls =
                      level === 0
                        ? "bg-stone-100"
                        : level === 1
                        ? "bg-orange-200"
                        : level === 2
                        ? "bg-orange-300"
                        : level === 3
                        ? "bg-orange-400"
                        : "bg-orange-500";
                    return (
                      <div
                        key={idx}
                        onMouseEnter={() => setHoveredHeatIdx(idx)}
                        onMouseLeave={() => setHoveredHeatIdx(null)}
                        className={`h-4 rounded-md transition-transform duration-150 hover:scale-125 cursor-pointer ${cls}`}
                      />
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Right Solved Problems & Quick Setup */}
            <div className="lg:col-span-5 flex flex-col justify-between gap-4 rounded-2xl border border-stone-200/80 bg-gradient-to-b from-white to-orange-50/40 p-4 shadow-sm">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-bold text-stone-800">Tagged Recent Solves</span>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-[10px] font-bold ${preview.pillClass}`}
                  >
                    {preview.label}
                  </span>
                </div>
                <div className="space-y-2">
                  {preview.recent.map((item) => (
                    <div
                      key={item.title}
                      className="flex items-center justify-between gap-2 rounded-xl border border-stone-200/75 bg-white px-3.5 py-2.5 text-xs shadow-sm transition hover:-translate-y-0.5 hover:border-orange-200"
                    >
                      <div className="min-w-0">
                        <div className="font-bold text-stone-900 truncate">{item.title}</div>
                        <div className="text-[11px] text-stone-500">{item.tag}</div>
                      </div>
                      <span
                        className={`shrink-0 rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                          item.diff === "Easy"
                            ? "bg-emerald-100 text-emerald-700"
                            : item.diff === "Medium"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-rose-100 text-rose-700"
                        }`}
                      >
                        {item.diff}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl border border-orange-200/80 bg-gradient-to-r from-orange-50 to-amber-50 p-3.5 flex items-center justify-between gap-3">
                <div className="text-xs">
                  <div className="font-bold text-stone-900">Ready in ~30 seconds</div>
                  <div className="text-[11px] text-stone-600">
                    Enter handle → paste bio code → sync stats
                  </div>
                </div>
                <Link
                  href="/login"
                  className="btn-peach inline-flex shrink-0 items-center gap-1 rounded-xl px-3.5 py-2 text-xs font-bold"
                >
                  Start Free
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* Light Pastel Feature Highlights */}
        <section className="mt-8 grid gap-4 text-left sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-2xl border border-white bg-white/80 p-5 shadow-sm backdrop-blur transition hover:-translate-y-1 hover:shadow-md">
            <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <h3 className="text-sm font-bold text-stone-900">Zero Passwords Needed</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-stone-600">
              Verify handle ownership with a one-time bio code. Only public profile stats are read.
            </p>
          </div>

          <div className="rounded-2xl border border-white bg-white/80 p-5 shadow-sm backdrop-blur transition hover:-translate-y-1 hover:shadow-md">
            <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700">
              <BarChart3 className="h-5 w-5" />
            </div>
            <h3 className="text-sm font-bold text-stone-900">Instant Snapshots</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-stone-600">
              Difficulty breakdowns, rating curves, and tagged submissions served fast from cache.
            </p>
          </div>

          <div className="rounded-2xl border border-white bg-white/80 p-5 shadow-sm backdrop-blur transition hover:-translate-y-1 hover:shadow-md">
            <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-orange-100 text-orange-700">
              <Calendar className="h-5 w-5" />
            </div>
            <h3 className="text-sm font-bold text-stone-900">Contest Email Alerts</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-stone-600">
              Track upcoming Codeforces, LeetCode &amp; AtCoder rounds with 30m/1h email reminders.
            </p>
          </div>

          <div className="rounded-2xl border border-white bg-white/80 p-5 shadow-sm backdrop-blur transition hover:-translate-y-1 hover:shadow-md">
            <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-violet-100 text-violet-700">
              <BookOpen className="h-5 w-5" />
            </div>
            <h3 className="text-sm font-bold text-stone-900">AI Roadmaps &amp; Sheets</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-stone-600">
              Open DSA sheets right inside CodeTrack and build personalized weak-topic roadmaps.
            </p>
          </div>
        </section>
      </div>
    </main>
  );
}
