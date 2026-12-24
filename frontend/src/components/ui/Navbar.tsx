"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BookOpen,
  Calendar,
  CheckSquare,
  Code2,
  GraduationCap,
  LayoutDashboard,
  Link2,
  LogOut,
  Map,
  Sparkles,
} from "lucide-react";
import { clearToken } from "@/lib/api";
import { AiChatbotButton } from "@/components/ui/AiChatbotButton";
import { SnowToggle } from "@/components/ui/SnowEffect";
import { ThemeToggle } from "@/components/ui/ThemeToggle";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/tasks", label: "Daily To-Do", icon: CheckSquare },
  { href: "/sheets", label: "DSA Sheets", icon: BookOpen },
  { href: "/roadmap", label: "Roadmap", icon: Map },
  { href: "/contests", label: "Contests", icon: Calendar },
  { href: "/academics", label: "Academics", icon: GraduationCap },
  { href: "/accounts", label: "Accounts", icon: Link2 },
];

export function Navbar({ displayName }: { displayName?: string }) {
  const pathname = usePathname();
  const router = useRouter();

  const handleLogout = () => {
    clearToken();
    router.push("/login");
  };

  return (
    <header className="sticky top-0 z-30 border-b border-white/10 bg-slate-950/65 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-5">
          <Link
            href="/dashboard"
            className="group flex items-center gap-2.5 font-bold tracking-tight text-white"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 via-fuchsia-500 to-cyan-500 text-white shadow-lg shadow-indigo-500/25 transition-transform duration-200 group-hover:rotate-6 group-hover:scale-105">
              <Code2 className="h-4 w-4" />
            </span>
            <span className="text-base">
              Code<span className="gradient-text">Track</span>
            </span>
          </Link>

          <nav className="flex items-center gap-1 overflow-x-auto rounded-xl border border-white/10 bg-slate-900/70 p-1 text-xs font-medium">
            {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
              const active = pathname === href;
              return (
                <Link
                  key={href}
                  href={href}
                  className={`flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 transition-all duration-200 ${
                    active
                      ? "bg-gradient-to-r from-indigo-500/25 via-fuchsia-500/20 to-cyan-500/20 text-white border border-indigo-400/30 shadow-[0_0_16px_rgba(99,102,241,0.22)]"
                      : "text-slate-400 hover:bg-white/5 hover:text-white border border-transparent"
                  }`}
                >
                  <Icon className={`h-3.5 w-3.5 ${active ? "text-indigo-300" : ""}`} />
                  {label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-2.5 sm:gap-3">
          {displayName && (
            <span className="hidden items-center gap-1.5 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-medium text-slate-200 sm:inline-flex">
              <Sparkles className="h-3 w-3 text-fuchsia-400" />
              {displayName}
            </span>
          )}
          <AiChatbotButton />
          <SnowToggle />
          <ThemeToggle />
          <button
            onClick={handleLogout}
            className="flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:border-rose-400/30 hover:bg-rose-500/10 hover:text-rose-200 active:scale-95"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </button>
        </div>
      </div>
    </header>
  );
}
