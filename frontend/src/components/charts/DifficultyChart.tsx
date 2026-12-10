"use client";

import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DifficultySummary } from "@/types/api";

export function DifficultyChart({ data }: { data: DifficultySummary }) {
  const chartData = [
    { name: "Easy", count: data.easy, color: "#22c55e" },
    { name: "Medium", count: data.medium, color: "#f59e0b" },
    { name: "Hard", count: data.hard, color: "#ef4444" },
  ];
  if (data.unknown > 0) {
    chartData.push({ name: "Unrated", count: data.unknown, color: "#64748b" });
  }

  return (
    <div className="glass-card glass-card-hover rounded-2xl p-5">
      <div className="flex items-start justify-between gap-2 mb-4">
        <div>
          <h2 className="text-base font-semibold text-white">Difficulty Breakdown</h2>
          <p className="text-xs text-slate-400 mt-1">{data.codeforces_mapping_note}</p>
        </div>
        <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs font-medium text-slate-300">
          {data.total} total
        </span>
      </div>

      <div className="grid grid-cols-3 gap-2.5 mb-4">
        <div className="rounded-xl bg-emerald-500/10 border border-emerald-400/25 p-3 transition hover:scale-[1.02]">
          <div className="text-xs font-medium text-emerald-300">Easy</div>
          <div className="text-xl font-extrabold text-white">{data.easy}</div>
        </div>
        <div className="rounded-xl bg-amber-500/10 border border-amber-400/25 p-3 transition hover:scale-[1.02]">
          <div className="text-xs font-medium text-amber-300">Medium</div>
          <div className="text-xl font-extrabold text-white">{data.medium}</div>
        </div>
        <div className="rounded-xl bg-rose-500/10 border border-rose-400/25 p-3 transition hover:scale-[1.02]">
          <div className="text-xs font-medium text-rose-300">Hard</div>
          <div className="text-xl font-extrabold text-white">{data.hard}</div>
        </div>
      </div>

      <div className="h-48 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
            <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} />
            <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} allowDecimals={false} />
            <Tooltip
              cursor={{ fill: "rgba(148, 163, 184, 0.08)" }}
              contentStyle={{
                backgroundColor: "#0f172a",
                border: "1px solid #334155",
                borderRadius: "8px",
                color: "#f8fafc",
              }}
            />
            <Bar dataKey="count" radius={[6, 6, 0, 0]}>
              {chartData.map((entry) => (
                <Cell key={entry.name} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
