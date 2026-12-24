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
  Code2,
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
    accent: string;
    handle: string;
    solved: number;
    streak: number;
    ratingLabel: string;
    ratingValue: string;
    easy: number;
    medium: number;
    hard: number;
    recent: { title: string; diff: "Easy" | "Medium" | "Hard"; tag: string }[];
  }
> = {
  unified: {
    label: "All Unified",
    accent: "from-indigo-500 via-fuchsia-500 to-cyan-500",
    handle: "4 platforms synced",
    solved: 742,
    streak: 19,
    ratingLabel: "Peak Rating",
    ratingValue: "1,846",
    easy: 310,
    medium: 342,
    hard: 90,
    recent: [
      { title: "Set Matrix Zeroes", diff: "Medium", tag: "Matrix" },
      { title: "Merge Intervals", diff: "Medium", tag: "Sorting" },
      { title: "Shortest Path in Grid", diff: "Hard", tag: "BFS / Graph" },
    ],
  },
  leetcode: {
    label: "LeetCode",
    accent: "from-amber-400 to-orange-500",
    handle: "@ajay_codes",
    solved: 499,
    streak: 19,
    ratingLabel: "Contest Rating",
    ratingValue: "1,712",
    easy: 248,
    medium: 233,
    hard: 18,
    recent: [
      { title: "Generate Parentheses", diff: "Medium", tag: "Backtracking" },
      { title: "Task Scheduler", diff: "Medium", tag: "Greedy · Heap" },
      { title: "Min Cost to Connect Points", diff: "Medium", tag: "MST · Graph" },
    ],
  },
  codeforces: {
    label: "Codeforces",
    accent: "from-sky-400 to-indigo-500",
    handle: "@cf_grinder",
    solved: 186,
    streak: 11,
    ratingLabel: "CF Rating",
    ratingValue: "1,548",
    easy: 44,
    medium: 92,
    hard: 50,
    recent: [
      { title: "1950D · Binary Cut", diff: "Medium", tag: "DP · Strings" },
      { title: "1945C · Left and Right Houses", diff: "Easy", tag: "Prefix Sums" },
      { title: "1932E · Final Countdown", diff: "Hard", tag: "Math" },
    ],
  },
  atcoder: {
    label: "AtCoder",
    accent: "from-emerald-400 to-teal-500",
    handle: "@abc_solver",
    solved: 57,
    streak: 6,
    ratingLabel: "AC Rating",
    ratingValue: "1,120",
    easy: 18,
    medium: 17,
    hard: 22,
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

  useEffect(() => {
    if (getToken()) {
      router.replace("/dashboard");
    }
  }, [router]);

  const preview = PREVIEW_DATA[activeTab];
  const totalBreakdown = Math.max(1, preview.easy + preview.medium + preview.hard);

  return (
    <main className="min-h-screen flex flex-col items-center px-4 py-14 sm:py-16 relative">
      <div className="fixed top-4 right-4 z-30 flex items-center gap-2">
        <SnowToggle />
        <ThemeToggle />
      </div>

      <div className="w-full max-w-5xl text-center animate-fade-up">
        {/* Floating live preview pills */}
        <div className="mb-6 flex flex-wrap items-center justify-center gap-2.5 text-xs font-medium">
          <span className="animate-float-slow inline-flex items-center gap-1.5 rounded-full border border-amber-400/25 bg-amber-500/10 px-3 py-1 text-amber-300">
            <Flame className="h-3.5 w-3.5" />
            Streak Sync
          </span>
          <span
            className="animate-float-slow inline-flex items-center gap-1.5 rounded-full border border-indigo-400/25 bg-indigo-500/10 px-3 py-1 text-indigo-300"
            style={{ animationDelay: "0.8s" }}
          >
            <Zap className="h-3.5 w-3.5" />
            4 Platforms Unified
          </span>
          <span
            className="animate-float-slow inline-flex items-center gap-1.5 rounded-full border border-emerald-400/25 bg-emerald-500/10 px-3 py-1 text-emerald-300"
            style={{ animationDelay: "1.6s" }}
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            Auto-Tracked Daily To-Do
          </span>
          <span
            className="animate-float-slow inline-flex items-center gap-1.5 rounded-full border border-fuchsia-400/25 bg-fuchsia-500/10 px-3 py-1 text-fuchsia-300"
            style={{ animationDelay: "2.2s" }}
          >
            <Map className="h-3.5 w-3.5" />
            AI Study Roadmaps
          </span>
        </div>

        <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 via-fuchsia-500 to-cyan-500 text-white shadow-xl shadow-indigo-500/30 transition-transform duration-300 hover:scale-110 hover:rotate-3">
          <Code2 className="h-8 w-8" />
        </div>

        <h1 className="text-4xl font-extrabold tracking-tight text-white sm:text-6xl leading-tight">
          Track Every Grind.{" "}
          <span className="gradient-text block sm:inline">Flex Every Streak.</span>
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-base sm:text-lg text-slate-300/90">
          Aggregate your <strong className="text-sky-300">Codeforces</strong>,{" "}
          <strong className="text-amber-300">LeetCode</strong>,{" "}
          <strong className="text-emerald-300">AtCoder</strong>, and{" "}
          <strong className="text-purple-300">CodeChef</strong> progress into one kinetic dashboard — daily snapshots, rating graphs, topic analytics, DSA sheets, and AI roadmaps.
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-3.5">
          <Link
            href="/login"
            className="btn-neon group inline-flex items-center gap-2 rounded-xl px-6 py-3 text-sm font-semibold text-white"
          >
            <Sparkles className="h-4 w-4" />
            Get Started Free
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
          </Link>
          <Link
            href="/dashboard"
            className="glass-card glass-card-hover inline-flex items-center gap-2 rounded-xl px-6 py-3 text-sm font-semibold text-slate-100"
          >
            Open Dashboard
          </Link>
        </div>

        {/* Interactive Live Dashboard Sandbox Preview */}
        <section className="mt-12 glass-card rounded-3xl p-5 sm:p-6 text-left border border-indigo-400/20 animate-fade-up">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-white/10 pb-4 mb-5">
            <div>
              <div className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-indigo-300">
                <Sparkles className="h-3.5 w-3.5" />
                Interactive Preview
              </div>
              <h2 className="text-base sm:text-lg font-bold text-white mt-0.5">
                Switch platforms to preview your CodeTrack workspace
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
                    className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition active:scale-95 ${
                      active
                        ? "btn-neon text-white"
                        : "border border-white/10 bg-white/5 text-slate-300 hover:bg-white/10"
                    }`}
                  >
                    {PREVIEW_DATA[tab].label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-12">
            {/* Left metrics & difficulty bar */}
            <div className="lg:col-span-7 space-y-4">
              <div className="grid grid-cols-3 gap-3">
                <div className="rounded-2xl border border-white/10 bg-white/5 p-3.5 transition hover:border-indigo-400/35">
                  <div className="text-[11px] text-slate-400">Solved</div>
                  <div className="mt-1 text-2xl font-extrabold text-white">{preview.solved}</div>
                  <div className="text-[11px] text-indigo-300 truncate">{preview.handle}</div>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/5 p-3.5 transition hover:border-amber-400/35">
                  <div className="text-[11px] text-slate-400">Streak</div>
                  <div className="mt-1 text-2xl font-extrabold text-amber-300 flex items-center gap-1">
                    {preview.streak}d
                    <Flame className="h-4 w-4 animate-flame" />
                  </div>
                  <div className="text-[11px] text-slate-400">Daily auto-sync</div>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/5 p-3.5 transition hover:border-sky-400/35">
                  <div className="text-[11px] text-slate-400">{preview.ratingLabel}</div>
                  <div className="mt-1 text-2xl font-extrabold text-sky-300 flex items-center gap-1">
                    {preview.ratingValue}
                    <TrendingUp className="h-4 w-4" />
                  </div>
                  <div className="text-[11px] text-slate-400">Snapshot history</div>
                </div>
              </div>

              {/* Difficulty split bar */}
              <div className="rounded-2xl border border-white/10 bg-white/5 p-4 space-y-2.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-white">Difficulty Breakdown</span>
                  <div className="flex items-center gap-3 text-[11px]">
                    <span className="text-emerald-300 font-medium">Easy {preview.easy}</span>
                    <span className="text-amber-300 font-medium">Medium {preview.medium}</span>
                    <span className="text-rose-300 font-medium">Hard {preview.hard}</span>
                  </div>
                </div>
                <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-slate-800/80 gap-0.5">
                  <div
                    className="h-full bg-emerald-500 transition-all duration-500"
                    style={{ width: `${(preview.easy / totalBreakdown) * 100}%` }}
                  />
                  <div
                    className="h-full bg-amber-500 transition-all duration-500"
                    style={{ width: `${(preview.medium / totalBreakdown) * 100}%` }}
                  />
                  <div
                    className="h-full bg-rose-500 transition-all duration-500"
                    style={{ width: `${(preview.hard / totalBreakdown) * 100}%` }}
                  />
                </div>
              </div>

              {/* Interactive Mini Heatmap */}
              <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
                <div className="flex items-center justify-between text-xs mb-2.5">
                  <span className="font-semibold text-white">Activity Pulse (Hover cells)</span>
                  <span className="text-[11px] text-slate-400">
                    {hoveredHeatIdx !== null
                      ? `${MINI_HEATMAP[hoveredHeatIdx]} solves on day ${hoveredHeatIdx + 1}`
                      : "Last 40 days preview"}
                  </span>
                </div>
                <div className="grid grid-cols-10 gap-1.5">
                  {MINI_HEATMAP.map((level, idx) => {
                    const cls =
                      level === 0
                        ? "bg-slate-800/70"
                        : level === 1
                        ? "bg-emerald-500/30"
                        : level === 2
                        ? "bg-emerald-500/55"
                        : level === 3
                        ? "bg-emerald-400/80"
                        : "bg-emerald-400";
                    return (
                      <div
                        key={idx}
                        onMouseEnter={() => setHoveredHeatIdx(idx)}
                        onMouseLeave={() => setHoveredHeatIdx(null)}
                        className={`h-4 rounded transition-transform duration-150 hover:scale-125 cursor-pointer ${cls}`}
                      />
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Right recent problems + quick jump */}
            <div className="lg:col-span-5 flex flex-col justify-between gap-4 rounded-2xl border border-white/10 bg-white/5 p-4">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-semibold text-white">Tagged Recent Solves</span>
                  <span className="rounded-full bg-indigo-500/15 px-2 py-0.5 text-[10px] font-semibold text-indigo-300">
                    Live Synced
                  </span>
                </div>
                <div className="space-y-2">
                  {preview.recent.map((item) => (
                    <div
                      key={item.title}
                      className="flex items-center justify-between gap-2 rounded-xl border border-white/10 bg-slate-950/50 px-3 py-2.5 text-xs transition hover:border-indigo-400/35"
                    >
                      <div className="min-w-0">
                        <div className="font-semibold text-white truncate">{item.title}</div>
                        <div className="text-[11px] text-slate-400">{item.tag}</div>
                      </div>
                      <span
                        className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          item.diff === "Easy"
                            ? "bg-emerald-500/15 text-emerald-300"
                            : item.diff === "Medium"
                            ? "bg-amber-500/15 text-amber-300"
                            : "bg-rose-500/15 text-rose-300"
                        }`}
                      >
                        {item.diff}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-indigo-400/20 bg-indigo-500/10 p-3 flex items-center justify-between gap-3">
                <div className="text-xs">
                  <div className="font-semibold text-white">Ready in ~30 seconds</div>
                  <div className="text-[11px] text-slate-300">Link handle → paste bio code → sync</div>
                </div>
                <Link
                  href="/login"
                  className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-500"
                >
                  Start Now
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* Feature & 3-Step Flow Cards */}
        <div className="mt-10 grid gap-4 text-left sm:grid-cols-2 lg:grid-cols-4">
          <div className="glass-card glass-card-hover rounded-2xl p-5 animate-fade-up" style={{ animationDelay: "0.06s" }}>
            <div className="mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500/15 border border-emerald-400/25 text-emerald-300">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <h2 className="text-sm font-semibold text-white">Zero Passwords Needed</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Verify ownership with a generated bio code. Only public competitive programming data is ever read.
            </p>
          </div>
          <div className="glass-card glass-card-hover rounded-2xl p-5 animate-fade-up" style={{ animationDelay: "0.12s" }}>
            <div className="mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-sky-500/15 border border-sky-400/25 text-sky-300">
              <BarChart3 className="h-5 w-5" />
            </div>
            <h2 className="text-sm font-semibold text-white">Snapshotted &amp; Fast</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Cached daily snapshots, difficulty normalization, rating curves, and graceful stale-data fallbacks.
            </p>
          </div>
          <div className="glass-card glass-card-hover rounded-2xl p-5 animate-fade-up" style={{ animationDelay: "0.18s" }}>
            <div className="mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500/15 border border-amber-400/25 text-amber-300">
              <Calendar className="h-5 w-5" />
            </div>
            <h2 className="text-sm font-semibold text-white">Contests &amp; DSA Sheets</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Track upcoming contests and open curated DSA sheets directly inside CodeTrack with problem checkoffs.
            </p>
          </div>
          <div className="glass-card glass-card-hover rounded-2xl p-5 animate-fade-up" style={{ animationDelay: "0.24s" }}>
            <div className="mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-fuchsia-500/15 border border-fuchsia-400/25 text-fuchsia-300">
              <BookOpen className="h-5 w-5" />
            </div>
            <h2 className="text-sm font-semibold text-white">AI Study Roadmap</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Generate tailored week-by-week learning timelines targeting your weak DSA topics and weekly hours.
            </p>
          </div>
        </div>
      </div>
    </main>
  );
}
