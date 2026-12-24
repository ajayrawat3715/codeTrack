"use client";

import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";

type Theme = "dark" | "light";

const STORAGE_KEY = "codetrack_theme";
const THEME_EVENT = "codetrack-theme-change";

function applyTheme(theme: Theme) {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  root.dataset.theme = theme;
  root.classList.toggle("dark", theme === "dark");
  root.style.colorScheme = theme;
}

export function ThemeToggle({ className = "" }: { className?: string }) {
  const [theme, setTheme] = useState<Theme>("dark");
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    const stored =
      typeof window !== "undefined" ? window.localStorage.getItem(STORAGE_KEY) : null;
    const docTheme = document.documentElement.dataset.theme;
    const initial: Theme =
      stored === "light" || docTheme === "light" ? "light" : "dark";
    setTheme(initial);
    applyTheme(initial);
    setMounted(true);

    const onSync = (e: Event) => {
      const next = (e as CustomEvent<Theme>).detail;
      if (next === "light" || next === "dark") {
        setTheme(next);
      }
    };
    window.addEventListener(THEME_EVENT, onSync);
    return () => window.removeEventListener(THEME_EVENT, onSync);
  }, []);

  const toggle = () => {
    const next: Theme = theme === "dark" ? "light" : "dark";
    setTheme(next);
    applyTheme(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(STORAGE_KEY, next);
      window.dispatchEvent(new CustomEvent<Theme>(THEME_EVENT, { detail: next }));
    }
  };

  const isLight = mounted && theme === "light";

  return (
    <button
      type="button"
      role="switch"
      aria-checked={isLight}
      aria-label={`Switch to ${isLight ? "dark" : "light"} mode`}
      title={`Switch to ${isLight ? "dark" : "light"} mode`}
      onClick={toggle}
      className={`theme-toggle group inline-flex items-center gap-2 rounded-full border px-2.5 py-1.5 text-sm font-semibold transition-all active:scale-95 ${
        isLight
          ? "border-slate-300 bg-white/90 text-slate-800 shadow-sm hover:border-indigo-400"
          : "border-white/15 bg-slate-900/80 text-slate-200 hover:border-indigo-400/40 hover:bg-slate-800/80"
      } ${className}`}
    >
      <span
        className={`relative flex h-5 w-9 items-center rounded-full p-0.5 transition-colors ${
          isLight
            ? "bg-gradient-to-r from-amber-400 to-orange-400"
            : "bg-gradient-to-r from-indigo-600 to-fuchsia-600"
        }`}
      >
        <span
          className={`flex h-4 w-4 items-center justify-center rounded-full bg-white text-slate-900 shadow transition-transform duration-200 ${
            isLight ? "translate-x-4" : "translate-x-0"
          }`}
        >
          {isLight ? (
            <Sun className="h-2.5 w-2.5 text-amber-500" />
          ) : (
            <Moon className="h-2.5 w-2.5 text-indigo-600" />
          )}
        </span>
      </span>
      <span className="pr-1 hidden sm:inline">{isLight ? "Light" : "Dark"}</span>
    </button>
  );
}
