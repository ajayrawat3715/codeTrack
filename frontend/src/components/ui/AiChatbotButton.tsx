"use client";

import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { Bot, RotateCcw, Send, Sparkles, X } from "lucide-react";
import { api, getToken } from "@/lib/api";
import type { ChatMessage } from "@/types/api";

const AUTH_PROMPTS = [
  "What topic should I practice next?",
  "Suggest 3 Medium LeetCode problems",
  "How do 30m contest email alerts work?",
];

const VISITOR_PROMPTS = [
  "How does CodeTrack work?",
  "Which coding platforms are supported?",
  "Give me a daily DSA practice plan",
];

export function AiChatbotButton({
  variant = "auto",
}: {
  variant?: "auto" | "light";
}) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [isAuthed, setIsAuthed] = useState(false);
  const [usedStats, setUsedStats] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content:
        "Hey! I'm CodeTrack AI Coach. Ask me anything about DSA, your solved stats, study plans, or platform features.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setIsAuthed(Boolean(getToken()));
  }, [open]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, open, loading]);

  const sendMessage = async (textOverride?: string) => {
    const text = (textOverride ?? input).trim();
    if (!text || loading) return;

    const nextHistory: ChatMessage[] = [...messages, { role: "user", content: text }];
    setMessages(nextHistory);
    if (!textOverride) setInput("");
    setError(null);
    setLoading(true);

    try {
      const apiMessages = nextHistory.slice(1); // omit initial static greeting
      const res = await api.sendChatMessage(apiMessages, pathname);
      setUsedStats(res.used_personal_stats);
      setMessages((prev) => [...prev, { role: "assistant", content: res.reply }]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach AI Coach");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setError(null);
    setUsedStats(false);
    setMessages([
      {
        role: "assistant",
        content:
          "Fresh chat ready! Ask about DSA concepts, weak topics, or how to get the most out of CodeTrack.",
      },
    ]);
  };

  const quickPrompts = isAuthed ? AUTH_PROMPTS : VISITOR_PROMPTS;
  const isLightSurface = variant === "light";

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label="Open CodeTrack AI Chatbot"
        className={`inline-flex items-center gap-2 rounded-full px-3.5 py-2 text-sm font-bold transition active:scale-95 ${
          isLightSurface
            ? open
              ? "btn-peach shadow-md"
              : "border border-orange-200/90 bg-white/90 text-orange-700 shadow-sm hover:border-orange-300 hover:bg-orange-50"
            : open
            ? "btn-neon text-white"
            : "border border-indigo-400/35 bg-indigo-500/15 text-indigo-200 hover:bg-indigo-500/25"
        }`}
      >
        <span className="relative flex h-2.5 w-2.5">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
          <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-emerald-400" />
        </span>
        <Bot className="h-4 w-4" />
        <span>AI Chat</span>
      </button>

      {open && (
        <div
          className={`fixed right-4 top-16 z-50 flex h-[480px] max-h-[calc(100vh-5.5rem)] w-[calc(100vw-2rem)] max-w-md flex-col overflow-hidden rounded-2xl border shadow-2xl animate-pop-in ${
            isLightSurface
              ? "border-orange-200/90 bg-white/95 text-stone-900 backdrop-blur-xl shadow-[0_24px_60px_-20px_rgba(120,75,40,0.35)]"
              : "glass-card border-indigo-400/30 text-slate-100"
          }`}
        >
          {/* Header */}
          <div
            className={`flex items-center justify-between gap-2 border-b px-4 py-3 ${
              isLightSurface
                ? "border-stone-200/80 bg-gradient-to-r from-orange-50 to-amber-50/70"
                : "border-white/10 bg-slate-900/80"
            }`}
          >
            <div className="flex items-center gap-2.5">
              <div
                className={`flex h-8 w-8 items-center justify-center rounded-xl text-white ${
                  isLightSurface
                    ? "bg-gradient-to-br from-orange-500 to-amber-500"
                    : "bg-gradient-to-br from-indigo-500 to-fuchsia-500"
                }`}
              >
                <Sparkles className="h-4 w-4 text-white" />
              </div>
              <div>
                <div className="flex items-center gap-1.5">
                  <span
                    className={`text-sm font-bold ${
                      isLightSurface ? "text-stone-900" : "text-white"
                    }`}
                  >
                    AI Coach
                  </span>
                  {usedStats && (
                    <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-500">
                      Personalized
                    </span>
                  )}
                </div>
                <p
                  className={`text-[11px] ${
                    isLightSurface ? "text-stone-500" : "text-slate-400"
                  }`}
                >
                  {isAuthed ? "Knows your solved stats & topics" : "Ask about CodeTrack or DSA"}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={handleReset}
                title="Reset chat"
                className={`rounded-lg p-1.5 transition ${
                  isLightSurface
                    ? "text-stone-500 hover:bg-stone-200/60 hover:text-stone-800"
                    : "text-slate-400 hover:bg-white/10 hover:text-white"
                }`}
              >
                <RotateCcw className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Close AI Chatbot"
                className={`rounded-lg p-1.5 transition ${
                  isLightSurface
                    ? "text-stone-500 hover:bg-stone-200/60 hover:text-stone-800"
                    : "text-slate-400 hover:bg-white/10 hover:text-white"
                }`}
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Messages */}
          <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto p-4 text-sm">
            {messages.map((m, i) => {
              const isUser = m.role === "user";
              return (
                <div
                  key={i}
                  className={`flex ${isUser ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 leading-relaxed ${
                      isUser
                        ? isLightSurface
                          ? "btn-peach rounded-br-sm font-medium"
                          : "bg-indigo-600 text-white rounded-br-sm font-medium"
                        : isLightSurface
                        ? "border border-stone-200/80 bg-stone-50 text-stone-800 rounded-bl-sm"
                        : "border border-white/10 bg-white/5 text-slate-200 rounded-bl-sm"
                    }`}
                  >
                    {m.content}
                  </div>
                </div>
              );
            })}

            {messages.length <= 1 && !loading && (
              <div className="pt-1 flex flex-wrap gap-1.5">
                {quickPrompts.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => sendMessage(prompt)}
                    className={`rounded-full border px-2.5 py-1 text-[11px] font-medium transition ${
                      isLightSurface
                        ? "border-orange-200 bg-orange-50/80 text-orange-700 hover:bg-orange-100"
                        : "border-indigo-400/30 bg-indigo-500/10 text-indigo-300 hover:bg-indigo-500/20"
                    }`}
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            )}

            {loading && (
              <div className="flex justify-start">
                <div
                  className={`rounded-2xl px-3.5 py-2.5 text-[11px] ${
                    isLightSurface
                      ? "bg-stone-100 text-stone-500"
                      : "bg-white/5 text-slate-400"
                  }`}
                >
                  Thinking...
                </div>
              </div>
            )}

            {error && (
              <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-[11px] text-rose-400">
                {error}
              </div>
            )}
          </div>

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className={`flex items-center gap-2 border-t p-3 ${
              isLightSurface
                ? "border-stone-200/80 bg-white"
                : "border-white/10 bg-slate-950/60"
            }`}
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask AI Coach anything..."
              disabled={loading}
              className={`flex-1 rounded-xl border px-3.5 py-2.5 text-sm focus:outline-none ${
                isLightSurface
                  ? "border-stone-200 bg-stone-50 text-stone-900 placeholder-stone-400 focus:border-orange-400"
                  : "border-white/10 bg-slate-900 text-white placeholder-slate-400 focus:border-indigo-400"
              }`}
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              aria-label="Send message"
              className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-xl text-white transition disabled:opacity-45 ${
                isLightSurface
                  ? "btn-peach"
                  : "bg-indigo-600 hover:bg-indigo-500"
              }`}
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
