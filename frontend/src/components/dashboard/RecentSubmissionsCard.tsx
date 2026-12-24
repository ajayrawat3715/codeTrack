"use client";

import { useMemo, useState } from "react";
import {
  ArrowUpRight,
  CheckCircle2,
  Filter,
  Search,
  Sparkles,
  Tag,
  X,
} from "lucide-react";
import type { RecentSubmissionItem } from "@/types/api";

const PLATFORM_STYLE: Record<string, { dot: string; badge: string; label: string }> = {
  leetcode: {
    dot: "bg-amber-400",
    badge: "bg-amber-500/15 text-amber-300 border-amber-400/25",
    label: "LeetCode",
  },
  codeforces: {
    dot: "bg-sky-400",
    badge: "bg-sky-500/15 text-sky-300 border-sky-400/25",
    label: "Codeforces",
  },
  atcoder: {
    dot: "bg-emerald-400",
    badge: "bg-emerald-500/15 text-emerald-300 border-emerald-400/25",
    label: "AtCoder",
  },
  codechef: {
    dot: "bg-purple-400",
    badge: "bg-purple-500/15 text-purple-300 border-purple-400/25",
    label: "CodeChef",
  },
};

const DIFF_STYLE: Record<string, string> = {
  easy: "bg-emerald-500/15 text-emerald-300 border border-emerald-400/25",
  medium: "bg-amber-500/15 text-amber-300 border border-amber-400/25",
  hard: "bg-rose-500/15 text-rose-300 border border-rose-400/25",
  unknown: "bg-slate-700/40 text-slate-300 border border-slate-600/30",
};

