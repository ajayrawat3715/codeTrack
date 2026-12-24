"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BarChart3,
  BellRing,
  BookOpen,
  Calendar,
  Check,
  CheckCircle2,
  Copy,
  Flame,
  Map,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Zap,
} from "lucide-react";
import { getToken } from "@/lib/api";
import { AiChatbotButton } from "@/components/ui/AiChatbotButton";
import { PlatformLogo } from "@/components/ui/PlatformLogo";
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

const PLATFORM_BAR = [
  { key: "leetcode" as const, name: "LeetCode", stat: "499 solved", tab: "leetcode" as PreviewTab },
  { key: "codeforces" as const, name: "Codeforces", stat: "1,548 rated", tab: "codeforces" as PreviewTab },
  { key: "atcoder" as const, name: "AtCoder", stat: "ABC & ARC", tab: "atcoder" as PreviewTab },
  { key: "codechef" as const, name: "CodeChef", stat: "Long & Starters", tab: "unified" as PreviewTab },
];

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
  const [copiedDemo, setCopiedDemo] = useState(false);
  const [demoLeadMins, setDemoLeadMins] = useState<30 | 60>(30);
  const [demoTopics, setDemoTopics] = useState<Record<string, boolean>>({
    "Sliding Window": true,
    "Graphs & BFS": true,
    "Dynamic Programming": false,
  });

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

  const selectPlatformAndScroll = (tab: PreviewTab) => {
    setActiveTab(tab);
    const el = document.getElementById("live-preview");
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  };

  return (
    <main className="relative min-h-screen overflow-hidden bg-gradient-to-br from-[#FFF9F3] via-[#FFF0E4] to-[#F3F8FF] text-stone-900">
      {/* Studio ambient lighting glows */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-24 left-1/2 h-[540px] w-[820px] -translate-x-1/2 rounded-full bg-gradient-to-tr from-orange-200/65 via-amber-100/55 to-sky-200/50 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute top-40 left-[-8%] h-[360px] w-[360px] rounded-full bg-rose-200/40 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute top-28 right-[-8%] h-[380px] w-[380px] rounded-full bg-sky-200/45 blur-3xl"
      />

      {/* Top Navigation */}
      <header className="relative z-20 mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-5 sm:px-6">
        <Link href="/" className="group flex items-center gap-3 shrink-0">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-orange-500 to-amber-500 text-white shadow-md shadow-orange-500/25 transition-transform group-hover:rotate-6 group-hover:scale-105">
            <Zap className="h-5 w-5 text-white" />
          </span>
          <span className="text-xl sm:text-2xl font-black tracking-tight text-stone-900">
            code<span className="text-orange-600">track</span>
          </span>
        </Link>

        <nav className="hidden md:flex items-center gap-7 text-sm sm:text-[15px] font-semibold text-stone-700">
          <a href="#live-preview" className="hover:text-orange-600 transition">
            Live Preview
          </a>
          <a href="#features" className="hover:text-orange-600 transition">
            Features
          </a>
          <Link href="/roadmap" className="hover:text-orange-600 transition">
            AI Roadmap
          </Link>
        </nav>

        <div className="flex items-center gap-2.5 sm:gap-3">
          <AiChatbotButton variant="light" />
          <SnowToggle />
          <ThemeToggle />
          <Link
            href="/login"
            className="hidden sm:inline-flex rounded-xl border border-stone-200/90 bg-white/90 px-4 py-2 text-sm font-semibold text-stone-700 shadow-sm backdrop-blur-md transition hover:border-orange-300 hover:text-orange-600"
          >
            Sign in
          </Link>
          <Link
            href="/login"
            className="btn-peach inline-flex items-center gap-1.5 rounded-xl px-5 py-2 text-sm font-bold"
          >
            Get Started
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </header>

      <div className="relative z-10 mx-auto max-w-6xl px-4 pb-20 pt-2 sm:px-6 sm:pt-4">
        {/* Rich 3-Column Bento Hero (No empty sides!) */}
        <section
          onMouseMove={handleHeroMouseMove}
          onMouseLeave={() => setTilt({ x: 0, y: 0 })}
          className="grid items-center gap-6 lg:grid-cols-12 py-4 sm:py-6 animate-fade-up"
        >
          {/* LEFT FLOATING STACK (desktop) */}
          <div className="hidden lg:flex lg:col-span-3 flex-col gap-4">
            {/* Platforms Card with Real Logos */}
            <div className="animate-float-slow rounded-2xl border border-white bg-white/80 p-4 shadow-[0_18px_40px_-20px_rgba(120,75,40,0.28)] backdrop-blur-xl">
              <div className="flex items-center justify-between mb-3">
                <span className="text-[11px] font-bold uppercase tracking-wider text-stone-500">
                  Synced Profiles
                </span>
                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                  Live API
                </span>
              </div>
              <div className="space-y-2">
                {PLATFORM_BAR.map((p) => (
                  <button
                    key={p.key}
                    type="button"
                    onClick={() => selectPlatformAndScroll(p.tab)}
                    className="flex w-full items-center justify-between rounded-xl border border-stone-100 bg-white/90 px-3 py-2 text-left text-xs shadow-sm transition hover:-translate-y-0.5 hover:border-orange-200"
                  >
                    <span className="flex items-center gap-2 font-bold text-stone-800">
                      <PlatformLogo platform={p.key} className="h-4 w-4" />
                      {p.name}
                    </span>
                    <span className="text-[11px] font-semibold text-stone-500">{p.stat}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Rating Sparkline Mini Card */}
            <div
              className="animate-float-slow rounded-2xl border border-white bg-gradient-to-br from-sky-50/90 to-white/90 p-4 shadow-[0_18px_40px_-20px_rgba(14,116,144,0.22)] backdrop-blur-xl"
              style={{ animationDelay: "1s" }}
            >
              <div className="flex items-center justify-between text-xs">
                <span className="font-bold text-stone-700 flex items-center gap-1.5">
                  <TrendingUp className="h-3.5 w-3.5 text-sky-600" />
                  Rating Trend
                </span>
                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                  +142 XP
                </span>
              </div>
              <svg viewBox="0 0 180 46" className="mt-2.5 h-10 w-full" aria-hidden="true">
                <defs>
                  <linearGradient id="sparkFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#0284C7" stopOpacity="0.28" />
                    <stop offset="100%" stopColor="#0284C7" stopOpacity="0" />
                  </linearGradient>
                </defs>
                <path
                  d="M4 38 C 28 36, 40 24, 62 27 C 86 30, 102 15, 126 18 C 146 21, 162 8, 176 6 L 176 44 L 4 44 Z"
                  fill="url(#sparkFill)"
                />
                <path
                  d="M4 38 C 28 36, 40 24, 62 27 C 86 30, 102 15, 126 18 C 146 21, 162 8, 176 6"
                  fill="none"
                  stroke="#0284C7"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                />
                <circle cx="176" cy="6" r="3.5" fill="#EA580C" stroke="#fff" strokeWidth="1.5" />
              </svg>
            </div>
          </div>

          {/* CENTER 3D FROSTED SCULPTURE + WORDMARK + CTAs */}
          <div className="lg:col-span-6 flex flex-col items-center text-center">
            {/* Top feature pills */}
            <div className="mb-4 flex flex-wrap items-center justify-center gap-2 text-xs font-semibold">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-orange-200/90 bg-white/85 px-3 py-1 text-orange-700 shadow-sm backdrop-blur">
                <Flame className="h-3.5 w-3.5 text-orange-500" />
                Streak Sync
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-200/90 bg-white/85 px-3 py-1 text-sky-700 shadow-sm backdrop-blur">
                <CheckCircle2 className="h-3.5 w-3.5 text-sky-500" />
                4 Platforms Unified
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200/90 bg-white/85 px-3 py-1 text-emerald-700 shadow-sm backdrop-blur">
                <Map className="h-3.5 w-3.5 text-emerald-500" />
                AI Roadmaps
              </span>
            </div>

            {/* 3D Frosted Glass Sculpture with Orbiting Platform Logos */}
            <div className="relative flex flex-col items-center justify-center py-4 w-full select-none">
              {/* Orbiting Logo Badges around the 3D Block */}
              <button
                type="button"
                onClick={() => selectPlatformAndScroll("leetcode")}
                title="Preview LeetCode stats"
                className="animate-float-slow absolute left-4 sm:left-14 top-4 z-20 flex h-11 w-11 items-center justify-center rounded-2xl border border-white bg-white/90 shadow-lg shadow-amber-500/15 backdrop-blur transition hover:scale-110"
              >
                <PlatformLogo platform="leetcode" className="h-6 w-6" />
              </button>
              <button
                type="button"
                onClick={() => selectPlatformAndScroll("codeforces")}
                title="Preview Codeforces stats"
                className="animate-float-slow absolute right-4 sm:right-14 top-6 z-20 flex h-11 w-11 items-center justify-center rounded-2xl border border-white bg-white/90 shadow-lg shadow-sky-500/15 backdrop-blur transition hover:scale-110"
                style={{ animationDelay: "0.7s" }}
              >
                <PlatformLogo platform="codeforces" className="h-6 w-6" />
              </button>
              <button
                type="button"
                onClick={() => selectPlatformAndScroll("atcoder")}
                title="Preview AtCoder stats"
                className="animate-float-slow absolute left-6 sm:left-16 bottom-12 z-20 flex h-10 w-10 items-center justify-center rounded-2xl border border-white bg-white/90 shadow-lg shadow-emerald-500/15 backdrop-blur transition hover:scale-110"
                style={{ animationDelay: "1.4s" }}
              >
                <PlatformLogo platform="atcoder" className="h-6 w-6" />
              </button>
              <button
                type="button"
                onClick={() => selectPlatformAndScroll("unified")}
                title="Preview CodeChef stats"
                className="animate-float-slow absolute right-6 sm:right-16 bottom-12 z-20 flex h-10 w-10 items-center justify-center rounded-2xl border border-white bg-white/90 shadow-lg shadow-violet-500/15 backdrop-blur transition hover:scale-110"
                style={{ animationDelay: "2s" }}
              >
                <PlatformLogo platform="codechef" className="h-6 w-6" />
              </button>

              {/* Soft Chunky 3D Translucent Glass Sculpture */}
              <div
                className="pointer-events-none relative flex items-center justify-center transition-transform duration-300 ease-out"
                style={{
                  transform: `perspective(950px) rotateX(${tilt.y}deg) rotateY(${tilt.x}deg)`,
                }}
              >
                <div
                  aria-hidden="true"
                  className="absolute -bottom-4 h-12 w-60 rounded-full bg-orange-400/30 blur-2xl"
                />
                <svg
                  viewBox="0 0 380 300"
                  className="h-52 w-64 sm:h-64 sm:w-80 drop-shadow-[0_32px_44px_rgba(234,88,12,0.22)]"
                  aria-hidden="true"
                >
                  <defs>
                    <linearGradient id="peachFront" x1="15%" y1="0%" x2="85%" y2="100%">
                      <stop offset="0%" stopColor="#FFFDF9" stopOpacity="0.96" />
                      <stop offset="48%" stopColor="#FFE1C6" stopOpacity="0.88" />
                      <stop offset="100%" stopColor="#FDBA8C" stopOpacity="0.92" />
                    </linearGradient>
                    <linearGradient id="peachLeft" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" stopColor="#FED7AA" stopOpacity="0.9" />
                      <stop offset="100%" stopColor="#FB923C" stopOpacity="0.58" />
                    </linearGradient>
                    <linearGradient id="peachTop" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" stopColor="#FFFFFF" stopOpacity="0.95" />
                      <stop offset="100%" stopColor="#FFEDD5" stopOpacity="0.85" />
                    </linearGradient>
                    <filter id="softInnerBlur" x="-10%" y="-10%" width="120%" height="120%">
                      <feGaussianBlur stdDeviation="4" />
                    </filter>
                  </defs>
                  {/* Back soft aura blob */}
                  <ellipse cx="195" cy="150" rx="115" ry="96" fill="#FDBA74" fillOpacity="0.22" filter="url(#softInnerBlur)" />
                  {/* Left bevel depth */}
                  <path
                    d="M72 78 Q72 64 84 54 L116 30 L116 146 L72 174 Z"
                    fill="url(#peachLeft)"
                  />
                  {/* Bottom overhang step */}
                  <path
                    d="M72 174 L178 192 L212 162 L116 146 Z"
                    fill="url(#peachTop)"
                  />
                  {/* Lower inner left face */}
                  <path
                    d="M174 176 L212 148 L212 252 L174 276 Z"
                    fill="url(#peachLeft)"
                  />
                  {/* Chunky rounded 3D frosted front block */}
                  <path
                    d="M116 32 Q116 20 130 22 L292 50 Q308 54 308 70 L308 238 Q308 254 294 260 L226 282 Q212 286 212 272 L212 162 L124 146 Q116 144 116 134 Z"
                    fill="url(#peachFront)"
                    stroke="rgba(255,255,255,0.92)"
                    strokeWidth="2.5"
                  />
                  {/* Soft specular inner glow */}
                  <path
                    d="M132 34 L288 60 Q296 62 296 72 L296 232"
                    fill="none"
                    stroke="rgba(255,255,255,0.85)"
                    strokeWidth="3.5"
                    strokeLinecap="round"
                  />
                </svg>
              </div>

              {/* Bold Brand Lockup Overlaid cleanly */}
              <h1 className="relative -mt-32 sm:-mt-40 text-5xl sm:text-7xl font-black tracking-tight">
                <span className="text-[#E6480F] drop-shadow-[0_6px_22px_rgba(255,255,255,0.95)]">
                  code
                </span>
                <span className="text-stone-900 drop-shadow-[0_6px_22px_rgba(255,255,255,0.95)]">
                  track
                </span>
              </h1>

              <p className="relative mt-16 sm:mt-20 text-xl sm:text-2xl font-extrabold tracking-tight text-stone-900">
                Track Every Grind. Flex Every Streak.
              </p>
              <p className="mt-2.5 max-w-xl text-sm sm:text-base text-stone-600 leading-relaxed">
                Your unified dashboard for{" "}
                <strong className="text-amber-700">LeetCode</strong>,{" "}
                <strong className="text-sky-700">Codeforces</strong>,{" "}
                <strong className="text-emerald-700">AtCoder</strong>, and{" "}
                <strong className="text-violet-700">CodeChef</strong> — instant snapshots, contest email alerts, DSA sheets, and AI roadmaps.
              </p>
            </div>

            {/* CTAs */}
            <div className="mt-2 flex flex-wrap items-center justify-center gap-3">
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
                className="inline-flex items-center gap-2 rounded-2xl border border-stone-200/90 bg-white/90 px-6 py-3.5 text-sm font-bold text-stone-800 shadow-sm backdrop-blur transition hover:-translate-y-0.5 hover:border-orange-300 hover:bg-white"
              >
                Open Dashboard
              </Link>
            </div>
          </div>

          {/* RIGHT FLOATING STACK (desktop) */}
          <div className="hidden lg:flex lg:col-span-3 flex-col gap-4">
            {/* Contest Email Reminder Preview Card */}
            <div
              className="animate-float-slow rounded-2xl border border-white bg-gradient-to-br from-orange-50/90 to-white/90 p-4 shadow-[0_18px_40px_-20px_rgba(234,88,12,0.25)] backdrop-blur-xl"
              style={{ animationDelay: "0.5s" }}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-bold text-orange-700">
                  <BellRing className="h-3.5 w-3.5 text-orange-500" />
                  Contest Alert
                </span>
                <span className="rounded-full bg-orange-100 px-2 py-0.5 text-[10px] font-bold text-orange-700">
                  30m before
                </span>
              </div>
              <div className="flex items-center gap-2.5 rounded-xl border border-orange-100 bg-white p-2.5 shadow-sm">
                <PlatformLogo platform="leetcode" className="h-5 w-5 shrink-0" />
                <div className="min-w-0 text-left">
                  <div className="text-xs font-bold text-stone-900 truncate">Weekly Contest</div>
                  <div className="text-[10px] text-stone-500">Email queued to inbox</div>
                </div>
              </div>
            </div>

            {/* Streak & AI Roadmap Mini Card */}
            <div
              className="animate-float-slow rounded-2xl border border-white bg-gradient-to-br from-emerald-50/90 to-white/90 p-4 shadow-[0_18px_40px_-20px_rgba(16,185,129,0.22)] backdrop-blur-xl"
              style={{ animationDelay: "1.4s" }}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold text-stone-800 flex items-center gap-1.5">
                  <Flame className="h-4 w-4 text-orange-500 animate-flame" />
                  19 Day Streak
                </span>
                <span className="text-[11px] font-bold text-emerald-700">Lv.3 Locked In</span>
              </div>
              <div className="rounded-xl border border-emerald-100 bg-white p-2.5 space-y-1.5 shadow-sm">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="font-semibold text-stone-700">AI Roadmap: DP &amp; Trees</span>
                  <span className="font-bold text-emerald-700">75%</span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-stone-100">
                  <div className="h-full w-3/4 rounded-full bg-gradient-to-r from-emerald-400 to-teal-500" />
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Visible Platform Logo Bar across all screen sizes */}
        <section className="mt-2 flex flex-wrap items-center justify-center gap-2.5 sm:gap-3 animate-fade-up">
          <span className="text-[11px] font-bold uppercase tracking-wider text-stone-400 mr-1">
            Integrated with
          </span>
          {PLATFORM_BAR.map((p) => (
            <button
              key={p.key}
              type="button"
              onClick={() => selectPlatformAndScroll(p.tab)}
              className="inline-flex items-center gap-2 rounded-full border border-white bg-white/85 px-4 py-2 text-xs font-bold text-stone-800 shadow-sm backdrop-blur transition hover:-translate-y-0.5 hover:border-orange-200 hover:shadow-md"
            >
              <PlatformLogo platform={p.key} className="h-4 w-4" />
              <span>{p.name}</span>
              <span className="hidden sm:inline text-[11px] font-medium text-stone-400">
                · {p.stat}
              </span>
            </button>
          ))}
        </section>

        {/* Interactive Light Pastel Dashboard Preview */}
        <section
          id="live-preview"
          className="mt-8 rounded-3xl border border-white/90 bg-white/80 p-5 sm:p-7 shadow-[0_24px_60px_-24px_rgba(120,75,40,0.22)] backdrop-blur-xl animate-fade-up"
        >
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
                    className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-xs font-bold transition active:scale-95 ${
                      active
                        ? "btn-peach"
                        : "border border-stone-200 bg-stone-50/90 text-stone-600 hover:bg-orange-50 hover:text-orange-700"
                    }`}
                  >
                    {tab !== "unified" && <PlatformLogo platform={tab} className="h-3.5 w-3.5" />}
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

        {/* Interactive Light Pastel Feature Bento Grid */}
        <section id="features" className="mt-12 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2 text-left">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-orange-100 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-orange-700">
                <Sparkles className="h-3 w-3" />
                Built for Consistency
              </span>
              <h2 className="mt-2 text-2xl sm:text-3xl font-black tracking-tight text-stone-900">
                Everything you need to level up faster
              </h2>
            </div>
            <p className="text-sm text-stone-600">
              Try the interactive mini-widgets inside each card.
            </p>
          </div>

          <div className="grid gap-5 text-left md:grid-cols-2 lg:grid-cols-4">
            {/* Card 1: Bio Verification (interactive copy) */}
            <div className="group flex flex-col justify-between rounded-3xl border border-emerald-100/90 bg-gradient-to-b from-emerald-50/75 via-white/95 to-white p-5 shadow-[0_18px_40px_-24px_rgba(16,185,129,0.3)] backdrop-blur transition duration-200 hover:-translate-y-1.5 hover:shadow-[0_24px_48px_-22px_rgba(16,185,129,0.35)]">
              <div>
                <div className="mb-4 flex items-center justify-between">
                  <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-emerald-400 to-teal-500 text-white shadow-md shadow-emerald-500/20">
                    <ShieldCheck className="h-5 w-5 text-white" />
                  </div>
                  <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-700">
                    Public API Only
                  </span>
                </div>
                <h3 className="text-base font-extrabold text-stone-900">Zero Passwords Needed</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-stone-600">
                  Prove ownership with a one-time code in your bio. Your credentials never leave your browser.
                </p>

                <div className="mt-4 rounded-2xl border border-emerald-100 bg-white p-3 shadow-sm">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-stone-400 mb-1.5">
                    One-time bio token
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <code className="text-xs font-bold text-emerald-700">codetrack-8f2a9c</code>
                    <button
                      type="button"
                      onClick={() => {
                        navigator.clipboard?.writeText("codetrack-8f2a9c");
                        setCopiedDemo(true);
                        setTimeout(() => setCopiedDemo(false), 1400);
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2 py-1 text-[11px] font-bold text-emerald-700 transition hover:bg-emerald-100"
                    >
                      {copiedDemo ? (
                        <>
                          <Check className="h-3 w-3" />
                          Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3 w-3" />
                          Copy
                        </>
                      )}
                    </button>
                  </div>
                </div>
              </div>

              <Link
                href="/login"
                className="mt-4 inline-flex items-center gap-1 text-xs font-bold text-emerald-700 group-hover:translate-x-0.5 transition"
              >
                Link your handles
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {/* Card 2: Instant Snapshots (interactive mini bars) */}
            <div className="group flex flex-col justify-between rounded-3xl border border-sky-100/90 bg-gradient-to-b from-sky-50/75 via-white/95 to-white p-5 shadow-[0_18px_40px_-24px_rgba(14,165,233,0.3)] backdrop-blur transition duration-200 hover:-translate-y-1.5 hover:shadow-[0_24px_48px_-22px_rgba(14,165,233,0.35)]">
              <div>
                <div className="mb-4 flex items-center justify-between">
                  <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-sky-400 to-indigo-500 text-white shadow-md shadow-sky-500/20">
                    <BarChart3 className="h-5 w-5 text-white" />
                  </div>
                  <div className="flex items-center -space-x-1.5">
                    {(["leetcode", "codeforces", "atcoder"] as const).map((plat) => (
                      <span
                        key={plat}
                        className="flex h-6 w-6 items-center justify-center rounded-full border border-white bg-white shadow-sm"
                      >
                        <PlatformLogo platform={plat} className="h-3.5 w-3.5" />
                      </span>
                    ))}
                  </div>
                </div>
                <h3 className="text-base font-extrabold text-stone-900">Instant Snapshots</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-stone-600">
                  Normalized Easy / Medium / Hard stats, rating curves, and tagged submissions cached daily.
                </p>

                <div className="mt-4 rounded-2xl border border-sky-100 bg-white p-3 shadow-sm space-y-2">
                  <div className="flex items-center justify-between text-[11px] font-bold">
                    <span className="text-stone-700">Live Difficulty Split</span>
                    <span className="text-sky-700">499 solved</span>
                  </div>
                  <div className="grid grid-cols-3 gap-1.5 text-center text-[10px] font-bold">
                    <div className="rounded-lg bg-emerald-50 py-1.5 text-emerald-700">
                      Easy 248
                    </div>
                    <div className="rounded-lg bg-amber-50 py-1.5 text-amber-700">
                      Med 233
                    </div>
                    <div className="rounded-lg bg-rose-50 py-1.5 text-rose-700">
                      Hard 18
                    </div>
                  </div>
                </div>
              </div>

              <a
                href="#live-preview"
                className="mt-4 inline-flex items-center gap-1 text-xs font-bold text-sky-700 group-hover:translate-x-0.5 transition"
              >
                Explore dashboard preview
                <ArrowRight className="h-3.5 w-3.5" />
              </a>
            </div>

            {/* Card 3: Contest Email Alerts (interactive 30m/60m switcher) */}
            <div className="group flex flex-col justify-between rounded-3xl border border-orange-100/90 bg-gradient-to-b from-orange-50/75 via-white/95 to-white p-5 shadow-[0_18px_40px_-24px_rgba(249,115,22,0.3)] backdrop-blur transition duration-200 hover:-translate-y-1.5 hover:shadow-[0_24px_48px_-22px_rgba(249,115,22,0.35)]">
              <div>
                <div className="mb-4 flex items-center justify-between">
                  <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-orange-500 to-amber-500 text-white shadow-md shadow-orange-500/25">
                    <Calendar className="h-5 w-5 text-white" />
                  </div>
                  <span className="inline-flex items-center gap-1 rounded-full bg-orange-100 px-2.5 py-0.5 text-[11px] font-bold text-orange-700">
                    <BellRing className="h-3 w-3" />
                    Auto Alert
                  </span>
                </div>
                <h3 className="text-base font-extrabold text-stone-900">Contest Email Alerts</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-stone-600">
                  Never miss a Codeforces, LeetCode, or AtCoder round with timed inbox reminders.
                </p>

                <div className="mt-4 rounded-2xl border border-orange-100 bg-white p-3 shadow-sm space-y-2">
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="font-bold text-stone-700">Notify before start:</span>
                    <div className="flex gap-1">
                      {([30, 60] as const).map((m) => (
                        <button
                          key={m}
                          type="button"
                          onClick={() => setDemoLeadMins(m)}
                          className={`rounded-md px-2 py-0.5 text-[10px] font-bold transition ${
                            demoLeadMins === m
                              ? "bg-orange-600 text-white"
                              : "bg-stone-100 text-stone-600 hover:bg-orange-100"
                          }`}
                        >
                          {m === 30 ? "30m" : "1h"}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="text-[11px] font-medium text-stone-600 flex items-center gap-1.5">
                    <PlatformLogo platform="codeforces" className="h-3.5 w-3.5 shrink-0" />
                    <span>Email queued {demoLeadMins} min before</span>
                  </div>
                </div>
              </div>

              <Link
                href="/contests"
                className="mt-4 inline-flex items-center gap-1 text-xs font-bold text-orange-700 group-hover:translate-x-0.5 transition"
              >
                Set contest reminders
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {/* Card 4: AI Roadmaps & Sheets (interactive topic checklist) */}
            <div className="group flex flex-col justify-between rounded-3xl border border-violet-100/90 bg-gradient-to-b from-violet-50/75 via-white/95 to-white p-5 shadow-[0_18px_40px_-24px_rgba(139,92,246,0.3)] backdrop-blur transition duration-200 hover:-translate-y-1.5 hover:shadow-[0_24px_48px_-22px_rgba(139,92,246,0.35)]">
              <div>
                <div className="mb-4 flex items-center justify-between">
                  <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-500 to-fuchsia-500 text-white shadow-md shadow-violet-500/20">
                    <BookOpen className="h-5 w-5 text-white" />
                  </div>
                  <span className="rounded-full bg-violet-100 px-2.5 py-0.5 text-[11px] font-bold text-violet-700">
                    Gemini AI
                  </span>
                </div>
                <h3 className="text-base font-extrabold text-stone-900">AI Roadmaps &amp; Sheets</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-stone-600">
                  Open DSA sheets directly inside CodeTrack and track week-by-week weak-topic plans.
                </p>

                <div className="mt-4 rounded-2xl border border-violet-100 bg-white p-3 shadow-sm space-y-1.5">
                  {Object.entries(demoTopics).map(([topic, done]) => (
                    <button
                      key={topic}
                      type="button"
                      onClick={() =>
                        setDemoTopics((prev) => ({ ...prev, [topic]: !prev[topic] }))
                      }
                      className="flex w-full items-center gap-2 rounded-lg px-1.5 py-1 text-left text-[11px] font-semibold transition hover:bg-violet-50"
                    >
                      <span
                        className={`flex h-4 w-4 shrink-0 items-center justify-center rounded border text-[10px] ${
                          done
                            ? "border-violet-600 bg-violet-600 text-white"
                            : "border-stone-300 bg-white"
                        }`}
                      >
                        {done && <Check className="h-3 w-3" />}
                      </span>
                      <span className={done ? "line-through text-stone-400" : "text-stone-700"}>
                        {topic}
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              <Link
                href="/roadmap"
                className="mt-4 inline-flex items-center gap-1 text-xs font-bold text-violet-700 group-hover:translate-x-0.5 transition"
              >
                Build your roadmap
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
