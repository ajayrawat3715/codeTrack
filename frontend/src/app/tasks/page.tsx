"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { TaskList } from "@/components/tasks/TaskList";
import { Navbar } from "@/components/ui/Navbar";
import { api, clearToken, getToken } from "@/lib/api";
import type { UserProfile } from "@/types/api";

export default function TasksPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }

    api
      .me()
      .then(async (me) => {
        const browserTz = Intl.DateTimeFormat().resolvedOptions().timeZone;
        if (me.timezone === "UTC" && browserTz && browserTz !== "UTC") {
          me = await api.updateTimezone(browserTz).catch(() => me);
        }
        setUser(me);
      })
      .catch(() => {
        clearToken();
        router.replace("/login");
      })
      .finally(() => setLoading(false));
  }, [router]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-slate-400">
        Loading Daily To-Do...
      </div>
    );
  }

  return (
    <div className="min-h-screen pb-16">
      <Navbar displayName={user?.display_name} />

      <main className="mx-auto max-w-4xl px-4 pt-8 sm:px-6 space-y-6">
        <div className="animate-fade-up">
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
            Daily <span className="gradient-text">To-Do</span>
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Plan daily practice, track recurring habits, and auto-complete goals when Codeforces, LeetCode, AtCoder, or CodeChef syncs.
          </p>
        </div>

        <TaskList enableDatePicker />
      </main>
    </div>
  );
}
