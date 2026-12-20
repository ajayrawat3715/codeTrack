"use client";

import Link from "next/link";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Code2,
  Flame,
  ShieldCheck,
  Sparkles,
  Zap,
} from "lucide-react";
import { getToken } from "@/lib/api";
import { SnowToggle } from "@/components/ui/SnowEffect";
import { ThemeToggle } from "@/components/ui/ThemeToggle";

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    if (getToken()) {
      router.replace("/dashboard");
    }
  }, [router]);

  return (
    <main className="min-h-screen flex flex-col items-center justify-center px-4 py-16 relative">
      <div className="fixed top-4 right-4 z-30 flex items-center gap-2">
        <SnowToggle />
        <ThemeToggle />
      </div>
      <div className="max-w-4xl text-center animate-fade-up">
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
          <strong className="text-purple-300">CodeChef</strong> progress into one kinetic dashboard — daily snapshots, rating graphs, topic insights, and upcoming contests.
        </p>

        <div className="mt-9 flex flex-wrap items-center justify-center gap-3.5">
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

        <div className="mt-16 grid gap-4 text-left sm:grid-cols-3">
          <div className="glass-card glass-card-hover rounded-2xl p-5 animate-fade-up" style={{ animationDelay: "0.08s" }}>
            <div className="mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500/15 border border-emerald-400/25 text-emerald-300">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <h2 className="text-sm font-semibold text-white">Zero Passwords Needed</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Verify ownership with a generated bio code. Only public competitive programming data is ever read.
            </p>
          </div>
          <div className="glass-card glass-card-hover rounded-2xl p-5 animate-fade-up" style={{ animationDelay: "0.16s" }}>
            <div className="mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-sky-500/15 border border-sky-400/25 text-sky-300">
              <BarChart3 className="h-5 w-5" />
            </div>
            <h2 className="text-sm font-semibold text-white">Snapshotted &amp; Fast</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Background workers sync daily with rate limits and graceful fallbacks so your dashboard loads instantly.
            </p>
          </div>
          <div className="glass-card glass-card-hover rounded-2xl p-5 animate-fade-up" style={{ animationDelay: "0.24s" }}>
            <div className="mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500/15 border border-amber-400/25 text-amber-300">
              <Flame className="h-5 w-5" />
            </div>
            <h2 className="text-sm font-semibold text-white">Smart Daily To-Do</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Set daily coding goals that auto-complete when your synced submissions land, building your streak.
            </p>
          </div>
        </div>
      </div>
    </main>
  );
}
