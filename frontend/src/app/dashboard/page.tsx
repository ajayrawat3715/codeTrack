"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Award, CheckCircle2, Flame, Layers, Map, Plus } from "lucide-react";
import { ActivityHeatmap } from "@/components/charts/ActivityHeatmap";
import { DifficultyChart } from "@/components/charts/DifficultyChart";
import { RatingGraph } from "@/components/charts/RatingGraph";
import { TopicAnalyticsCard } from "@/components/charts/TopicAnalyticsCard";
import { GoalsCard } from "@/components/dashboard/GoalsCard";
import { PlatformStatusCards } from "@/components/dashboard/PlatformStatusCards";
import { RankBanner } from "@/components/dashboard/RankBanner";
import { TaskList } from "@/components/tasks/TaskList";
import { AnimatedCounter } from "@/components/ui/AnimatedCounter";
import { Navbar } from "@/components/ui/Navbar";
import { ApiError, api, clearToken, getToken } from "@/lib/api";
import type { DashboardData, UserProfile } from "@/types/api";

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshingId, setRefreshingId] = useState<string | null>(null);
  const [taskRefreshSignal, setTaskRefreshSignal] = useState<number>(0);
  const [toast, setToast] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    try {
      let [me, dash] = await Promise.all([api.me(), api.getDashboard()]);
      const browserTz = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (me.timezone === "UTC" && browserTz && browserTz !== "UTC") {
        me = await api.updateTimezone(browserTz).catch(() => me);
      }
      setUser(me);
      setData(dash);
      setError(null);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to load dashboard";
      if (
        (err instanceof ApiError && err.status === 401) ||
        msg.toLowerCase().includes("authentication") ||
        msg.toLowerCase().includes("token") ||
        msg.toLowerCase().includes("user not found")
      ) {
        clearToken();
        router.replace("/login");
        return;
      }
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    loadDashboard();
  }, [loadDashboard, router]);

  const handleRefresh = async (accountId: string) => {
    setRefreshingId(accountId);
    setToast(null);
    try {
      const res = await api.refreshAccount(accountId);
      setToast(res.message);
      if (!res.queued) {
        await loadDashboard();
        setTaskRefreshSignal((n) => n + 1);
      } else {
        setTimeout(() => {
          loadDashboard();
          setTaskRefreshSignal((n) => n + 1);
        }, 2500);
      }
    } catch (err) {
      setToast(err instanceof Error ? err.message : "Failed to queue refresh");
    } finally {
      setRefreshingId(null);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-slate-400">
        Loading CodeTrack dashboard...
      </div>
    );
  }

  return (
    <div className="min-h-screen pb-16">
      <Navbar displayName={user?.display_name} />

      <main className="mx-auto max-w-7xl px-4 pt-8 sm:px-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4 animate-fade-up">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
              Progress <span className="gradient-text">Dashboard</span>
            </h1>
            <p className="text-sm text-slate-400 mt-0.5">
              Snapshot-powered stats across all linked platforms.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Link
              href="/roadmap"
              className="glass-card glass-card-hover inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-sm font-semibold text-slate-100"
            >
              <Map className="h-4 w-4 text-indigo-300" />
              AI Roadmap
            </Link>
            <Link
              href="/accounts"
              className="btn-neon inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-sm font-semibold text-white"
            >
              <Plus className="h-4 w-4" />
              Link Platform
            </Link>
          </div>
        </div>

        {toast && (
          <div className="animate-slide-in rounded-xl border border-indigo-400/35 bg-indigo-500/15 px-4 py-2.5 text-xs font-medium text-indigo-100">
            {toast}
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}

        {data && (
          <>
            <RankBanner
              displayName={user?.display_name}
              totalSolved={data.total_solved}
              currentStreak={data.streaks.current_streak}
              verifiedCount={data.platforms.filter((p) => p.verified).length}
              hasPlatforms={data.platforms.length > 0}
            />

            {/* Top KPI row */}
            <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 animate-fade-up" style={{ animationDelay: "0.05s" }}>
              <div className="glass-card glass-card-hover rounded-2xl p-5">
                <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                  <span>Total Problems Solved</span>
                  <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-500/15 text-emerald-300 border border-emerald-400/25">
                    <CheckCircle2 className="h-4 w-4" />
                  </span>
                </div>
                <div className="mt-2.5 text-3xl font-extrabold tracking-tight text-white">
                  <AnimatedCounter value={data.total_solved} />
                </div>
                <div className="mt-1 text-xs text-slate-400">Across linked platforms</div>
              </div>

              <div className="glass-card glass-card-hover rounded-2xl p-5">
                <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                  <span>Current Streak</span>
                  <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-amber-500/15 text-amber-300 border border-amber-400/25">
                    <Flame className={`h-4 w-4 ${data.streaks.current_streak > 0 ? "animate-flame" : ""}`} />
                  </span>
                </div>
                <div className="mt-2.5 text-3xl font-extrabold tracking-tight text-amber-300">
                  <AnimatedCounter value={data.streaks.current_streak} suffix="d" />
                </div>
                <div className="mt-1 text-xs text-slate-400">Consecutive active days</div>
              </div>

              <div className="glass-card glass-card-hover rounded-2xl p-5">
                <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                  <span>Longest Streak</span>
                  <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-fuchsia-500/15 text-fuchsia-300 border border-fuchsia-400/25">
                    <Award className="h-4 w-4" />
                  </span>
                </div>
                <div className="mt-2.5 text-3xl font-extrabold tracking-tight text-white">
                  <AnimatedCounter value={data.streaks.longest_streak} suffix="d" />
                </div>
                <div className="mt-1 text-xs text-slate-400">Last 12 months</div>
              </div>

              <div className="glass-card glass-card-hover rounded-2xl p-5">
                <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                  <span>Linked Platforms</span>
                  <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-sky-500/15 text-sky-300 border border-sky-400/25">
                    <Layers className="h-4 w-4" />
                  </span>
                </div>
                <div className="mt-2.5 text-3xl font-extrabold tracking-tight text-white">
                  <AnimatedCounter value={data.platforms.length} />
                </div>
                <div className="mt-1 text-xs text-slate-400">
                  {data.platforms.filter((p) => p.verified).length} verified
                </div>
              </div>
            </section>

            {/* Daily To-Do Checklist */}
            <TaskList refreshSignal={taskRefreshSignal} />

            {/* Platform cards with last updated & warning badge */}
            <PlatformStatusCards
              platforms={data.platforms}
              onRefresh={handleRefresh}
              refreshingId={refreshingId}
            />

            {/* Difficulty & Rating Charts */}
            <section className="grid gap-6 lg:grid-cols-2">
              <DifficultyChart data={data.difficulty_breakdown} />
              <RatingGraph series={data.rating_series} />
            </section>

            {/* 12-month heatmap */}
            <ActivityHeatmap days={data.heatmap} streaks={data.streaks} />

            {/* Phase 2: Topic strengths/weaknesses & weekly goals */}
            <section className="grid gap-6 lg:grid-cols-2">
              <TopicAnalyticsCard topics={data.topic_analytics || []} />
              <GoalsCard refreshSignal={taskRefreshSignal} />
            </section>

            {/* Recent solved problems */}
            <section className="glass-card rounded-2xl p-5 animate-fade-up">
              <h2 className="text-base font-semibold text-white mb-4">
                Recent Solved Problems
              </h2>
              {data.recent_submissions.length === 0 ? (
                <p className="text-sm text-slate-500">
                  No solved problems recorded yet. Verify a platform account to trigger your first snapshot.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-slate-800 text-xs text-slate-400">
                      <tr>
                        <th className="pb-2.5 font-medium">Platform</th>
                        <th className="pb-2.5 font-medium">Problem</th>
                        <th className="pb-2.5 font-medium">Difficulty</th>
                        <th className="pb-2.5 font-medium">Tags</th>
                        <th className="pb-2.5 font-medium">Solved</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {data.recent_submissions.map((sub) => (
                        <tr key={`${sub.platform}-${sub.problem_id}`}>
                          <td className="py-2.5 capitalize text-slate-300">{sub.platform}</td>
                          <td className="py-2.5">
                            {sub.problem_url ? (
                              <a
                                href={sub.problem_url}
                                target="_blank"
                                rel="noreferrer"
                                className="text-indigo-400 hover:underline"
                              >
                                {sub.problem_title || sub.problem_id}
                              </a>
                            ) : (
                              <span className="text-slate-200">
                                {sub.problem_title || sub.problem_id}
                              </span>
                            )}
                          </td>
                          <td className="py-2.5">
                            <span
                              className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium capitalize ${
                                sub.difficulty === "easy"
                                  ? "bg-emerald-500/15 text-emerald-300"
                                  : sub.difficulty === "medium"
                                  ? "bg-amber-500/15 text-amber-300"
                                  : sub.difficulty === "hard"
                                  ? "bg-rose-500/15 text-rose-300"
                                  : "bg-slate-700/60 text-slate-300"
                              }`}
                            >
                              {sub.difficulty}
                              {sub.platform_rating ? ` (${sub.platform_rating})` : ""}
                            </span>
                          </td>
                          <td className="py-2.5 text-xs text-slate-400">
                            {sub.tags.slice(0, 3).join(", ") || "—"}
                          </td>
                          <td className="py-2.5 text-xs text-slate-400">
                            {new Date(sub.solved_at).toLocaleDateString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
