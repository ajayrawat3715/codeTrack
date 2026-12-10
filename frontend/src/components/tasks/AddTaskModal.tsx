"use client";

import { useEffect, useState } from "react";
import { Repeat, Sparkles, X } from "lucide-react";
import type { CreateTaskPayload, TaskTemplate } from "@/types/api";

interface AddTaskModalProps {
  open: boolean;
  presets: TaskTemplate[];
  onClose: () => void;
  onSubmit: (payload: CreateTaskPayload) => Promise<void>;
}

export function AddTaskModal({ open, presets, onClose, onSubmit }: AddTaskModalProps) {
  const [tab, setTab] = useState<"preset" | "custom">("preset");
  const [selectedPresetKey, setSelectedPresetKey] = useState<string>(
    presets[0]?.preset_key || "daily_leetcode"
  );
  const [cfTargetCount, setCfTargetCount] = useState<number>(2);
  const [customTitle, setCustomTitle] = useState("");
  const [customCategory, setCustomCategory] = useState<
    "solve" | "upsolve" | "revise" | "editorial" | "contest" | "custom"
  >("custom");
  const [customTarget, setCustomTarget] = useState<number>(1);
  const [isRecurring, setIsRecurring] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setError(null);
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  useEffect(() => {
    if (presets.length > 0 && !presets.some((p) => p.preset_key === selectedPresetKey)) {
      setSelectedPresetKey(presets[0].preset_key || "");
    }
  }, [presets, selectedPresetKey]);

  if (!open) return null;

  const systemPresets = presets.filter((p) => p.is_system_preset);
  const activePreset = systemPresets.find((p) => p.preset_key === selectedPresetKey);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (tab === "preset") {
        if (!activePreset) {
          throw new Error("Select a preset option.");
        }
        await onSubmit({
          preset_key: activePreset.preset_key || undefined,
          template_id: activePreset.preset_key ? undefined : activePreset.id,
          target_count:
            activePreset.preset_key === "solve_n_codeforces"
              ? cfTargetCount
              : activePreset.target_count,
          is_recurring: isRecurring,
        });
      } else {
        const trimmed = customTitle.trim();
        if (!trimmed) {
          throw new Error("Please enter a task title.");
        }
        await onSubmit({
          title: trimmed,
          category: customCategory,
          target_count: customTarget,
          is_recurring: isRecurring,
        });
      }
      setCustomTitle("");
      setIsRecurring(false);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create task");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="glass-card animate-pop-in w-full max-w-lg rounded-2xl p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-lg font-semibold text-white">Add Daily Task</h3>
            <p className="text-xs text-slate-400">
              Pick a preset or write your own coding goal for today.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mb-4 grid grid-cols-2 rounded-lg border border-slate-800 bg-slate-950 p-1 text-xs font-medium">
          <button
            type="button"
            onClick={() => {
              setTab("preset");
              setError(null);
            }}
            className={`rounded-md py-1.5 transition ${
              tab === "preset" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Preset Options
          </button>
          <button
            type="button"
            onClick={() => {
              setTab("custom");
              setError(null);
            }}
            className={`rounded-md py-1.5 transition ${
              tab === "custom" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Custom Task
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {tab === "preset" ? (
            <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
              {systemPresets.map((preset) => {
                const selected = preset.preset_key === selectedPresetKey;
                return (
                  <button
                    key={preset.id}
                    type="button"
                    onClick={() => setSelectedPresetKey(preset.preset_key || "")}
                    className={`w-full rounded-xl border p-3 text-left transition ${
                      selected
                        ? "border-indigo-500 bg-indigo-500/10"
                        : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-medium text-white">{preset.title}</span>
                      {preset.auto_track_rule !== "manual" && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] font-medium text-amber-300">
                          <Sparkles className="h-2.5 w-2.5" />
                          Auto-tracked
                        </span>
                      )}
                    </div>
                    {preset.description && (
                      <p className="mt-1 text-xs text-slate-400">{preset.description}</p>
                    )}
                  </button>
                );
              })}

              {selectedPresetKey === "solve_n_codeforces" && (
                <div className="rounded-xl border border-slate-800 bg-slate-950 p-3 flex items-center justify-between">
                  <label className="text-xs font-medium text-slate-300">
                    Number of Codeforces problems (N)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={50}
                    value={cfTargetCount}
                    onChange={(e) => setCfTargetCount(Math.max(1, Number(e.target.value) || 1))}
                    className="w-20 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-sm text-white focus:border-indigo-500 focus:outline-none"
                  />
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Task Title
                </label>
                <input
                  type="text"
                  required
                  maxLength={200}
                  value={customTitle}
                  onChange={(e) => setCustomTitle(e.target.value)}
                  placeholder="e.g. Solve 2 DP problems on CSES"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Category
                  </label>
                  <select
                    value={customCategory}
                    onChange={(e) =>
                      setCustomCategory(
                        e.target.value as
                          | "solve"
                          | "upsolve"
                          | "revise"
                          | "editorial"
                          | "contest"
                          | "custom"
                      )
                    }
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
                  >
                    <option value="custom">Custom</option>
                    <option value="solve">Solve</option>
                    <option value="upsolve">Upsolve</option>
                    <option value="revise">Revise Topic</option>
                    <option value="editorial">Read Editorial</option>
                    <option value="contest">Contest</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Target Count
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={100}
                    value={customTarget}
                    onChange={(e) => setCustomTarget(Math.max(1, Number(e.target.value) || 1))}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
                  />
                </div>
              </div>
            </div>
          )}

          {/* One-time vs recurring daily toggle */}
          <label className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 px-3.5 py-2.5 cursor-pointer">
            <div className="flex items-center gap-2">
              <Repeat className="h-4 w-4 text-indigo-400" />
              <div>
                <div className="text-xs font-medium text-white">Repeat every day</div>
                <div className="text-[11px] text-slate-400">
                  Auto-created at midnight in your timezone
                </div>
              </div>
            </div>
            <input
              type="checkbox"
              checked={isRecurring}
              onChange={(e) => setIsRecurring(e.target.checked)}
              className="h-4 w-4 accent-indigo-500"
            />
          </label>

          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
              {error}
            </div>
          )}

          <div className="flex justify-end gap-2 pt-1">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-700 px-4 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {submitting ? "Adding..." : "Add Task"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
