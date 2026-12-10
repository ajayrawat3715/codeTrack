"use client";

import { useState } from "react";
import { Check, Repeat, Sparkles, Trash2 } from "lucide-react";
import type { DailyTask } from "@/types/api";

interface TaskItemProps {
  task: DailyTask;
  onToggle: (task: DailyTask) => void;
  onDelete: (task: DailyTask, scope: "instance" | "series") => void;
}

export function TaskItem({ task, onToggle, onDelete }: TaskItemProps) {
  const [confirmRecurringDelete, setConfirmRecurringDelete] = useState(false);

  const showProgress = task.target_count > 1 || task.auto_track_rule !== "manual";
  const pct = Math.min(
    100,
    Math.round((task.progress_count / Math.max(1, task.target_count)) * 100)
  );

  return (
    <div
      className={`group flex flex-col gap-2 rounded-xl border p-3.5 transition-all duration-200 ${
        task.completed
          ? "border-emerald-400/25 bg-emerald-500/10"
          : "border-white/10 bg-slate-950/55 hover:border-indigo-400/35 hover:bg-slate-900/80"
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3 min-w-0">
          <button
            type="button"
            aria-label={task.completed ? `Mark "${task.title}" incomplete` : `Mark "${task.title}" complete`}
            onClick={() => onToggle(task)}
            className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition-all duration-150 active:scale-75 ${
              task.completed
                ? "border-emerald-400 bg-gradient-to-br from-emerald-400 to-teal-500 text-slate-950 shadow-[0_0_12px_rgba(52,211,153,0.45)]"
                : "border-slate-600 bg-slate-900 hover:border-indigo-400"
            }`}
          >
            {task.completed && <Check className="h-3.5 w-3.5 stroke-[3]" />}
          </button>

          <div className="min-w-0">
            <div
              className={`text-sm font-medium leading-snug ${
                task.completed ? "line-through text-slate-400" : "text-slate-100"
              }`}
            >
              {task.title}
            </div>

            <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[11px]">
              {task.platform && (
                <span className="rounded-full bg-sky-500/10 border border-sky-500/20 px-2 py-0.5 capitalize text-sky-300">
                  {task.platform}
                </span>
              )}
              <span className="rounded-full bg-slate-800 px-2 py-0.5 capitalize text-slate-300">
                {task.category}
              </span>
              {task.is_recurring && (
                <span className="inline-flex items-center gap-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 px-2 py-0.5 text-indigo-300">
                  <Repeat className="h-3 w-3" />
                  Daily
                </span>
              )}
              {task.auto_track_rule !== "manual" && (
                <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 text-amber-300">
                  <Sparkles className="h-3 w-3" />
                  {task.auto_completed ? "Auto-completed" : "Auto-tracked"}
                </span>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {showProgress && (
            <span className="text-xs font-medium text-slate-400">
              {Math.min(task.progress_count, task.target_count)}/{task.target_count}
            </span>
          )}

          {!confirmRecurringDelete ? (
            <button
              type="button"
              aria-label={`Delete "${task.title}"`}
              onClick={() => {
                if (task.is_recurring) {
                  setConfirmRecurringDelete(true);
                } else {
                  onDelete(task, "instance");
                }
              }}
              className="rounded-md p-1.5 text-slate-500 opacity-80 hover:bg-rose-500/10 hover:text-rose-300 transition"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          ) : (
            <div className="flex items-center gap-1 text-[11px]">
              <button
                type="button"
                onClick={() => {
                  setConfirmRecurringDelete(false);
                  onDelete(task, "instance");
                }}
                className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-slate-200 hover:bg-slate-800"
              >
                Today only
              </button>
              <button
                type="button"
                onClick={() => {
                  setConfirmRecurringDelete(false);
                  onDelete(task, "series");
                }}
                className="rounded border border-rose-500/40 bg-rose-500/15 px-2 py-1 text-rose-300 hover:bg-rose-500/25"
              >
                Stop daily
              </button>
              <button
                type="button"
                onClick={() => setConfirmRecurringDelete(false)}
                className="px-1.5 py-1 text-slate-400 hover:text-white"
              >
                Cancel
              </button>
            </div>
          )}
        </div>
      </div>

      {showProgress && task.target_count > 1 && (
        <div className="ml-8 h-1.5 w-auto overflow-hidden rounded-full bg-slate-800">
          <div
            className={`h-full rounded-full transition-all duration-300 ${
              task.completed ? "bg-emerald-500" : "bg-indigo-500"
            }`}
            style={{ width: `${pct}%` }}
          />
        </div>
      )}
    </div>
  );
}
