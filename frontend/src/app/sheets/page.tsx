"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  BookOpen,
  Check,
  ExternalLink,
  Globe,
  Link2,
  ListChecks,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import { ConfettiBurst } from "@/components/ui/ConfettiBurst";
import { Navbar } from "@/components/ui/Navbar";
import { ApiError, api, clearToken, getToken } from "@/lib/api";
import type {
  DsaSheetDetail,
  DsaSheetItem,
  DsaSheetReader,
  DsaSheetSummary,
  UserProfile,
} from "@/types/api";

const POPULAR_SHEETS = [
  {
    label: "⚡ Striver A2Z Sheet",
    title: "Striver A2Z DSA Sheet",
    url: "https://takeuforward.org/strivers-a2z-dsa-course/strivers-a2z-dsa-course-sheet-2/",
  },
  {
    label: "🔥 NeetCode 150",
    title: "NeetCode 150",
    url: "https://neetcode.io/practice",
  },
  {
    label: "🚀 Blind 75",
    title: "Blind 75",
    url: "https://neetcode.io/practice?tab=blind75",
  },
];

export default function SheetsPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [sheets, setSheets] = useState<DsaSheetSummary[]>([]);
  const [activeSheet, setActiveSheet] = useState<DsaSheetDetail | null>(null);
  const [urlInput, setUrlInput] = useState("");
  const [titleInput, setTitleInput] = useState("");
  const [viewMode, setViewMode] = useState<"checklist" | "embed">("checklist");
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<"all" | "pending" | "done">("all");
  const [importing, setImporting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [confettiKey, setConfettiKey] = useState(0);
  const [readerData, setReaderData] = useState<DsaSheetReader | null>(null);
  const [readerLoading, setReaderLoading] = useState(false);

  // Manual problem addition state
  const [showAddItem, setShowAddItem] = useState(false);
  const [newItemTitle, setNewItemTitle] = useState("");
  const [newItemUrl, setNewItemUrl] = useState("");
  const [newItemTopic, setNewItemTopic] = useState("General");

  const openSheet = useCallback(async (sheetId: string) => {
    try {
      setReaderData(null);
      const detail = await api.getSheet(sheetId);
      setActiveSheet(detail);
      setViewMode(detail.total_count > 0 ? "checklist" : "embed");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not open sheet");
    }
  }, []);

  const openSheetUrl = useCallback(async (rawUrl: string, customTitle?: string) => {
    const cleanUrl = rawUrl.trim();
    if (!cleanUrl) return;
    setImporting(true);
    setError(null);
    setToast(null);
    setReaderData(null);
    try {
      const created = await api.createSheet(cleanUrl, customTitle?.trim() || undefined);
      setUrlInput("");
      setTitleInput("");
      setSheets((prev) => [created, ...prev.filter((s) => s.id !== created.id)]);
      setActiveSheet(created);
      setViewMode(created.total_count > 0 ? "checklist" : "embed");
      setToast(
        created.total_count > 0
          ? `Opened "${created.title}" inside CodeTrack with ${created.total_count} problems!`
          : `Opened "${created.title}" in CodeTrack In-App Reader.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not open DSA sheet URL");
    } finally {
      setImporting(false);
    }
  }, []);

  const loadAll = useCallback(async () => {
    try {
      const [me, list] = await Promise.all([api.me(), api.listSheets()]);
      setUser(me);
      setSheets(list);
      const queryUrl =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search).get("url")
          : null;
      if (queryUrl) {
        await openSheetUrl(queryUrl);
      } else if (list.length > 0) {
        await openSheet(list[0].id);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      if (
        (err instanceof ApiError && err.status === 401) ||
        msg.toLowerCase().includes("authentication") ||
        msg.toLowerCase().includes("token") ||
        msg.toLowerCase().includes("user not found")
      ) {
        clearToken();
        router.replace("/login");
      } else {
        setError(msg || "Failed to load sheets");
      }
    } finally {
      setLoading(false);
    }
  }, [openSheet, openSheetUrl, router]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    loadAll();
  }, [loadAll, router]);

  useEffect(() => {
    if (viewMode !== "embed" || !activeSheet) return;
    if (readerData?.sheet_id === activeSheet.id) return;
    let cancelled = false;
    setReaderLoading(true);
    api
      .getSheetReader(activeSheet.id)
      .then((res) => {
        if (!cancelled) setReaderData(res);
      })
      .catch(() => {
        if (!cancelled) setReaderData(null);
      })
      .finally(() => {
        if (!cancelled) setReaderLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [viewMode, activeSheet, readerData]);

  const handleImportUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    await openSheetUrl(urlInput, titleInput);
  };

  const handleToggleItem = async (item: DsaSheetItem) => {
    if (!activeSheet) return;
    const nextCompleted = !item.completed;
    const prevSheet = activeSheet;

    const updatedItems = activeSheet.items.map((it) =>
      it.id === item.id ? { ...it, completed: nextCompleted } : it
    );
    const nextDone = updatedItems.filter((i) => i.completed).length;
    setActiveSheet({
      ...activeSheet,
      items: updatedItems,
      completed_count: nextDone,
    });
    setSheets((curr) =>
      curr.map((s) =>
        s.id === activeSheet.id ? { ...s, completed_count: nextDone } : s
      )
    );

    if (nextCompleted) {
      setConfettiKey((k) => k + 1);
    }

    try {
      await api.toggleSheetItem(activeSheet.id, item.id, nextCompleted);
    } catch (err) {
      setActiveSheet(prevSheet);
      setError(err instanceof Error ? err.message : "Could not update problem status");
    }
  };

  const handleAddManualItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeSheet || !newItemTitle.trim()) return;
    setError(null);
    try {
      const added = await api.addSheetItem(activeSheet.id, {
        title: newItemTitle.trim(),
        problem_url: newItemUrl.trim() || undefined,
        topic: newItemTopic.trim() || "General",
      });
      const updatedItems = [...activeSheet.items, added];
      const nextDetail = {
        ...activeSheet,
        items: updatedItems,
        total_count: updatedItems.length,
      };
      setActiveSheet(nextDetail);
      setSheets((curr) =>
        curr.map((s) =>
          s.id === activeSheet.id ? { ...s, total_count: updatedItems.length } : s
        )
      );
      setNewItemTitle("");
      setNewItemUrl("");
      setShowAddItem(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add problem");
    }
  };

  const handleSyncSolved = async () => {
    if (!activeSheet) return;
    setToast(null);
    try {
      const res = await api.syncSheetSolved(activeSheet.id);
      await openSheet(activeSheet.id);
      const list = await api.listSheets();
      setSheets(list);
      if (res.matched > 0) {
        setConfettiKey((k) => k + 1);
      }
      setToast(
        res.matched > 0
          ? `Matched & checked ${res.matched} solved problem(s) from your synced accounts!`
          : "No new solved matches found yet — make sure your accounts are synced."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not match solved problems");
    }
  };

  const handleDeleteSheet = async (sheetId: string) => {
    const prev = sheets;
    const remaining = sheets.filter((s) => s.id !== sheetId);
    setSheets(remaining);
    if (activeSheet?.id === sheetId) {
      setActiveSheet(null);
      if (remaining.length > 0) {
        openSheet(remaining[0].id);
      }
    }
    try {
      await api.deleteSheet(sheetId);
    } catch (err) {
      setSheets(prev);
      setError(err instanceof Error ? err.message : "Could not delete sheet");
    }
  };

  const filteredItems = useMemo(() => {
    if (!activeSheet) return [];
    const q = searchQuery.trim().toLowerCase();
    return activeSheet.items.filter((item) => {
      if (statusFilter === "done" && !item.completed) return false;
      if (statusFilter === "pending" && item.completed) return false;
      if (q) {
        const hay = `${item.title} ${item.topic} ${item.platform || ""}`.toLowerCase();
        return hay.includes(q);
      }
      return true;
    });
  }, [activeSheet, searchQuery, statusFilter]);

  const progressPct = activeSheet && activeSheet.total_count > 0
    ? Math.round((activeSheet.completed_count / activeSheet.total_count) * 100)
    : 0;

  return (
    <div className="min-h-screen pb-16">
      <ConfettiBurst triggerKey={confettiKey} />
      <Navbar displayName={user?.display_name} />

      <main className="mx-auto max-w-7xl px-4 pt-8 sm:px-6 space-y-6">
        <div className="animate-fade-up">
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white flex items-center gap-2.5">
            <BookOpen className="h-6 w-6 text-indigo-400" />
            DSA <span className="gradient-text">Sheets</span>
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Paste any DSA sheet link (Google Sheets, GitHub README, Striver, NeetCode, etc.) to open, track, and auto-check solved problems inside CodeTrack.
          </p>
        </div>

        {/* Paste URL Card */}
        <form
          onSubmit={handleImportUrl}
          className="glass-card rounded-2xl p-5 space-y-3 animate-fade-up"
        >
          <div className="flex flex-col md:flex-row gap-3">
            <div className="relative flex-1">
              <Link2 className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
              <input
                type="url"
                required
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="Paste DSA sheet URL (https://docs.google.com/... or https://github.com/...)"
                className="w-full rounded-xl border border-white/10 bg-slate-950/80 pl-10 pr-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
              />
            </div>
            <input
              type="text"
              value={titleInput}
              onChange={(e) => setTitleInput(e.target.value)}
              placeholder="Sheet title (optional)"
              className="md:w-56 rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
            />
            <button
              type="submit"
              disabled={importing}
              className="btn-neon inline-flex items-center justify-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
            >
              <Sparkles className="h-4 w-4" />
              {importing ? "Opening..." : "Open Sheet"}
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span className="text-slate-400">Open directly:</span>
            {POPULAR_SHEETS.map((preset) => (
              <button
                key={preset.title}
                type="button"
                disabled={importing}
                onClick={() => openSheetUrl(preset.url, preset.title)}
                className="rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-slate-200 hover:border-indigo-400/40 hover:bg-indigo-500/15 disabled:opacity-50 transition"
              >
                {preset.label}
              </button>
            ))}
          </div>
        </form>

        {toast && (
          <div className="animate-slide-in rounded-xl border border-emerald-400/35 bg-emerald-500/15 px-4 py-2.5 text-xs font-medium text-emerald-200">
            {toast}
          </div>
        )}
        {error && (
          <div className="animate-pop-in rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
            {error}
          </div>
        )}

        {loading ? (
          <p className="text-sm text-slate-400">Loading your DSA sheets...</p>
        ) : sheets.length === 0 ? (
          <div className="glass-card rounded-2xl border-dashed p-10 text-center text-sm text-slate-400">
            No DSA sheets opened yet. Paste a sheet link above to start tracking your progress inside CodeTrack!
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Saved Sheets List */}
            <aside className="lg:col-span-4 space-y-2.5">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 px-1">
                Your Sheets ({sheets.length})
              </div>
              {sheets.map((s) => {
                const isSelected = activeSheet?.id === s.id;
                const pct =
                  s.total_count > 0
                    ? Math.round((s.completed_count / s.total_count) * 100)
                    : 0;
                return (
                  <div
                    key={s.id}
                    className={`glass-card rounded-2xl p-4 cursor-pointer transition-all ${
                      isSelected
                        ? "border-indigo-400/50 bg-indigo-500/10 shadow-[0_0_20px_rgba(99,102,241,0.18)]"
                        : "hover:border-white/20"
                    }`}
                    onClick={() => openSheet(s.id)}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <div className="truncate text-sm font-semibold text-white">
                          {s.title}
                        </div>
                        <div className="truncate text-[11px] text-slate-400 mt-0.5">
                          {s.source_url}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteSheet(s.id);
                        }}
                        aria-label={`Delete ${s.title}`}
                        className="rounded-lg p-1 text-slate-500 hover:bg-rose-500/15 hover:text-rose-300"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>

                    <div className="mt-3">
                      <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                        <span>
                          {s.total_count > 0
                            ? `${s.completed_count}/${s.total_count} solved`
                            : "Embed / custom list"}
                        </span>
                        <span>{s.total_count > 0 ? `${pct}%` : ""}</span>
                      </div>
                      {s.total_count > 0 && (
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-fuchsia-500 to-emerald-400 transition-all duration-300"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </aside>

            {/* Active Sheet Workspace */}
            <section className="lg:col-span-8">
              {activeSheet && (
                <div className="glass-card rounded-2xl p-5 space-y-4 animate-fade-up">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h2 className="text-lg font-bold text-white">{activeSheet.title}</h2>
                      <a
                        href={activeSheet.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs text-indigo-300 hover:underline mt-0.5"
                      >
                        Open original sheet
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <div className="flex rounded-xl border border-white/10 bg-slate-950/80 p-1 text-xs font-medium">
                        <button
                          type="button"
                          onClick={() => setViewMode("checklist")}
                          className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 transition ${
                            viewMode === "checklist"
                              ? "bg-indigo-500/25 text-white border border-indigo-400/30"
                              : "text-slate-400 hover:text-white"
                          }`}
                        >
                          <ListChecks className="h-3.5 w-3.5" />
                          Checklist ({activeSheet.total_count})
                        </button>
                        <button
                          type="button"
                          onClick={() => setViewMode("embed")}
                          className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 transition ${
                            viewMode === "embed"
                              ? "bg-indigo-500/25 text-white border border-indigo-400/30"
                              : "text-slate-400 hover:text-white"
                          }`}
                        >
                          <Globe className="h-3.5 w-3.5" />
                          In-App Viewer
                        </button>
                      </div>
                    </div>
                  </div>

                  {activeSheet.last_error && (
                    <div className="rounded-xl border border-amber-400/25 bg-amber-500/10 px-3.5 py-2 text-xs text-amber-200">
                      {activeSheet.last_error}
                    </div>
                  )}

                  {viewMode === "embed" ? (
                    <div className="space-y-3">
                      <div className="flex items-center justify-between text-xs text-slate-400">
                        <span>
                          {readerData?.can_iframe
                            ? "Live interactive embed inside CodeTrack."
                            : "Rendered directly inside CodeTrack In-App Reader (works even when external sites block iframes)."}
                        </span>
                      </div>
                      <div className="overflow-hidden rounded-xl border border-white/10 bg-slate-950 h-[620px]">
                        {readerLoading ? (
                          <div className="flex h-full items-center justify-center text-xs text-slate-400">
                            Opening sheet inside CodeTrack...
                          </div>
                        ) : readerData?.can_iframe ? (
                          <iframe
                            src={readerData.embed_url}
                            title={activeSheet.title}
                            className="h-full w-full"
                            sandbox="allow-scripts allow-same-origin allow-popups allow-forms"
                          />
                        ) : readerData?.reader_html ? (
                          <iframe
                            srcDoc={readerData.reader_html}
                            title={activeSheet.title}
                            className="h-full w-full"
                            sandbox="allow-popups allow-popups-to-escape-sandbox"
                          />
                        ) : (
                          <iframe
                            src={activeSheet.embed_url}
                            title={activeSheet.title}
                            className="h-full w-full"
                            sandbox="allow-scripts allow-same-origin allow-popups allow-forms"
                          />
                        )}
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {/* Progress + Controls */}
                      <div className="rounded-xl border border-white/10 bg-slate-950/60 p-3.5 space-y-2">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-semibold text-white">
                            {activeSheet.completed_count}/{activeSheet.total_count} problems solved
                          </span>
                          <span className="font-semibold text-indigo-300">{progressPct}%</span>
                        </div>
                        <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-fuchsia-500 to-emerald-400 transition-all duration-500"
                            style={{ width: `${progressPct}%` }}
                          />
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="relative flex-1 min-w-[180px]">
                          <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
                          <input
                            type="text"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            placeholder="Search problems or topics..."
                            className="w-full rounded-xl border border-white/10 bg-slate-950/80 pl-8 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                          />
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          <select
                            value={statusFilter}
                            onChange={(e) =>
                              setStatusFilter(e.target.value as "all" | "pending" | "done")
                            }
                            className="rounded-xl border border-white/10 bg-slate-950/80 px-2.5 py-1.5 text-xs text-slate-200"
                          >
                            <option value="all">All</option>
                            <option value="pending">Pending</option>
                            <option value="done">Solved</option>
                          </select>

                          <button
                            type="button"
                            onClick={handleSyncSolved}
                            className="inline-flex items-center gap-1 rounded-xl border border-emerald-400/30 bg-emerald-500/15 px-3 py-1.5 text-xs font-medium text-emerald-200 hover:bg-emerald-500/25 transition"
                          >
                            <Sparkles className="h-3.5 w-3.5" />
                            Auto-Match Solved
                          </button>

                          <button
                            type="button"
                            onClick={() => setShowAddItem((v) => !v)}
                            className="inline-flex items-center gap-1 rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-white hover:bg-white/10"
                          >
                            <Plus className="h-3.5 w-3.5" />
                            Add Problem
                          </button>
                        </div>
                      </div>

                      {showAddItem && (
                        <form
                          onSubmit={handleAddManualItem}
                          className="rounded-xl border border-white/10 bg-slate-950/75 p-3.5 grid gap-2.5 sm:grid-cols-3 animate-pop-in"
                        >
                          <input
                            type="text"
                            required
                            value={newItemTitle}
                            onChange={(e) => setNewItemTitle(e.target.value)}
                            placeholder="Problem title"
                            className="rounded-lg border border-white/10 bg-slate-900 px-3 py-1.5 text-xs text-white"
                          />
                          <input
                            type="url"
                            value={newItemUrl}
                            onChange={(e) => setNewItemUrl(e.target.value)}
                            placeholder="Problem URL (optional)"
                            className="rounded-lg border border-white/10 bg-slate-900 px-3 py-1.5 text-xs text-white"
                          />
                          <div className="flex gap-2">
                            <input
                              type="text"
                              value={newItemTopic}
                              onChange={(e) => setNewItemTopic(e.target.value)}
                              placeholder="Topic"
                              className="flex-1 rounded-lg border border-white/10 bg-slate-900 px-2.5 py-1.5 text-xs text-white"
                            />
                            <button
                              type="submit"
                              className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-500"
                            >
                              Add
                            </button>
                          </div>
                        </form>
                      )}

                      {filteredItems.length === 0 ? (
                        <div className="rounded-xl border border-dashed border-white/10 p-6 text-center text-xs text-slate-400">
                          {activeSheet.total_count === 0
                            ? "No problems extracted from this URL. Try switching to In-App Viewer or click + Add Problem."
                            : "No problems match your search/filter."}
                        </div>
                      ) : (
                        <div className="space-y-2 max-h-[540px] overflow-y-auto pr-1">
                          {filteredItems.map((item) => (
                            <div
                              key={item.id}
                              className={`flex items-center justify-between gap-3 rounded-xl border p-3 transition ${
                                item.completed
                                  ? "border-emerald-400/25 bg-emerald-500/10"
                                  : "border-white/10 bg-slate-950/60 hover:border-indigo-400/35"
                              }`}
                            >
                              <div className="flex items-center gap-3 min-w-0">
                                <button
                                  type="button"
                                  onClick={() => handleToggleItem(item)}
                                  className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition active:scale-75 ${
                                    item.completed
                                      ? "border-emerald-400 bg-gradient-to-br from-emerald-400 to-teal-500 text-slate-950"
                                      : "border-slate-600 bg-slate-900 hover:border-indigo-400"
                                  }`}
                                >
                                  {item.completed && <Check className="h-3.5 w-3.5 stroke-[3]" />}
                                </button>
                                <div className="min-w-0">
                                  {item.problem_url ? (
                                    <a
                                      href={item.problem_url}
                                      target="_blank"
                                      rel="noreferrer"
                                      className={`text-sm font-medium inline-flex items-center gap-1 hover:underline ${
                                        item.completed
                                          ? "line-through text-slate-400"
                                          : "text-white hover:text-indigo-300"
                                      }`}
                                    >
                                      <span className="truncate">{item.title}</span>
                                      <ExternalLink className="h-3 w-3 shrink-0 text-slate-400" />
                                    </a>
                                  ) : (
                                    <div
                                      className={`text-sm font-medium truncate ${
                                        item.completed ? "line-through text-slate-400" : "text-white"
                                      }`}
                                    >
                                      {item.title}
                                    </div>
                                  )}
                                  <div className="mt-1 flex flex-wrap gap-1.5 text-[10px]">
                                    <span className="rounded-full bg-white/5 px-2 py-0.5 text-slate-300">
                                      {item.topic}
                                    </span>
                                    {item.platform && (
                                      <span className="rounded-full bg-sky-500/15 px-2 py-0.5 capitalize text-sky-300">
                                        {item.platform}
                                      </span>
                                    )}
                                    {item.difficulty !== "unknown" && (
                                      <span
                                        className={`rounded-full px-2 py-0.5 capitalize ${
                                          item.difficulty === "easy"
                                            ? "bg-emerald-500/15 text-emerald-300"
                                            : item.difficulty === "medium"
                                            ? "bg-amber-500/15 text-amber-300"
                                            : "bg-rose-500/15 text-rose-300"
                                        }`}
                                      >
                                        {item.difficulty}
                                      </span>
                                    )}
                                  </div>
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
