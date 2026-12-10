"use client";

import Link from "next/link";
import { ArrowRight, Rocket, Sparkles, Trophy, Zap } from "lucide-react";

const RANKS = [
  { minXp: 0, level: 1, title: "Code Rookie", badge: "🌱", color: "from-slate-400 to-sky-400" },
  { minXp: 150, level: 2, title: "Algo Grinder", badge: "⚡", color: "from-sky-400 to-indigo-400" },
  { minXp: 500, level: 3, title: "Locked In", badge: "🔥", color: "from-indigo-400 to-fuchsia-400" },
  { minXp: 1500, level: 4, title: "Streak Demon", badge: "🚀", color: "from-fuchsia-400 to-amber-400" },
  { minXp: 4000, level: 5, title: "CP Legend", badge: "👑", color: "from-amber-300 to-emerald-400" },
];

export function RankBanner({
  displayName,
  totalSolved,
  currentStreak,
  verifiedCount,
  hasPlatforms,
}: {
  displayName?: string;
  totalSolved: number;
  currentStreak: number;
  verifiedCount: number;
  hasPlatforms: boolean;
}) {
  const xp = totalSolved * 10 + currentStreak * 25 + verifiedCount * 50;
  let currentRank = RANKS[0];
  let nextRank = RANKS[1];
  for (let i = 0; i < RANKS.length; i++) {
    if (xp >= RANKS[i].minXp) {
      currentRank = RANKS[i];
      nextRank = RANKS[Math.min(i + 1, RANKS.length - 1)];
    }
  }

  const isMax = currentRank.level === RANKS[RANKS.length - 1].level;
  const span = Math.max(1, nextRank.minXp - currentRank.minXp);
  const progressPct = isMax
    ? 100
    : Math.min(100, Math.round(((xp - currentRank.minXp) / span) * 100));

  return (
    <div className="space-y-4 animate-fade-up">
      {/* Gamer Level / XP Banner */}
      <div className="glass-card rounded-2xl p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border border-indigo-400/20">
        <div className="flex items-center gap-3.5">
          <div className="animate-pulse-ring flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500/25 via-fuchsia-500/25 to-cyan-500/25 border border-indigo-400/30 text-2xl">
            {currentRank.badge}
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-sm font-bold text-white">
                {displayName ? `Hey ${displayName.split(" ")[0]}` : "Your Rank"}
              </span>
              <span
                className={`inline-flex items-center gap-1 rounded-full bg-gradient-to-r ${currentRank.color} px-2.5 py-0.5 text-[11px] font-bold text-slate-950`}
              >
                <Trophy className="h-3 w-3" />
                Lv.{currentRank.level} {currentRank.title}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              {xp.toLocaleString()} XP earned{" "}
              {!isMax && (
                <span>
                  · {(nextRank.minXp - xp).toLocaleString()} XP to{" "}
                  <strong className="text-slate-200">{nextRank.title}</strong>
                </span>
              )}
            </p>
          </div>
        </div>

        <div className="w-full sm:w-64">
          <div className="flex items-center justify-between text-[11px] text-slate-400 mb-1.5">
            <span className="inline-flex items-center gap-1 text-indigo-300 font-medium">
              <Zap className="h-3 w-3" />
              XP Progress
            </span>
            <span>{progressPct}%</span>
          </div>
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800/90">
            <div
              className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-fuchsia-500 to-cyan-400 transition-all duration-700"
              style={{ width: `${progressPct}%` }}
            />
          </div>
        </div>
      </div>

      {/* Friendly 3-step onboarding card when no accounts are linked */}
      {!hasPlatforms && (
        <div className="glass-card rounded-2xl border border-fuchsia-400/25 bg-gradient-to-r from-indigo-500/10 via-fuchsia-500/10 to-cyan-500/10 p-5 flex flex-col md:flex-row md:items-center justify-between gap-4 animate-pop-in">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-fuchsia-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-fuchsia-300">
              <Rocket className="h-3.5 w-3.5" />
              Quick Start (takes ~30 seconds)
            </div>
            <h2 className="text-base font-bold text-white">
              Unlock your live rating graphs &amp; streak tracker
            </h2>
            <p className="text-xs text-slate-300">
              1. Pick Codeforces, LeetCode, AtCoder, or CodeChef → 2. Paste your verification code in your bio → 3. Click Verify!
            </p>
          </div>
          <Link
            href="/accounts"
            className="btn-neon group inline-flex shrink-0 items-center gap-2 rounded-xl px-5 py-2.5 text-xs font-semibold text-white"
          >
            <Sparkles className="h-4 w-4" />
            Connect First Account
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
          </Link>
        </div>
      )}
    </div>
  );
}
