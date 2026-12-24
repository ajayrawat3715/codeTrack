"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowRight, BrainCircuit, Sparkles } from "lucide-react";
import type { TopicStat } from "@/types/api";

type BucketKey = "all" | "strong" | "developing" | "weak";

export function TopicAnalyticsCard({ topics }: { topics: TopicStat[] }) {
  const [filter, setFilter] = useState<BucketKey>("all");
  const [selected, setSelected] = useState<TopicStat | null>(null);

  const strong = topics.filter((t) => t.strength === "strong");
  const developing = topics.filter((t) => t.strength === "developing");
  const weak = topics.filter((t) => t.strength === "weak");

  const visibleTopics =
    filter === "all"
      ? topics.slice(0, 18)
      : filter === "strong"
      ? strong
      : filter === "developing"
      ? developing
      : weak;

  return (
    <div className="glass-card glass-card-hover rounded-2xl p-5 flex flex-col justify-between">
      <div>
        <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-500/15 border border-indigo-400/25 text-indigo-300">
              <BrainCircuit className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-white">
                Topic Strengths &amp; Weaknesses
              </h2>
              <p className="text-xs text-slate-400">
                Tap any topic tag to inspect your breakdown or generate a practice roadmap.
              </p>
            </div>
          </div>

          <Link
            href="/roadmap"
            className="inline-flex items-center gap-1 rounded-full border border-indigo-400/25 bg-indigo-500/10 px-2.5 py-1 text-[11px] font-semibold text-indigo-300 transition hover:bg-indigo-500/20"
          >
            <Sparkles className="h-3 w-3" />
            AI Roadmap
            <ArrowRight className="h-3 w-3" />
          </Link>
        </div>

        {topics.length === 0 ? (
          <div className="rounded-xl border border-dashed border-white/10 p-6 text-center text-sm text-slate-400 space-y-1.5">
            <p className="font-medium text-slate-300">No tagged submissions synced yet.</p>
            <p className="text-xs text-slate-400">
              Link or refresh your Codeforces or LeetCode handle to unlock topic analytics.
            </p>
          </div>
        ) : (
          <div className="space-y-3.5">
            <div className="flex flex-wrap gap-1.5 text-xs">
              {(
                [
                  { key: "all", label: `All (${topics.length})` },
                  { key: "strong", label: `Strong (${strong.length})` },
                  { key: "developing", label: `Developing (${developing.length})` },
                  { key: "weak", label: `Needs Practice (${weak.length})` },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setFilter(tab.key)}
                  className={`rounded-full px-3 py-1 text-[11px] font-semibold transition active:scale-95 ${
                    filter === tab.key
                      ? "bg-indigo-600 text-white"
                      : "border border-white/10 bg-white/5 text-slate-300 hover:bg-white/10"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="flex flex-wrap gap-1.5">
              {visibleTopics.map((t) => {
                const badgeClass =
                  t.strength === "strong"
                    ? "border-emerald-400/25 bg-emerald-500/15 text-emerald-300"
                    : t.strength === "developing"
                    ? "border-sky-400/25 bg-sky-500/15 text-sky-300"
                    : "border-amber-400/25 bg-amber-500/15 text-amber-300";
                const isActive = selected?.tag === t.tag;
                return (
                  <button
                    key={t.tag}
                    type="button"
                    onClick={() => setSelected(isActive ? null : t)}
                    className={`rounded-full border px-2.5 py-1 text-[11px] font-medium transition hover:scale-[1.03] active:scale-95 ${badgeClass} ${
                      isActive ? "ring-2 ring-indigo-400/60" : ""
                    }`}
                  >
                    {t.tag} · {t.solved_count}
                  </button>
                );
              })}
              {visibleTopics.length === 0 && (
                <span className="text-xs text-slate-400 py-2">
                  No topics in this bucket yet.
                </span>
              )}
            </div>

            {selected && (
              <div className="rounded-xl border border-indigo-400/25 bg-indigo-500/10 p-3 text-xs flex flex-wrap items-center justify-between gap-2 animate-pop-in">
                <div className="space-y-0.5">
                  <div className="font-bold capitalize text-white">
                    {selected.tag}{" "}
                    <span className="text-[11px] font-medium text-indigo-300">
                      ({selected.strength})
                    </span>
                  </div>
                  <div className="text-slate-300">
                    {selected.solved_count} solved · Easy {selected.easy_count} · Medium{" "}
                    {selected.medium_count} · Hard {selected.hard_count}
                    {selected.avg_rating ? ` · Avg rating ${selected.avg_rating}` : ""}
                  </div>
                </div>
                <Link
                  href="/roadmap"
                  className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-indigo-500"
                >
                  Target in Roadmap
                  <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
