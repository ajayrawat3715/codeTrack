"use client";

import type { HeatmapDay, StreakSummary } from "@/types/api";

function cellColor(count: number): string {
  if (count <= 0) return "bg-slate-800/80";
  if (count <= 2) return "bg-emerald-900";
  if (count <= 5) return "bg-emerald-700";
  if (count <= 9) return "bg-emerald-500";
  return "bg-emerald-400";
}

export function ActivityHeatmap({
  days,
  streaks,
}: {
  days: HeatmapDay[];
  streaks: StreakSummary;
}) {
  // Pad leading days so columns align neatly into Sunday..Saturday weeks
  const firstDay = days[0]?.date ? new Date(days[0].date) : new Date();
  const leadingEmpty = firstDay.getUTCDay();
  const padded: (HeatmapDay | null)[] = [
    ...Array.from({ length: leadingEmpty }, () => null),
    ...days,
  ];

  const weeks: (HeatmapDay | null)[][] = [];
  for (let i = 0; i < padded.length; i += 7) {
    weeks.push(padded.slice(i, i + 7));
  }

  const totalSubmissions = days.reduce((acc, d) => acc + d.count, 0);

  return (
    <div className="glass-card rounded-2xl p-5 animate-fade-up">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h2 className="text-base font-semibold text-white">
            12-Month Activity Heatmap
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            {totalSubmissions.toLocaleString()} submissions recorded over the last 365 days
          </p>
        </div>

        <div className="flex items-center gap-3 text-xs">
          <div className="rounded-lg border border-slate-800 bg-slate-950 px-3 py-1.5">
            Current streak:{" "}
            <span className="font-semibold text-emerald-400">
              {streaks.current_streak}d
            </span>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950 px-3 py-1.5">
            Longest streak:{" "}
            <span className="font-semibold text-indigo-400">
              {streaks.longest_streak}d
            </span>
          </div>
        </div>
      </div>

      <div className="overflow-x-auto pb-2">
        <div className="inline-flex gap-1">
          {weeks.map((week, wIdx) => (
            <div key={wIdx} className="flex flex-col gap-1">
              {week.map((day, dIdx) =>
                day === null ? (
                  <div key={`empty-${wIdx}-${dIdx}`} className="h-3 w-3" />
                ) : (
                  <div
                    key={day.date}
                    title={`${day.date}: ${day.count} submission${day.count === 1 ? "" : "s"}`}
                    className={`h-3 w-3 rounded-[3px] ${cellColor(day.count)} transition-transform duration-150 hover:scale-125 hover:ring-1 hover:ring-white/80`}
                  />
                )
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="mt-2 flex items-center justify-end gap-1.5 text-[11px] text-slate-400">
        <span>Less</span>
        <span className="h-2.5 w-2.5 rounded-[2px] bg-slate-800/80" />
        <span className="h-2.5 w-2.5 rounded-[2px] bg-emerald-900" />
        <span className="h-2.5 w-2.5 rounded-[2px] bg-emerald-700" />
        <span className="h-2.5 w-2.5 rounded-[2px] bg-emerald-500" />
        <span className="h-2.5 w-2.5 rounded-[2px] bg-emerald-400" />
        <span>More</span>
      </div>
    </div>
  );
}