function formatRelativeDate(iso: string): { relative: string; exact: string } {
  const d = new Date(iso);
  const exact = d.toLocaleDateString(undefined, {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
  const now = new Date();
  const diffDays = Math.floor((now.getTime() - d.getTime()) / 86_400_000);
  if (diffDays <= 0) return { relative: "Today", exact };
  if (diffDays === 1) return { relative: "Yesterday", exact };
  if (diffDays < 14) return { relative: `${diffDays}d ago`, exact };
  return { relative: exact, exact };
}

export function RecentSubmissionsCard({
  submissions,
}: {
  submissions: RecentSubmissionItem[];
}) {
  const [search, setSearch] = useState("");
  const [platformFilter, setPlatformFilter] = useState<string>("all");
  const [difficultyFilter, setDifficultyFilter] = useState<string>("all");
  const [selectedTag, setSelectedTag] = useState<string | null>(null);

  const platforms = useMemo(
    () => Array.from(new Set(submissions.map((s) => s.platform))),
    [submissions]
  );

  const difficultyCounts = useMemo(() => {
    const counts: Record<string, number> = { all: submissions.length, easy: 0, medium: 0, hard: 0 };
    for (const s of submissions) {
      if (s.difficulty in counts) {
        counts[s.difficulty] += 1;
      }
    }
    return counts;
  }, [submissions]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return submissions.filter((sub) => {
      if (platformFilter !== "all" && sub.platform !== platformFilter) return false;
      if (difficultyFilter !== "all" && sub.difficulty !== difficultyFilter) return false;
      if (selectedTag && !sub.tags.some((t) => t.toLowerCase() === selectedTag.toLowerCase())) {
        return false;
      }
      if (!q) return true;
      return (
        (sub.problem_title || "").toLowerCase().includes(q) ||
        sub.problem_id.toLowerCase().includes(q) ||
        sub.tags.some((t) => t.toLowerCase().includes(q))
      );
    });
  }, [submissions, search, platformFilter, difficultyFilter, selectedTag]);

  const hasActiveFilter =
    search.trim() !== "" ||
    platformFilter !== "all" ||
    difficultyFilter !== "all" ||
    selectedTag !== null;

  const resetFilters = () => {
    setSearch("");
    setPlatformFilter("all");
    setDifficultyFilter("all");
    setSelectedTag(null);
  };

  return (
    <section className="glass-card rounded-2xl p-5 sm:p-6 animate-fade-up">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between mb-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/15 border border-indigo-400/25 text-indigo-300">
            <CheckCircle2 className="h-4 w-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-white">Recent Solved Problems</h2>
              <span className="rounded-full border border-white/10 bg-white/5 px-2.5 py-0.5 text-[11px] font-semibold text-slate-300">
                {filtered.length}
                {hasActiveFilter ? ` / ${submissions.length}` : ""}
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Click any problem to open it or click a tag to filter by topic.
            </p>
          </div>
        </div>

        {submissions.length > 0 && (
          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search problem or tag..."
              className="w-full rounded-xl border border-white/10 bg-slate-950/60 py-2 pl-8 pr-8 text-xs text-white placeholder-slate-400 transition focus:border-indigo-400/50 focus:outline-none"
            />
            {search && (
              <button
                type="button"
                onClick={() => setSearch("")}
                aria-label="Clear search"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        )}
      </div>

      {submissions.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-white/10 p-8 text-center space-y-2">
          <Sparkles className="mx-auto h-6 w-6 text-indigo-400 opacity-80" />
          <p className="text-sm font-medium text-slate-300">
            No solved problems synced yet
          </p>
          <p className="text-xs text-slate-400">
            Verify a platform account or click Refresh to pull your latest accepted submissions.
          </p>
        </div>
      ) : (
        <>
          {/* Filter bar */}
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2.5">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-400 mr-1">
                <Filter className="h-3 w-3" />
                Difficulty:
              </span>
              {(["all", "easy", "medium", "hard"] as const).map((diff) => {
                const active = difficultyFilter === diff;
                const count = difficultyCounts[diff] ?? 0;
                return (
                  <button
                    key={diff}
                    type="button"
                    onClick={() => setDifficultyFilter(diff)}
                    className={`rounded-full px-2.5 py-1 text-[11px] font-semibold capitalize transition active:scale-95 ${
                      active
                        ? "bg-indigo-600 text-white shadow-sm shadow-indigo-500/30"
                        : "border border-white/10 bg-white/5 text-slate-300 hover:bg-white/10"
                    }`}
                  >
                    {diff} ({count})
                  </button>
                );
              })}

              {platforms.length > 1 && (
                <div className="ml-1 flex flex-wrap items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setPlatformFilter("all")}
                    className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition ${
                      platformFilter === "all"
                        ? "bg-white/10 text-white border border-white/20"
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    All platforms
                  </button>
                  {platforms.map((plat) => (
                    <button
                      key={plat}
                      type="button"
                      onClick={() => setPlatformFilter(plat)}
                      className={`rounded-full px-2.5 py-1 text-[11px] font-medium capitalize transition ${
                        platformFilter === plat
                          ? "bg-white/10 text-white border border-white/20"
                          : "text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      {plat}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {selectedTag && (
              <button
                type="button"
                onClick={() => setSelectedTag(null)}
                className="inline-flex items-center gap-1.5 rounded-full border border-indigo-400/30 bg-indigo-500/15 px-2.5 py-1 text-[11px] font-medium text-indigo-300 hover:bg-indigo-500/25"
              >
                <Tag className="h-3 w-3" />
                Topic: {selectedTag}
                <X className="h-3 w-3" />
              </button>
            )}
          </div>

          {filtered.length === 0 ? (
            <div className="rounded-xl border border-dashed border-white/10 p-6 text-center text-xs text-slate-400 space-y-2">
              <p>No solved problems match the active filter.</p>
              <button
                type="button"
                onClick={resetFilters}
                className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-500"
              >
                Reset filters
              </button>
            </div>
          ) : (
            <div className="divide-y divide-white/10 rounded-xl border border-white/10 overflow-hidden">
              {filtered.map((sub, idx) => {
                const pStyle = PLATFORM_STYLE[sub.platform] || {
                  dot: "bg-indigo-400",
                  badge: "bg-indigo-500/15 text-indigo-300 border-indigo-400/25",
                  label: sub.platform,
                };
                const diffClass = DIFF_STYLE[sub.difficulty] || DIFF_STYLE.unknown;
                const { relative, exact } = formatRelativeDate(sub.solved_at);
                const visibleTags = sub.tags.slice(0, 3);
                const extraTagCount = Math.max(0, sub.tags.length - visibleTags.length);

                return (
                  <div
                    key={`${sub.platform}-${sub.problem_id}`}
                    className="group flex flex-col gap-2.5 px-4 py-3.5 transition-colors hover:bg-white/5 sm:flex-row sm:items-center sm:justify-between animate-fade-up"
                    style={{ animationDelay: `${Math.min(idx * 25, 220)}ms` }}
                  >
                    <div className="min-w-0 flex-1 space-y-1.5 sm:space-y-1">
                      <div className="flex flex-wrap items-center gap-2.5">
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${pStyle.badge}`}
                        >
                          <span className={`h-1.5 w-1.5 rounded-full ${pStyle.dot}`} />
                          {pStyle.label}
                        </span>

                        {sub.problem_url ? (
                          <a
                            href={sub.problem_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-sm font-semibold text-white transition group-hover:text-indigo-400 truncate max-w-full"
                          >
                            <span className="truncate">{sub.problem_title || sub.problem_id}</span>
                            <ArrowUpRight className="h-3.5 w-3.5 shrink-0 opacity-60 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:opacity-100" />
                          </a>
                        ) : (
                          <span className="text-sm font-semibold text-slate-200 truncate">
                            {sub.problem_title || sub.problem_id}
                          </span>
                        )}
                      </div>

                      {sub.tags.length > 0 && (
                        <div className="flex flex-wrap items-center gap-1.5">
                          {visibleTags.map((tag) => {
                            const isSelected =
                              selectedTag?.toLowerCase() === tag.toLowerCase();
                            return (
                              <button
                                key={tag}
                                type="button"
                                onClick={() => setSelectedTag(isSelected ? null : tag)}
                                className={`rounded-md px-2 py-0.5 text-[11px] font-medium transition ${
                                  isSelected
                                    ? "bg-indigo-600 text-white"
                                    : "border border-white/10 bg-white/5 text-slate-300 hover:border-indigo-400/40 hover:text-indigo-300"
                                }`}
                              >
                                {tag}
                              </button>
                            );
                          })}
                          {extraTagCount > 0 && (
                            <span className="text-[11px] text-slate-400">
                              +{extraTagCount}
                            </span>
                          )}
                        </div>
                      )}
                    </div>

                    <div className="flex shrink-0 items-center justify-between gap-3 sm:justify-end">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${diffClass}`}
                      >
                        {sub.difficulty === "unknown" ? "Unrated" : sub.difficulty}
                        {sub.platform_rating ? ` · ${sub.platform_rating}` : ""}
                      </span>

                      <div className="text-right min-w-[72px]" title={exact}>
                        <div className="text-xs font-medium text-slate-200">{relative}</div>
                        {relative !== exact && (
                          <div className="text-[10px] text-slate-400">{exact}</div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}
    </section>
  );
}
