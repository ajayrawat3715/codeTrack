"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  Check,
  Clock,
  Hammer,
  Loader2,
  Map,
  Sparkles,
  Target,
  Trash2,
} from "lucide-react";
import { ConfettiBurst } from "@/components/ui/ConfettiBurst";
import { Navbar } from "@/components/ui/Navbar";
import { api, clearToken, getToken, isAuthError } from "@/lib/api";
import type { RoadmapLevel, UserProfile, UserRoadmap } from "@/types/api";

const FIELD_SUGGESTIONS = [
  "DSA & Competitive Programming",
  "System Design",
  "Full-Stack Web Development",
  "Machine Learning",
];

const LEVEL_OPTIONS: { value: RoadmapLevel; label: string }[] = [
  { value: "beginner", label: "Beginner" },
  { value: "intermediate", label: "Intermediate" },
  { value: "advanced", label: "Advanced" },
];

export default function RoadmapPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [roadmaps, setRoadmaps] = useState<UserRoadmap[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);

  const [field, setField] = useState("DSA & Competitive Programming");
  const [level, setLevel] = useState<RoadmapLevel>("intermediate");
  const [hoursPerWeek, setHoursPerWeek] = useState<number>(10);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [confettiKey, setConfettiKey] = useState(0);

  const loadAll = useCallback(async () => {
    try {
      const [me, list] = await Promise.all([api.me(), api.getRoadmaps()]);
      setUser(me);
      setRoadmaps(list);
      if (list.length > 0) {
        setActiveId((curr) => (curr && list.some((r) => r.id === curr) ? curr : list[0].id));
      }
      setError(null);
    } catch (err) {
      if (isAuthError(err)) {
        clearToken();
        router.replace("/login");
        return;
      }
      setError(err instanceof Error ? err.message : "Failed to load saved roadmaps");
    } finally {
      setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    loadAll();
  }, [loadAll, router]);

  const activeRoadmap = useMemo(
    () => roadmaps.find((r) => r.id === activeId) || roadmaps[0] || null,
    [roadmaps, activeId]
  );

  const totalWeeks = useMemo(
    () => (activeRoadmap ? activeRoadmap.stages.reduce((acc, s) => acc + s.weeks, 0) : 0),
    [activeRoadmap]
  );

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmedField = field.trim();
    if (!trimmedField) {
      setError("Please enter a field or topic to learn.");
      return;
    }
    setGenerating(true);
    setError(null);
    setToast(null);
    try {
      const created = await api.generateRoadmap({
        field: trimmedField,
        level,
        hours_per_week: Math.max(1, Math.min(80, Number(hoursPerWeek) || 10)),
      });
      setRoadmaps((prev) => [created, ...prev.filter((r) => r.id !== created.id)]);
      setActiveId(created.id);
      setToast(
        created.generation_source === "cache"
          ? `Loaded cached roadmap for "${created.field}".`
          : `Generated your personalized "${created.field}" roadmap!`
      );
    } catch (err) {
      if (isAuthError(err)) {
        clearToken();
        router.replace("/login");
        return;
      }
      setError(err instanceof Error ? err.message : "Could not generate roadmap");
    } finally {
      setGenerating(false);
    }
  };

  const handleToggleTopic = async (stageIndex: number, topicIndex: number) => {
    if (!activeRoadmap) return;
    const key = `${stageIndex}:${topicIndex}`;
    const wasCompleted = activeRoadmap.completed_topic_keys.includes(key);
    const nextCompleted = !wasCompleted;
    const prevRoadmaps = roadmaps;

    const nextKeys = nextCompleted
      ? Array.from(new Set([...activeRoadmap.completed_topic_keys, key]))
      : activeRoadmap.completed_topic_keys.filter((k) => k !== key);
    const nextCount = nextKeys.length;
    const nextPct =
      activeRoadmap.total_topics > 0
        ? Math.round((nextCount / activeRoadmap.total_topics) * 100)
        : 0;

    setRoadmaps((curr) =>
      curr.map((r) =>
        r.id === activeRoadmap.id
          ? {
              ...r,
              completed_topic_keys: nextKeys,
              completed_count: nextCount,
              progress_pct: nextPct,
            }
          : r
      )
    );
    if (nextCompleted) {
      setConfettiKey((k) => k + 1);
    }

    try {
      const updated = await api.toggleRoadmapTopic(
        activeRoadmap.id,
        stageIndex,
        topicIndex,
        nextCompleted
      );
      setRoadmaps((curr) => curr.map((r) => (r.id === updated.id ? updated : r)));
    } catch (err) {
      setRoadmaps(prevRoadmaps);
      setError(err instanceof Error ? err.message : "Could not save topic progress");
    }
  };

  const handleDelete = async (roadmapId: string) => {
    const prev = roadmaps;
    const remaining = roadmaps.filter((r) => r.id !== roadmapId);
    setRoadmaps(remaining);
    if (activeId === roadmapId) {
      setActiveId(remaining[0]?.id ?? null);
    }
    try {
      await api.deleteRoadmap(roadmapId);
    } catch (err) {
      setRoadmaps(prev);
      setError(err instanceof Error ? err.message : "Could not delete roadmap");
    }
  };

  return (
    <div className="min-h-screen pb-16">
      <ConfettiBurst triggerKey={confettiKey} />
      <Navbar displayName={user?.display_name} />

      <main className="mx-auto max-w-6xl px-4 pt-6 sm:pt-8 sm:px-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3 animate-fade-up">
          <div>
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-400 hover:text-white mb-1.5"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Dashboard
            </Link>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white flex items-center gap-2.5">
              <Map className="h-6 w-6 text-indigo-400" />
              Learning <span className="gradient-text">Roadmap Generator</span>
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Build a stage-by-stage learning plan tailored to your schedule — and for DSA or Competitive Programming, automatically tuned to your Codeforces &amp; LeetCode weak topics.
            </p>
          </div>
        </div>

        {/* Generator Form */}
        <form
          onSubmit={handleGenerate}
          className="glass-card rounded-2xl p-4 sm:p-6 space-y-4 animate-fade-up"
        >
          <div className="grid gap-4 md:grid-cols-12">
            <div className="md:col-span-5">
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Field or Topic
              </label>
              <input
                type="text"
                required
                minLength={2}
                maxLength={160}
                value={field}
                onChange={(e) => setField(e.target.value)}
                placeholder="e.g. DSA & Competitive Programming, System Design, Rust..."
                className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            <div className="md:col-span-4">
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Experience Level
              </label>
              <div className="grid grid-cols-3 rounded-xl border border-white/10 bg-slate-950/80 p-1 text-xs font-medium">
                {LEVEL_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => setLevel(opt.value)}
                    className={`rounded-lg py-2 transition-all ${
                      level === opt.value
                        ? "bg-gradient-to-r from-indigo-500/30 to-fuchsia-500/25 text-white border border-indigo-400/30"
                        : "text-slate-400 hover:text-white"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="md:col-span-3">
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Hours / week
              </label>
              <div className="flex gap-2">
                <input
                  type="number"
                  required
                  min={1}
                  max={80}
                  value={hoursPerWeek}
                  onChange={(e) => setHoursPerWeek(Number(e.target.value))}
                  className="w-24 rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={generating}
                  className="btn-neon flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
                >
                  {generating ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Generating...
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" />
                      Generate
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span className="text-slate-400">Try:</span>
            {FIELD_SUGGESTIONS.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => setField(suggestion)}
                className="rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-slate-200 hover:border-indigo-400/40 hover:bg-indigo-500/15 transition"
              >
                {suggestion}
              </button>
            ))}
          </div>
        </form>

        {toast && (
          <div className="animate-slide-in rounded-xl border border-emerald-400/35 bg-emerald-500/15 px-4 py-2.5 text-xs font-medium text-emerald-200">
            {toast}
          </div>
        )}
        {error && (
          <div className="animate-pop-in rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        )}

        {generating && (
          <div className="glass-card rounded-2xl p-8 flex flex-col items-center justify-center gap-3 text-center animate-fade-up">
            <Loader2 className="h-7 w-7 animate-spin text-indigo-400" />
            <div className="text-sm font-semibold text-white">
              Crafting your personalized {field} roadmap...
            </div>
            <p className="text-xs text-slate-400">
              Ordering prerequisite to advanced stages with weekly pacing and practical projects.
            </p>
          </div>
        )}

        {loading ? (
          <p className="text-sm text-slate-400">Loading your roadmaps...</p>
        ) : !activeRoadmap && !generating ? (
          <div className="glass-card rounded-2xl border-dashed p-10 text-center text-sm text-slate-400">
            No roadmaps generated yet. Enter any field, choose your level and weekly hours above to create your first timeline.
          </div>
        ) : (
          activeRoadmap && (
            <div className="grid gap-6 lg:grid-cols-12">
              {/* Saved Roadmaps Switcher */}
              {roadmaps.length > 0 && (
                <aside className="lg:col-span-4 space-y-2.5">
                  <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 px-1">
                    Saved Roadmaps ({roadmaps.length})
                  </div>
                  {roadmaps.map((rm) => {
                    const selected = rm.id === activeRoadmap.id;
                    return (
                      <div
                        key={rm.id}
                        onClick={() => setActiveId(rm.id)}
                        className={`glass-card rounded-2xl p-4 cursor-pointer transition-all ${
                          selected
                            ? "border-indigo-400/50 bg-indigo-500/10 shadow-[0_0_20px_rgba(99,102,241,0.18)]"
                            : "hover:border-white/20"
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <div className="truncate text-sm font-semibold text-white">
                              {rm.field}
                            </div>
                            <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-400 capitalize">
                              <span>{rm.level}</span>
                              <span>·</span>
                              <span>{rm.hours_per_week} hrs/wk</span>
                              {rm.used_cp_stats && (
                                <span className="rounded-full bg-indigo-500/20 px-2 py-0.5 text-[10px] text-indigo-300">
                                  CF/LC Tuned
                                </span>
                              )}
                            </div>
                          </div>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleDelete(rm.id);
                            }}
                            aria-label={`Delete ${rm.field} roadmap`}
                            className="rounded-lg p-1 text-slate-500 hover:bg-rose-500/15 hover:text-rose-300"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>

                        <div className="mt-3">
                          <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                            <span>
                              {rm.completed_count}/{rm.total_topics} topics
                            </span>
                            <span>{rm.progress_pct}%</span>
                          </div>
                          <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                            <div
                              className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-fuchsia-500 to-emerald-400 transition-all duration-300"
                              style={{ width: `${rm.progress_pct}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </aside>
              )}

              {/* Active Vertical Timeline */}
              <section className="lg:col-span-8 space-y-5">
                <div className="glass-card rounded-2xl p-5 space-y-4 animate-fade-up">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h2 className="text-xl font-bold text-white">{activeRoadmap.field}</h2>
                      <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-400 capitalize">
                        <span className="rounded-full border border-white/10 bg-white/5 px-2.5 py-0.5 text-slate-200">
                          {activeRoadmap.level}
                        </span>
                        <span className="inline-flex items-center gap-1">
                          <Clock className="h-3.5 w-3.5 text-sky-400" />
                          {activeRoadmap.hours_per_week} hrs/week · {totalWeeks} weeks total
                        </span>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-2xl font-extrabold text-white">
                        {activeRoadmap.progress_pct}%
                      </div>
                      <div className="text-[11px] text-slate-400">
                        {activeRoadmap.completed_count} of {activeRoadmap.total_topics} topics done
                      </div>
                    </div>
                  </div>

                  {/* Overall Progress Bar */}
                  <div className="h-3 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-fuchsia-500 to-emerald-400 transition-all duration-500"
                      style={{ width: `${activeRoadmap.progress_pct}%` }}
                    />
                  </div>

                  {activeRoadmap.used_cp_stats && activeRoadmap.targeted_topics.length > 0 && (
                    <div className="rounded-xl border border-indigo-400/25 bg-indigo-500/10 p-3 space-y-1.5">
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-indigo-200">
                        <Target className="h-3.5 w-3.5 text-indigo-300" />
                        Targeting your Codeforces &amp; LeetCode weak topics
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {activeRoadmap.targeted_topics.map((tag) => (
                          <span
                            key={tag}
                            className="rounded-full border border-indigo-400/25 bg-indigo-500/15 px-2.5 py-0.5 text-[11px] capitalize text-indigo-200"
                          >
                            {tag}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {/* Vertical Timeline Stages */}
                <div className="relative pl-6 sm:pl-8 space-y-5">
                  <div
                    className="absolute left-2.5 sm:left-3.5 top-3 bottom-3 w-0.5 bg-gradient-to-b from-indigo-500 via-fuchsia-500 to-emerald-400 opacity-50"
                    aria-hidden="true"
                  />

                  {activeRoadmap.stages.map((stage, stageIdx) => {
                    const stageDoneCount = stage.topics.filter((_, topicIdx) =>
                      activeRoadmap.completed_topic_keys.includes(`${stageIdx}:${topicIdx}`)
                    ).length;
                    const stageCompleted =
                      stage.topics.length > 0 && stageDoneCount === stage.topics.length;

                    return (
                      <div key={`${stage.title}-${stageIdx}`} className="relative animate-fade-up">
                        <div
                          className={`absolute -left-6 sm:-left-8 top-5 flex h-6 w-6 sm:h-7 sm:w-7 items-center justify-center rounded-full border text-xs font-bold shadow ${
                            stageCompleted
                              ? "border-emerald-400 bg-emerald-500 text-slate-950"
                              : "border-indigo-400 bg-slate-950 text-indigo-300"
                          }`}
                        >
                          {stageCompleted ? (
                            <Check className="h-3.5 w-3.5 stroke-[3]" />
                          ) : (
                            stageIdx + 1
                          )}
                        </div>

                        <div className="glass-card rounded-2xl p-4 sm:p-5 space-y-4">
                          <div className="flex flex-wrap items-start justify-between gap-2">
                            <div>
                              <div className="text-[11px] font-semibold uppercase tracking-wider text-indigo-300">
                                Stage {stageIdx + 1} · {stageDoneCount}/{stage.topics.length} completed
                              </div>
                              <h3 className="text-base sm:text-lg font-bold text-white mt-0.5">
                                {stage.title}
                              </h3>
                            </div>
                            <span className="inline-flex items-center gap-1 rounded-full border border-sky-400/25 bg-sky-500/15 px-3 py-1 text-xs font-semibold text-sky-300">
                              <Clock className="h-3 w-3" />
                              {stage.weeks} {stage.weeks === 1 ? "week" : "weeks"}
                            </span>
                          </div>

                          <ul className="space-y-2">
                            {stage.topics.map((topic, topicIdx) => {
                              const checked = activeRoadmap.completed_topic_keys.includes(
                                `${stageIdx}:${topicIdx}`
                              );
                              return (
                                <li key={`${stageIdx}-${topicIdx}`}>
                                  <button
                                    type="button"
                                    role="checkbox"
                                    aria-checked={checked}
                                    onClick={() => handleToggleTopic(stageIdx, topicIdx)}
                                    className={`w-full text-left flex items-center gap-3 rounded-xl border px-3 py-2.5 cursor-pointer transition ${
                                      checked
                                        ? "border-emerald-400/25 bg-emerald-500/10"
                                        : "border-white/10 bg-slate-950/60 hover:border-indigo-400/35"
                                    }`}
                                  >
                                    <span
                                      className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition active:scale-75 ${
                                        checked
                                          ? "border-emerald-400 bg-gradient-to-br from-emerald-400 to-teal-500 text-slate-950"
                                          : "border-slate-600 bg-slate-900"
                                      }`}
                                    >
                                      {checked && <Check className="h-3.5 w-3.5 stroke-[3]" />}
                                    </span>
                                    <span
                                      className={`text-sm select-none ${
                                        checked ? "line-through text-slate-400" : "text-slate-100"
                                      }`}
                                    >
                                      {topic}
                                    </span>
                                  </button>
                                </li>
                              );
                            })}
                          </ul>

                          <div className="rounded-xl border border-amber-400/20 bg-amber-500/10 p-3 flex items-start gap-2.5">
                            <Hammer className="h-4 w-4 shrink-0 text-amber-300 mt-0.5" />
                            <div>
                              <div className="text-[11px] font-semibold uppercase tracking-wider text-amber-300">
                                Practical Project
                              </div>
                              <div className="text-xs sm:text-sm text-slate-200 mt-0.5">
                                {stage.project}
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </section>
            </div>
          )
        )}
      </main>
    </div>
  );
}
