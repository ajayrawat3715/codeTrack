"use client";

import { BrainCircuit } from "lucide-react";
import type { TopicStat } from "@/types/api";

export function TopicAnalyticsCard({ topics }: { topics: TopicStat[] }) {
  const strong = topics.filter((t) => t.strength === "strong");
  const developing = topics.filter((t) => t.strength === "developing");
  const weak = topics.filter((t) => t.strength === "weak");

  return (
    <div className="glass-card glass-card-hover rounded-2xl p-5">
      <div className="flex items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2">
          <BrainCircuit className="h-4 w-4 text-indigo-400" />
          <div>
            <h2 className="text-base font-semibold text-white">
              Topic Strengths &amp; Weaknesses
            </h2>
            <p className="text-xs text-slate-400">
              Aggregated from problem tags across your solved submissions.
            </p>
          </div>
        </div>
      </div>

      {topics.length === 0 ? (
        <div className="rounded-lg border border-dashed border-slate-800 p-6 text-center text-sm text-slate-500">
          No tagged submissions synced yet. Link a Codeforces handle to see topic analytics.
        </div>
      ) : (
        <div className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-3 text-xs">
            <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-3">
              <div className="font-semibold text-emerald-300 mb-1.5">
                Strong ({strong.length})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {strong.slice(0, 6).map((t) => (
                  <span
                    key={t.tag}
                    className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[11px] text-emerald-200"
                  >
                    {t.tag} · {t.solved_count}
                  </span>
                ))}
                {strong.length === 0 && (
                  <span className="text-slate-500">Keep solving to build strengths</span>
                )}
              </div>
            </div>

            <div className="rounded-lg border border-sky-500/20 bg-sky-500/5 p-3">
              <div className="font-semibold text-sky-300 mb-1.5">
                Developing ({developing.length})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {developing.slice(0, 6).map((t) => (
                  <span
                    key={t.tag}
                    className="rounded-full bg-sky-500/15 px-2 py-0.5 text-[11px] text-sky-200"
                  >
                    {t.tag} · {t.solved_count}
                  </span>
                ))}
                {developing.length === 0 && (
                  <span className="text-slate-500">None yet</span>
                )}
              </div>
            </div>

            <div className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-3">
              <div className="font-semibold text-amber-300 mb-1.5">
                Needs Practice ({weak.length})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {weak.slice(0, 6).map((t) => (
                  <span
                    key={t.tag}
                    className="rounded-full bg-amber-500/15 px-2 py-0.5 text-[11px] text-amber-200"
                  >
                    {t.tag} · {t.solved_count}
                  </span>
                ))}
                {weak.length === 0 && (
                  <span className="text-slate-500">No weak tags flagged</span>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
