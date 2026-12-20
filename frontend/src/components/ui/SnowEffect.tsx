"use client";

import { useEffect, useRef, useState } from "react";
import { Snowflake } from "lucide-react";

const SNOW_STORAGE_KEY = "codetrack_snow";
const SNOW_EVENT = "codetrack-snow-change";
const THEME_EVENT = "codetrack-theme-change";

interface Flake {
  x: number;
  y: number;
  r: number;
  vy: number;
  vx: number;
  phase: number;
  amp: number;
  alpha: number;
}

function readSnowEnabled(): boolean {
  if (typeof window === "undefined") return true;
  const stored = window.localStorage.getItem(SNOW_STORAGE_KEY);
  return stored !== "off";
}

function isLightTheme(): boolean {
  if (typeof document === "undefined") return false;
  return document.documentElement.dataset.theme === "light";
}

export function SnowToggle({ className = "" }: { className?: string }) {
  const [enabled, setEnabled] = useState(true);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setEnabled(readSnowEnabled());
    setMounted(true);

    const onSync = (e: Event) => {
      const next = (e as CustomEvent<boolean>).detail;
      if (typeof next === "boolean") {
        setEnabled(next);
      }
    };
    window.addEventListener(SNOW_EVENT, onSync);
    return () => window.removeEventListener(SNOW_EVENT, onSync);
  }, []);

  const toggle = () => {
    const next = !enabled;
    setEnabled(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(SNOW_STORAGE_KEY, next ? "on" : "off");
      window.dispatchEvent(new CustomEvent<boolean>(SNOW_EVENT, { detail: next }));
    }
  };

  const active = mounted ? enabled : true;

  return (
    <button
      type="button"
      aria-pressed={active}
      aria-label={active ? "Turn off snow effect" : "Turn on snow effect"}
      title={active ? "Snow: On (click to pause)" : "Let it snow"}
      onClick={toggle}
      className={`group inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-all active:scale-95 ${
        active
          ? "border-sky-400/40 bg-sky-500/15 text-sky-300 shadow-[0_0_14px_rgba(56,189,248,0.22)] hover:bg-sky-500/25"
          : "border-white/15 bg-slate-900/80 text-slate-400 hover:border-sky-400/30 hover:text-white"
      } ${className}`}
    >
      <Snowflake
        className={`h-3.5 w-3.5 transition-transform duration-500 ${
          active ? "animate-spin text-sky-300" : "group-hover:rotate-45"
        }`}
        style={active ? { animationDuration: "9s" } : undefined}
      />
      <span className="hidden sm:inline">{active ? "Snow" : "Snow off"}</span>
    </button>
  );
}

export function SnowEffect() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [enabled, setEnabled] = useState(true);

  useEffect(() => {
    setEnabled(readSnowEnabled());
    const onSync = (e: Event) => {
      const next = (e as CustomEvent<boolean>).detail;
      if (typeof next === "boolean") {
        setEnabled(next);
      }
    };
    window.addEventListener(SNOW_EVENT, onSync);
    return () => window.removeEventListener(SNOW_EVENT, onSync);
  }, []);

  useEffect(() => {
    if (!enabled) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let width = window.innerWidth;
    let height = window.innerHeight;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);
    let lightMode = isLightTheme();

    const resize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();

    const flakeCount = width < 640 ? 42 : 70;
    const createFlake = (randomY: boolean): Flake => {
      const radius = 1.2 + Math.random() * 2.8;
      return {
        x: Math.random() * width,
        y: randomY ? Math.random() * height : -10 - Math.random() * 40,
        r: radius,
        vy: 0.45 + radius * 0.38 + Math.random() * 0.35,
        vx: -0.2 + Math.random() * 0.4,
        phase: Math.random() * Math.PI * 2,
        amp: 0.35 + Math.random() * 0.65,
        alpha: 0.3 + Math.random() * 0.55,
      };
    };

    const flakes: Flake[] = Array.from({ length: flakeCount }, () => createFlake(true));

    const onThemeChange = () => {
      lightMode = isLightTheme();
    };
    window.addEventListener(THEME_EVENT, onThemeChange);
    window.addEventListener("resize", resize);

    let rafId = 0;
    let tick = 0;
    let paused = document.hidden;

    const onVisibility = () => {
      paused = document.hidden;
    };
    document.addEventListener("visibilitychange", onVisibility);

    const frame = () => {
      rafId = window.requestAnimationFrame(frame);
      if (paused) return;

      tick += 0.015;
      ctx.clearRect(0, 0, width, height);

      for (let i = 0; i < flakes.length; i++) {
        const f = flakes[i];
        f.y += f.vy;
        f.x += f.vx + Math.sin(tick + f.phase) * f.amp;

        if (f.y > height + 12) {
          flakes[i] = createFlake(false);
          continue;
        }
        if (f.x > width + 10) f.x = -10;
        else if (f.x < -10) f.x = width + 10;

        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        if (lightMode) {
          ctx.fillStyle = `rgba(99, 132, 241, ${Math.min(0.65, f.alpha * 0.72)})`;
          ctx.shadowColor = "rgba(56, 189, 248, 0.35)";
        } else {
          ctx.fillStyle = `rgba(226, 242, 255, ${f.alpha})`;
          ctx.shadowColor = "rgba(186, 230, 253, 0.55)";
        }
        ctx.shadowBlur = f.r * 2.2;
        ctx.fill();
      }
      ctx.shadowBlur = 0;
    };

    rafId = window.requestAnimationFrame(frame);
    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
      window.removeEventListener(THEME_EVENT, onThemeChange);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [enabled]);

  if (!enabled) return null;

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-40"
    />
  );
}
