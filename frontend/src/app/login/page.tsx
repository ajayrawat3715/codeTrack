"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Code2, Sparkles } from "lucide-react";
import { api, setToken } from "@/lib/api";
import { AiChatbotButton } from "@/components/ui/AiChatbotButton";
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
    <main className="relative min-h-screen flex items-center justify-center px-4 py-12 overflow-hidden bg-gradient-to-br from-[#FFF9F3] via-[#FFF1E6] to-[#F3F8FF] text-stone-900">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-24 left-1/2 h-[420px] w-[520px] -translate-x-1/2 rounded-full bg-gradient-to-tr from-orange-200/60 via-amber-100/50 to-sky-200/45 blur-3xl"
      />
      <div className="fixed top-4 right-4 z-30 flex items-center gap-2">
        <AiChatbotButton variant="light" />
        <SnowToggle />
        <ThemeToggle />
      </div>
      <div className="relative w-full max-w-md animate-fade-up">
        <div
          className="absolute -inset-1 rounded-3xl bg-gradient-to-r from-orange-300/40 via-amber-200/35 to-sky-300/40 blur-xl opacity-80"
          aria-hidden="true"
        />
        <div className="relative rounded-3xl border border-white bg-white/85 p-7 shadow-[0_24px_60px_-24px_rgba(120,75,40,0.28)] backdrop-blur-xl">
          <div className="flex items-center gap-3 mb-6">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-orange-500 to-amber-500 text-white shadow-lg shadow-orange-500/25">
              <Code2 className="h-5 w-5 text-white" />
            </span>
            <div>
              <h1 className="text-lg font-black tracking-tight text-stone-900">
                <span className="text-[#E6480F]">code</span>track
              </h1>
              <p className="text-xs text-stone-500">
                {mode === "login"
                  ? "Welcome back — sign in to your stats"
                  : "Create your CodeTrack profile"}
              </p>
            </div>
          </div>

          <div className="mb-5 grid grid-cols-2 rounded-xl border border-stone-200/80 bg-stone-100/80 p-1 text-xs font-semibold">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`rounded-lg py-2 transition-all ${
                mode === "login"
                  ? "bg-white text-orange-600 shadow-sm border border-orange-200/80"
                  : "text-stone-500 hover:text-stone-800"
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
                  ? "bg-white text-orange-600 shadow-sm border border-orange-200/80"
                  : "text-stone-500 hover:text-stone-800"
              }`}
            >
              Create account
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div className="animate-pop-in">
                <label className="block text-xs font-semibold text-stone-700 mb-1">
                  Display Name
                </label>
                <input
                  type="text"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Ada Lovelace"
                  className="w-full rounded-xl border border-stone-200 bg-white px-3.5 py-2.5 text-sm text-stone-900 placeholder-stone-400 transition focus:border-orange-400 focus:outline-none focus:ring-2 focus:ring-orange-500/20"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-xl border border-stone-200 bg-white px-3.5 py-2.5 text-sm text-stone-900 placeholder-stone-400 transition focus:border-orange-400 focus:outline-none focus:ring-2 focus:ring-orange-500/20"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                Password
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 characters"
                className="w-full rounded-xl border border-stone-200 bg-white px-3.5 py-2.5 text-sm text-stone-900 placeholder-stone-400 transition focus:border-orange-400 focus:outline-none focus:ring-2 focus:ring-orange-500/20"
              />
            </div>

            {error && (
              <div className="animate-pop-in rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="btn-peach group flex w-full items-center justify-center gap-2 rounded-xl py-2.5 text-sm font-bold disabled:opacity-50"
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

          <p className="mt-5 text-center text-[11px] text-stone-500">
            Google OAuth ready via <code className="text-stone-700">POST /api/v1/auth/google</code>
          </p>
        </div>
      </div>
    </main>
  );
}
