"use client";

import { useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PlatformRatingSeries } from "@/types/api";

const PLATFORM_COLORS: Record<string, string> = {
  codeforces: "#38bdf8",
  leetcode: "#f59e0b",
  atcoder: "#22c55e",
  codechef: "#a855f7",
};

export function RatingGraph({ series }: { series: PlatformRatingSeries[] }) {
  const [selectedPlatform, setSelectedPlatform] = useState<string>(
    series[0]?.platform || "codeforces"
  );

  const activeSeries =
    series.find((s) => s.platform === selectedPlatform) || series[0];

  const chartData = (activeSeries?.history || []).map((pt) => ({
    dateLabel: new Date(pt.date).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "2-digit",
    }),
    rating: pt.rating,
    contest: pt.contest_name,
    change: pt.rating_change,
    rank: pt.rank,
  }));

  return (
    <div className="glass-card glass-card-hover rounded-2xl p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h2 className="text-base font-semibold text-white">Contest Rating Over Time</h2>
          {activeSeries && (
            <p className="text-xs text-slate-400 mt-0.5">
              Current:{" "}
              <span className="text-slate-200 font-medium">
                {activeSeries.current_rating ?? "Unrated"}
              </span>{" "}
              · Max:{" "}
              <span className="text-slate-200 font-medium">
                {activeSeries.max_rating ?? "—"}
              </span>
            </p>
          )}
        </div>

        <div className="flex items-center gap-1 rounded-xl bg-slate-950/80 p-1 border border-white/10">
          {series.map((s) => (
            <button
              key={s.platform}
              onClick={() => setSelectedPlatform(s.platform)}
              className={`rounded-lg px-3 py-1 text-xs font-medium capitalize transition-all ${
                (activeSeries?.platform || "") === s.platform
                  ? "bg-gradient-to-r from-indigo-500/30 to-cyan-500/25 text-white border border-indigo-400/30"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              {s.platform}
            </button>
          ))}
        </div>
      </div>

      {chartData.length === 0 ? (
        <div className="flex h-56 items-center justify-center rounded-lg border border-dashed border-slate-800 text-sm text-slate-500">
          No rated contest history available for this platform yet.
        </div>
      ) : (
        <div className="h-56 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 8, right: 12, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis
                dataKey="dateLabel"
                stroke="#94a3b8"
                fontSize={11}
                tickLine={false}
                minTickGap={24}
              />
              <YAxis
                stroke="#94a3b8"
                fontSize={11}
                tickLine={false}
                domain={["auto", "auto"]}
              />
              <Tooltip
                content={({ active, payload }) => {
                  if (!active || !payload?.length) return null;
                  const pt = payload[0]?.payload as
                    | {
                        contest: string;
                        dateLabel: string;
                        rating: number | null;
                        change: number;
                        rank: number | null;
                      }
                    | undefined;
                  if (!pt) return null;
                  const sign = pt.change >= 0 ? "+" : "";
                  return (
                    <div className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-100 shadow-lg">
                      <div className="font-semibold text-white">{pt.contest}</div>
                      <div className="text-slate-400">{pt.dateLabel}</div>
                      <div className="mt-1">
                        Rating: <span className="font-semibold">{pt.rating ?? "—"}</span>{" "}
                        <span
                          className={
                            pt.change >= 0 ? "text-emerald-400" : "text-rose-400"
                          }
                        >
                          ({sign}
                          {pt.change})
                        </span>
                      </div>
                      {pt.rank && <div className="text-slate-400">Rank: #{pt.rank}</div>}
                    </div>
                  );
                }}
              />
              <Line
                type="monotone"
                dataKey="rating"
                stroke={PLATFORM_COLORS[activeSeries?.platform || "codeforces"] || "#818cf8"}
                strokeWidth={2.5}
                dot={{ r: 3 }}
                activeDot={{ r: 5 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
