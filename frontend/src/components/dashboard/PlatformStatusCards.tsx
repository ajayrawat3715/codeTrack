"use client";

import { AlertTriangle, CheckCircle2, Clock, RefreshCw } from "lucide-react";
import type { PlatformStatusCard } from "@/types/api";

const PLATFORM_ACCENT: Record<string, string> = {
  codeforces: "from-sky-500/20 to-indigo-500/10 border-sky-400/20",
  leetcode: "from-amber-500/20 to-orange-500/10 border-amber-400/20",
  atcoder: "from-emerald-500/20 to-teal-500/10 border-emerald-400/20",
  codechef: "from-purple-500/20 to-fuchsia-500/10 border-purple-400/20",
};

export function PlatformStatusCards({
  platforms,
  onRefresh,
  refreshingId,
}: {
  platforms: PlatformStatusCard[];
  onRefresh: (accountId: string) => void;
  refreshingId: string | null;
}) {
  if (platforms.length === 0) {
    return (
      <div className="glass-card rounded-2xl border-dashed p-6 text-center text-sm text-slate-400">
        No platforms linked yet. Head to{" "}
        <a href="/accounts" className="text-indigo-400 underline hover:text-indigo-300">
          Accounts
        </a>{" "}
        to connect Codeforces, LeetCode, AtCoder, or CodeChef.
      </div>
    );
  }

  return (
    <div className="grid gap-4 md:grid-cols-2 animate-fade-up" style={{ animationDelay: "0.1s" }}>
      {platforms.map((p) => {
        const showWarning = p.is_stale || p.sync_status === "error" || p.sync_status === "stale";
        const accent = PLATFORM_ACCENT[p.platform] || "from-indigo-500/15 to-slate-900 border-white/10";
        return (
          <div
            key={p.account_id}
            className={`glass-card glass-card-hover rounded-2xl bg-gradient-to-br ${accent} p-5 flex flex-col justify-between gap-4`}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-base font-bold capitalize text-white">
                    {p.platform}
                  </span>
                  <span className="rounded-md bg-white/5 px-2 py-0.5 text-xs text-slate-300">
                    @{p.username}
                  </span>
                  {p.verified ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 border border-emerald-400/30 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
                      <CheckCircle2 className="h-3 w-3" />
                      Verified
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 border border-amber-400/30 px-2 py-0.5 text-[11px] font-medium text-amber-300">
                      Pending verification
                    </span>
                  )}
                </div>

                <div className="mt-3.5 flex items-baseline gap-6">
                  <div>
                    <div className="text-xs text-slate-400">Solved</div>
                    <div className="text-2xl font-extrabold text-white">{p.solved_count}</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Rating</div>
                    <div className="text-2xl font-extrabold text-sky-300">
                      {p.rating ?? "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Max Rating</div>
                    <div className="text-lg font-semibold text-slate-200">
                      {p.max_rating ?? "—"}
                    </div>
                  </div>
                </div>
              </div>

              {p.verified && (
                <button
                  onClick={() => onRefresh(p.account_id)}
                  disabled={refreshingId === p.account_id}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-100 hover:bg-white/10 active:scale-95 disabled:opacity-50 transition"
                >
                  <RefreshCw
                    className={`h-3.5 w-3.5 ${
                      refreshingId === p.account_id ? "animate-spin" : ""
                    }`}
                  />
                  Refresh
                </button>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-3 text-xs">
              <div className="flex items-center gap-1.5 text-slate-400">
                <Clock className="h-3.5 w-3.5" />
                <span>
                  Last updated:{" "}
                  {p.last_synced_at
                    ? new Date(p.last_synced_at).toLocaleString()
                    : "Never"}
                </span>
              </div>

              {showWarning && (
                <span
                  title={p.last_error || "Showing cached snapshot"}
                  className="inline-flex animate-pulse items-center gap-1 rounded-full bg-amber-500/15 border border-amber-400/35 px-2.5 py-0.5 text-[11px] font-medium text-amber-200"
                >
                  <AlertTriangle className="h-3 w-3" />
                  {p.sync_status === "error" ? "Sync failed — cached" : "Stale data"}
                </span>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
