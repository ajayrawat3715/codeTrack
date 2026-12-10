"use client";

import { useCallback, useEffect, useState } from "react";
import { Bell, Plus, Target, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import type { GoalItem, SupportedPlatform } from "@/types/api";

export function GoalsCard({ refreshSignal = 0 }: { refreshSignal?: number }) {
  const [goals, setGoals] = useState<GoalItem[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("Solve 10 problems this week");
  const [goalType, setGoalType] = useState<"problems_solved" | "rating_target" | "streak_days">(
    "problems_solved"
  );
  const [platform, setPlatform] = useState<SupportedPlatform | "">("");
  const [target, setTarget] = useState(10);
  const [period, setPeriod] = useState<"daily" | "weekly" | "monthly">("weekly");
  const [reminderEnabled, setReminderEnabled] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadGoals = useCallback(async () => {
    try {
      const list = await api.getGoals();
      setGoals(list);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load goals");
    }
  }, []);

  useEffect(() => {
    loadGoals();
  }, [loadGoals, refreshSignal]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await api.createGoal({
        title: title.trim() || "Weekly coding goal",
        goal_type: goalType,
        platform: platform || null,
        target,
        period,
        reminder_enabled: reminderEnabled,
        reminder_channel: reminderEnabled ? "email" : null,
      });
      setGoals((prev) => [created, ...prev]);
      setShowForm(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create goal");
    }
  };

  const handleDelete = async (goalId: string) => {
    const prev = goals;
    setGoals((curr) => curr.filter((g) => g.id !== goalId));
    try {
      await api.deleteGoal(goalId);
    } catch (err) {
      setGoals(prev);
      setError(err instanceof Error ? err.message : "Could not delete goal");
    }
  };

  return (
    <div className="glass-card glass-card-hover rounded-2xl p-5">
      <div className="flex items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2">
          <Target className="h-4 w-4 text-emerald-400" />
          <div>
            <h2 className="text-base font-semibold text-white">Weekly &amp; Rating Goals</h2>
            <p className="text-xs text-slate-400">
              Auto-updated from snapshots with optional email/push reminders.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => setShowForm((s) => !s)}
          className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-700"
        >
          <Plus className="h-3.5 w-3.5" />
          New Goal
        </button>
      </div>

      {showForm && (
        <form
          onSubmit={handleCreate}
          className="mb-4 rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-3"
        >
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Goal title"
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-white focus:border-indigo-500 focus:outline-none"
            />
            <div className="flex gap-2">
              <select
                value={goalType}
                onChange={(e) =>
                  setGoalType(
                    e.target.value as "problems_solved" | "rating_target" | "streak_days"
                  )
                }
                className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-white"
              >
                <option value="problems_solved">Problems solved</option>
                <option value="rating_target">Rating target</option>
                <option value="streak_days">Streak days</option>
              </select>
              <input
                type="number"
                min={1}
                value={target}
                onChange={(e) => setTarget(Math.max(1, Number(e.target.value) || 1))}
                className="w-20 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-white"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-2">
              <select
                value={period}
                onChange={(e) => setPeriod(e.target.value as "daily" | "weekly" | "monthly")}
                className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-200"
              >
                <option value="weekly">Weekly</option>
                <option value="daily">Daily</option>
                <option value="monthly">Monthly</option>
              </select>
              <select
                value={platform}
                onChange={(e) => setPlatform(e.target.value as SupportedPlatform | "")}
                className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-200"
              >
                <option value="">All platforms</option>
                <option value="codeforces">Codeforces</option>
                <option value="leetcode">LeetCode</option>
                <option value="atcoder">AtCoder</option>
                <option value="codechef">CodeChef</option>
              </select>
            </div>

            <label className="inline-flex items-center gap-1.5 text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={reminderEnabled}
                onChange={(e) => setReminderEnabled(e.target.checked)}
                className="accent-indigo-500"
              />
              <Bell className="h-3.5 w-3.5 text-amber-400" />
              Email reminder
            </label>

            <button
              type="submit"
              className="rounded-lg bg-indigo-600 px-3.5 py-1.5 font-semibold text-white hover:bg-indigo-500"
            >
              Save Goal
            </button>
          </div>
        </form>
      )}

      {error && (
        <div className="mb-3 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {error}
        </div>
      )}

      {goals.length === 0 ? (
        <p className="text-sm text-slate-500">
          No active goals yet. Click <strong>New Goal</strong> to set a weekly target.
        </p>
      ) : (
        <div className="space-y-2.5">
          {goals.map((g) => {
            const pct = Math.min(100, Math.round((g.progress / Math.max(1, g.target)) * 100));
            return (
              <div
                key={g.id}
                className="rounded-lg border border-slate-800 bg-slate-950/60 p-3 space-y-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-sm font-medium text-white">
                    <span>{g.title}</span>
                    <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] capitalize text-slate-300">
                      {g.period}
                    </span>
                    {g.reminder_enabled && (
                      <Bell className="h-3 w-3 text-amber-400" />
                    )}
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-400">
                    <span>
                      {g.progress}/{g.target}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleDelete(g.id)}
                      className="text-slate-500 hover:text-rose-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                  <div
                    className={`h-full rounded-full transition-all ${
                      g.status === "completed" ? "bg-emerald-500" : "bg-indigo-500"
                    }`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
