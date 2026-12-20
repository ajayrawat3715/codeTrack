"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Code2, Sparkles } from "lucide-react";
import { api, setToken } from "@/lib/api";
import { SnowToggle } from "@/components/ui/SnowEffect";
import { ThemeToggle } from "@/components/ui/ThemeToggle";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res =
        mode === "login"
          ? await api.login(email, password)
          : await api.register(email, password, displayName || email.split("@")[0]);
      setToken(res.access_token);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center px-4 py-12 relative">
      <div className="fixed top-4 right-4 z-30 flex items-center gap-2">
        <SnowToggle />
        <ThemeToggle />
      </div>
      <div className="relative w-full max-w-md animate-fade-up">
        <div
          className="absolute -inset-1 rounded-3xl bg-gradient-to-r from-indigo-500/30 via-fuchsia-500/25 to-cyan-500/30 blur-xl opacity-70"
          aria-hidden="true"
        />
        <div className="relative glass-card rounded-2xl p-7">
          <div className="flex items-center gap-3 mb-6">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 via-fuchsia-500 to-cyan-500 text-white shadow-lg shadow-indigo-500/25">
              <Code2 className="h-5 w-5" />
            </span>
            <div>
              <h1 className="text-lg font-bold text-white">
                Code<span className="gradient-text">Track</span>
              </h1>
              <p className="text-xs text-slate-400">
                {mode === "login"
                  ? "Welcome back — sign in to your stats"
                  : "Create your CodeTrack profile"}
              </p>
            </div>
          </div>

          <div className="mb-5 grid grid-cols-2 rounded-xl border border-white/10 bg-slate-950/80 p-1 text-xs font-medium">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`rounded-lg py-2 transition-all ${
                mode === "login"
                  ? "bg-gradient-to-r from-indigo-500/30 to-fuchsia-500/25 text-white border border-indigo-400/30"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Sign in
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className={`rounded-lg py-2 transition-all ${
                mode === "register"
                  ? "bg-gradient-to-r from-indigo-500/30 to-fuchsia-500/25 text-white border border-indigo-400/30"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Create account
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div className="animate-pop-in">
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Display Name
                </label>
                <input
                  type="text"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Ada Lovelace"
                  className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 transition focus:border-indigo-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 transition focus:border-indigo-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Password
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 characters"
                className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 transition focus:border-indigo-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            {error && (
              <div className="animate-pop-in rounded-xl border border-rose-500/30 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-200">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="btn-neon group flex w-full items-center justify-center gap-2 rounded-xl py-2.5 text-sm font-semibold text-white disabled:opacity-50"
            >
              <Sparkles className="h-4 w-4" />
              {loading
                ? "Please wait..."
                : mode === "login"
                ? "Sign in"
                : "Create account"}
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </button>
          </form>

          <p className="mt-5 text-center text-[11px] text-slate-500">
            Google OAuth ready via <code className="text-slate-400">POST /api/v1/auth/google</code>
          </p>
        </div>
      </div>
    </main>
  );
}
