"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Calendar, ExternalLink, Plus, RefreshCw } from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { ApiError, api, clearToken, getToken } from "@/lib/api";
import type { UpcomingContest, UserProfile } from "@/types/api";

const PLATFORM_BADGE: Record<string, string> = {
  codeforces: "bg-sky-500/15 border-sky-400/30 text-sky-300",
  leetcode: "bg-amber-500/15 border-amber-400/30 text-amber-300",
  atcoder: "bg-emerald-500/15 border-emerald-400/30 text-emerald-300",
  codechef: "bg-purple-500/15 border-purple-400/30 text-purple-300",
};

function formatCountdown(isoStart: string): string {
  const diffMs = new Date(isoStart).getTime() - Date.now();
  if (diffMs <= 0) return "Live / Starting";
  const mins = Math.floor(diffMs / 60000);
  const hrs = Math.floor(mins / 60);
  const days = Math.floor(hrs / 24);
  if (days > 0) return `In ${days}d ${hrs % 24}h`;
  if (hrs > 0) return `In ${hrs}h ${mins % 60}m`;
  return `In ${mins}m`;
}

function formatDuration(seconds: number): string {
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  if (hrs > 0 && mins > 0) return `${hrs}h ${mins}m`;
  if (hrs > 0) return `${hrs}h`;
  return `${mins}m`;
}

export default function ContestsPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [contests, setContests] = useState<UpcomingContest[]>([]);
  const [platformFilter, setPlatformFilter] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [me, list] = await Promise.all([
        api.me(),
        api.getUpcomingContests(platformFilter || undefined),
      ]);
      setUser(me);
      setContests(list);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      if (
        (err instanceof ApiError && err.status === 401) ||
        msg.toLowerCase().includes("authentication") ||
        msg.toLowerCase().includes("token") ||
        msg.toLowerCase().includes("user not found")
      ) {
        clearToken();
        router.replace("/login");
      }
    } finally {
      setLoading(false);
    }
  }, [platformFilter, router]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    loadData();
  }, [loadData, router]);

  const handleRefresh = async () => {
    setRefreshing(true);
    setToast(null);
    try {
      const res = await api.refreshUpcomingContests();
      setToast(`Synced ${res.synced} upcoming contests.`);
      await loadData();
    } catch (err) {
      setToast(err instanceof Error ? err.message : "Could not refresh contests");
    } finally {
      setRefreshing(false);
    }
  };

  const handleAddToTodo = async (contest: UpcomingContest) => {
    setToast(null);
    try {
      const taskDate = new Date(contest.start_time).toISOString().slice(0, 10);
      await api.createTask({
        title: `Join ${contest.name}`,
        category: "contest",
        task_date: taskDate,
      });
      setToast(`Added "${contest.name}" to your To-Do list for ${taskDate}.`);
    } catch (err) {
      setToast(err instanceof Error ? err.message : "Could not add contest task");
    }
  };

  return (
    <div className="min-h-screen pb-16">
      <Navbar displayName={user?.display_name} />

      <main className="mx-auto max-w-5xl px-4 pt-8 sm:px-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4 animate-fade-up">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white flex items-center gap-2.5">
              <Calendar className="h-6 w-6 text-indigo-400" />
              Upcoming <span className="gradient-text">Contests</span>
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Unified contest calendar across Codeforces, LeetCode, AtCoder, and CodeChef.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <select
              value={platformFilter}
              onChange={(e) => setPlatformFilter(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
            >
              <option value="">All Platforms</option>
              <option value="codeforces">Codeforces</option>
              <option value="leetcode">LeetCode</option>
              <option value="atcoder">AtCoder</option>
              <option value="codechef">CodeChef</option>
            </select>

            <button
              type="button"
              onClick={handleRefresh}
              disabled={refreshing}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-700 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </div>

        {toast && (
          <div className="rounded-lg border border-indigo-500/30 bg-indigo-500/10 px-4 py-2.5 text-xs text-indigo-200">
            {toast}
          </div>
        )}

        {loading ? (
          <p className="text-sm text-slate-400">Loading upcoming contests...</p>
        ) : contests.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-800 p-8 text-center text-sm text-slate-400">
            No upcoming contests cached for this filter. Click <strong>Refresh</strong> to fetch the latest schedule.
          </div>
        ) : (
          <div className="space-y-3 animate-fade-up">
            {contests.map((c) => (
              <div
                key={c.id}
                className="glass-card glass-card-hover rounded-2xl p-4 flex flex-wrap items-center justify-between gap-4"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium capitalize ${
                        PLATFORM_BADGE[c.platform] ||
                        "bg-indigo-500/15 border-indigo-400/30 text-indigo-300"
                      }`}
                    >
                      {c.platform}
                    </span>
                    <span className="rounded-full border border-white/10 bg-white/5 px-2.5 py-0.5 text-[11px] font-medium text-slate-300">
                      {formatCountdown(c.start_time)}
                    </span>
                    <a
                      href={c.url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-sm font-semibold text-white hover:text-indigo-300 inline-flex items-center gap-1"
                    >
                      {c.name}
                      <ExternalLink className="h-3.5 w-3.5 text-slate-400" />
                    </a>
                  </div>
                  <div className="mt-1.5 text-xs text-slate-400">
                    Starts: {new Date(c.start_time).toLocaleString()} · Duration:{" "}
                    {formatDuration(c.duration_seconds)}
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => handleAddToTodo(c)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3.5 py-1.5 text-xs font-medium text-slate-100 hover:bg-indigo-500/20 hover:border-indigo-400/40 active:scale-95 transition"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add to Daily To-Do
                </button>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
