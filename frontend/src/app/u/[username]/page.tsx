"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ActivityHeatmap } from "@/components/charts/ActivityHeatmap";
import { DifficultyChart } from "@/components/charts/DifficultyChart";
import { RatingGraph } from "@/components/charts/RatingGraph";
import { api } from "@/lib/api";
import { SnowToggle } from "@/components/ui/SnowEffect";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import type { DashboardData } from "@/types/api";

export default function PublicProfilePage() {
  const params = useParams<{ username: string }>();
  const username = params?.username || "";
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!username) return;
    api
      .getPublicProfile(username)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Profile not found"));
  }, [username]);

  if (error) {
    return (
      <main className="min-h-screen flex items-center justify-center p-6 text-slate-400">
        {error}
      </main>
    );
  }

  if (!data) {
    return (
      <main className="min-h-screen flex items-center justify-center p-6 text-slate-400">
        Loading public profile...
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-10 space-y-6">
      <div className="glass-card rounded-2xl p-6 animate-fade-up">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-white">
              @{username} <span className="gradient-text">on CodeTrack</span>
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Total solved: {data.total_solved} · Current streak: {data.streaks.current_streak}d
            </p>
          </div>
          <div className="flex items-center gap-2">
            <SnowToggle />
            <ThemeToggle />
          </div>
        </div>

        {data.student_profile && (
          <div className="mt-4 pt-4 border-t border-white/10 space-y-3">
            {data.student_profile.bio_headline && (
              <p className="text-sm text-slate-200">{data.student_profile.bio_headline}</p>
            )}
            {(data.student_profile.institution || data.student_profile.degree) && (
              <div className="text-xs text-indigo-300 font-medium">
                {[
                  data.student_profile.degree,
                  data.student_profile.branch,
                  data.student_profile.institution,
                  data.student_profile.graduation_year
                    ? `Class of ${data.student_profile.graduation_year}`
                    : null,
                ]
                  .filter(Boolean)
                  .join(" · ")}
              </div>
            )}
            {(data.student_profile.coursework.length > 0 ||
              data.student_profile.clubs.length > 0 ||
              data.student_profile.hobbies.length > 0) && (
              <div className="flex flex-wrap gap-1.5 text-[11px]">
                {data.student_profile.coursework.map((c) => (
                  <span
                    key={`cw-${c}`}
                    className="rounded-full bg-indigo-500/15 border border-indigo-400/25 px-2.5 py-0.5 text-indigo-200"
                  >
                    {c}
                  </span>
                ))}
                {data.student_profile.clubs.map((c) => (
                  <span
                    key={`cl-${c}`}
                    className="rounded-full bg-fuchsia-500/15 border border-fuchsia-400/25 px-2.5 py-0.5 text-fuchsia-200"
                  >
                    {c}
                  </span>
                ))}
                {data.student_profile.hobbies.map((h) => (
                  <span
                    key={`hb-${h}`}
                    className="rounded-full bg-cyan-500/15 border border-cyan-400/25 px-2.5 py-0.5 text-cyan-200"
                  >
                    {h}
                  </span>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <DifficultyChart data={data.difficulty_breakdown} />
        <RatingGraph series={data.rating_series} />
      </div>
      <ActivityHeatmap days={data.heatmap} streaks={data.streaks} />
    </main>
  );
}
