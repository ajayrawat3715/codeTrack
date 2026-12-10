"use client";

import { useCallback, useEffect, useState } from "react";
import { CheckSquare, ChevronLeft, ChevronRight, Flame, Plus, Sparkles, Zap } from "lucide-react";
import { AddTaskModal } from "@/components/tasks/AddTaskModal";
import { TaskItem } from "@/components/tasks/TaskItem";
import { ConfettiBurst } from "@/components/ui/ConfettiBurst";
import { api } from "@/lib/api";
import type { CreateTaskPayload, DailyTask, TaskTemplate } from "@/types/api";

const QUICK_CHIPS = [
  { preset_key: "daily_leetcode", label: "⚡ Daily LeetCode" },
  { preset_key: "solve_n_codeforces", label: "🔥 2 Codeforces", target_count: 2 },
  { preset_key: "upsolve_contest", label: "🧠 Upsolve 1" },
];

export function TaskList({
  refreshSignal = 0,
  enableDatePicker = false,
}: {
  refreshSignal?: number;
  enableDatePicker?: boolean;
}) {
  const [tasks, setTasks] = useState<DailyTask[]>([]);
  const [presets, setPresets] = useState<TaskTemplate[]>([]);
  const [selectedDate, setSelectedDate] = useState<string | undefined>(undefined);
  const [taskDate, setTaskDate] = useState<string>("");
  const [timezone, setTimezone] = useState<string>("UTC");
  const [dailyStreak, setDailyStreak] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [celebrationMsg, setCelebrationMsg] = useState<string | null>(null);
  const [confettiKey, setConfettiKey] = useState<number>(0);
  const [modalOpen, setModalOpen] = useState<boolean>(false);

  const loadTasks = useCallback(async () => {
    try {
      const [taskRes, tmplRes] = await Promise.all([
        api.getTasks(selectedDate),
        api.getTaskTemplates(),
      ]);
      setTasks(taskRes.tasks);
      setTaskDate(taskRes.date);
      setTimezone(taskRes.timezone);
      setDailyStreak(taskRes.daily_streak);
      setPresets(tmplRes);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load daily tasks");
    } finally {
      setLoading(false);
    }
  }, [selectedDate]);

  useEffect(() => {
    loadTasks();
  }, [loadTasks, refreshSignal]);

  const shiftDate = (days: number) => {
    const base = taskDate || new Date().toISOString().slice(0, 10);
    const d = new Date(`${base}T00:00:00Z`);
    d.setUTCDate(d.getUTCDate() + days);
    setSelectedDate(d.toISOString().slice(0, 10));
  };

  const completedCount = tasks.filter((t) => t.completed).length;
  const totalCount = tasks.length;
  const progressPct = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;

  const handleToggle = async (task: DailyTask) => {
    const nextCompleted = !task.completed;
    const prevTasks = tasks;
    const prevStreak = dailyStreak;

    // Optimistic update
    const updatedTasks = tasks.map((t) => {
      if (t.id !== task.id) return t;
      return {
        ...t,
        completed: nextCompleted,
        auto_completed: false,
        progress_count: nextCompleted
          ? Math.max(t.progress_count, t.target_count)
          : Math.min(t.progress_count, Math.max(0, t.target_count - 1)),
      };
    });
    setTasks(updatedTasks);
    setError(null);

    if (nextCompleted) {
      setConfettiKey((k) => k + 1);
      const allDoneNow = updatedTasks.length > 0 && updatedTasks.every((t) => t.completed);
      setCelebrationMsg(
        allDoneNow
          ? "W! All daily tasks crushed — streak secured 🔥"
          : "Nice! +1 task done ✨"
      );
      setTimeout(() => setCelebrationMsg(null), 3200);
    }

    try {
      const saved = await api.updateTask(task.id, { completed: nextCompleted });
      setTasks((curr) => curr.map((t) => (t.id === saved.id ? saved : t)));
      const latest = await api.getTasks(selectedDate);
      setDailyStreak(latest.daily_streak);
    } catch (err) {
      setTasks(prevTasks);
      setDailyStreak(prevStreak);
      setError(err instanceof Error ? err.message : "Could not update task");
    }
  };

  const handleCreate = async (payload: CreateTaskPayload) => {
    const tempId = `optimistic-${Date.now()}`;
    const optimisticTitle =
      payload.title ||
      presets.find((p) => p.preset_key === payload.preset_key)?.title ||
      "New task";

    const optimisticTask: DailyTask = {
      id: tempId,
      template_id: null,
      task_date: taskDate || new Date().toISOString().slice(0, 10),
      title: optimisticTitle,
      category: payload.category || "custom",
      platform: payload.platform || null,
      auto_track_rule: payload.auto_track_rule || "manual",
      target_count: payload.target_count || 1,
      progress_count: 0,
      is_recurring: Boolean(payload.is_recurring),
      completed: false,
      completed_at: null,
      auto_completed: false,
      created_at: new Date().toISOString(),
    };

    const prevTasks = tasks;
    setTasks((curr) => [...curr, optimisticTask]);
    setError(null);

    try {
      const payloadWithDate =
        selectedDate && !payload.task_date
          ? { ...payload, task_date: selectedDate }
          : payload;
      const created = await api.createTask(payloadWithDate);
      setTasks((curr) => curr.map((t) => (t.id === tempId ? created : t)));
      const latest = await api.getTasks(selectedDate);
      setTasks(latest.tasks);
      setDailyStreak(latest.daily_streak);
    } catch (err) {
      setTasks(prevTasks);
      throw err;
    }
  };

  const handleDelete = async (task: DailyTask, scope: "instance" | "series") => {
    const prevTasks = tasks;
    setTasks((curr) => curr.filter((t) => t.id !== task.id));
    setError(null);

    try {
      await api.deleteTask(task.id, scope);
      const latest = await api.getTasks(selectedDate);
      setDailyStreak(latest.daily_streak);
    } catch (err) {
      setTasks(prevTasks);
      setError(err instanceof Error ? err.message : "Could not delete task");
    }
  };

  return (
    <section className="glass-card rounded-2xl p-5 animate-fade-up">
      <ConfettiBurst triggerKey={confettiKey} />

      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500/15 text-indigo-400 border border-indigo-500/25">
            <CheckSquare className="h-4 w-4" />
          </span>
          <div>
            <h2 className="text-base font-semibold text-white">Daily To-Do</h2>
            <p className="text-xs text-slate-400">
              {taskDate ? `${taskDate} · ${timezone}` : "Today's study & problem checklist"}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {enableDatePicker && taskDate && (
            <div className="inline-flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-950 p-1 text-xs">
              <button
                type="button"
                aria-label="Previous day"
                onClick={() => shiftDate(-1)}
                className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <ChevronLeft className="h-3.5 w-3.5" />
              </button>
              <input
                type="date"
                value={taskDate}
                onChange={(e) => setSelectedDate(e.target.value || undefined)}
                className="bg-transparent px-1 text-xs text-slate-200 focus:outline-none"
              />
              <button
                type="button"
                aria-label="Next day"
                onClick={() => shiftDate(1)}
                className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <ChevronRight className="h-3.5 w-3.5" />
              </button>
              {selectedDate && (
                <button
                  type="button"
                  onClick={() => setSelectedDate(undefined)}
                  className="rounded px-2 py-0.5 text-[11px] text-indigo-400 hover:bg-slate-800"
                >
                  Today
                </button>
              )}
            </div>
          )}

          <div className="inline-flex items-center gap-1.5 rounded-xl border border-amber-400/25 bg-amber-500/10 px-3 py-1.5 text-xs">
            <Flame className={`h-3.5 w-3.5 text-amber-400 ${dailyStreak > 0 ? "animate-flame" : ""}`} />
            <span className="text-slate-200">Daily streak:</span>
            <span className="font-bold text-amber-300">{dailyStreak}d</span>
          </div>

          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="btn-neon inline-flex items-center gap-1.5 rounded-xl px-4 py-1.5 text-xs font-semibold text-white"
          >
            <Plus className="h-3.5 w-3.5" />
            Add task
          </button>
        </div>
      </div>

      {/* Progress bar (done/total) */}
      <div className="mb-4 rounded-xl border border-white/10 bg-slate-950/60 p-3.5">
        <div className="flex items-center justify-between text-xs mb-2">
          <span className="text-slate-200 font-semibold">
            {completedCount}/{totalCount} completed
          </span>
          <span className="font-semibold text-indigo-300">{progressPct}%</span>
        </div>
        <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800/90">
          <div
            className={`h-full rounded-full transition-all duration-500 ease-out ${
              progressPct === 100 && totalCount > 0
                ? "bg-gradient-to-r from-emerald-400 to-teal-400 shadow-[0_0_12px_rgba(52,211,153,0.6)]"
                : "bg-gradient-to-r from-indigo-500 via-fuchsia-500 to-cyan-400"
            }`}
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </div>

      {celebrationMsg && (
        <div className="mb-3 animate-slide-in flex items-center gap-2 rounded-xl border border-emerald-400/35 bg-emerald-500/15 px-3.5 py-2 text-xs font-semibold text-emerald-200">
          <Sparkles className="h-3.5 w-3.5 text-emerald-300" />
          {celebrationMsg}
        </div>
      )}

      {error && (
        <div className="mb-3 animate-pop-in rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {error}
        </div>
      )}

      {/* 1-tap quick-add chips */}
      <div className="mb-3.5 flex flex-wrap items-center gap-1.5">
        <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-400 mr-1">
          <Zap className="h-3 w-3 text-indigo-400" />
          Quick add:
        </span>
        {QUICK_CHIPS.map((chip) => (
          <button
            key={chip.preset_key}
            type="button"
            onClick={() =>
              handleCreate({
                preset_key: chip.preset_key,
                target_count: chip.target_count,
              }).catch((err) =>
                setError(err instanceof Error ? err.message : "Could not add task")
              )
            }
            className="rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-[11px] font-medium text-slate-200 hover:border-indigo-400/40 hover:bg-indigo-500/15 active:scale-95 transition"
          >
            {chip.label}
          </button>
        ))}
      </div>

      {loading ? (
        <p className="text-sm text-slate-500 py-4 text-center">Loading today&apos;s tasks...</p>
      ) : tasks.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-800 p-6 text-center text-sm text-slate-400">
          No tasks for today yet. Click{" "}
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="text-indigo-400 underline hover:text-indigo-300"
          >
            + Add task
          </button>{" "}
          to pick a preset or create a custom goal.
        </div>
      ) : (
        <div className="space-y-2.5">
          {tasks.map((task) => (
            <TaskItem
              key={task.id}
              task={task}
              onToggle={handleToggle}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}

      <AddTaskModal
        open={modalOpen}
        presets={presets}
        onClose={() => setModalOpen(false)}
        onSubmit={handleCreate}
      />
    </section>
  );
}
