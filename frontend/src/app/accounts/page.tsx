"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Check, CheckCircle2, Copy, ExternalLink, RefreshCw, ShieldAlert, Trash2 } from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { ApiError, api, clearToken, getToken } from "@/lib/api";
import type { PlatformAccount, SupportedPlatform, UserProfile } from "@/types/api";

export default function AccountsPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [accounts, setAccounts] = useState<PlatformAccount[]>([]);
  const [platform, setPlatform] = useState<SupportedPlatform>("codeforces");
  const [username, setUsername] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [publicUsername, setPublicUsername] = useState("");
  const [isPublic, setIsPublic] = useState(false);

  const loadAll = useCallback(async () => {
    try {
      const [me, list] = await Promise.all([api.me(), api.listAccounts()]);
      setUser(me);
      setPublicUsername(me.public_username || "");
      setIsPublic(me.is_public);
      setAccounts(list);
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
      }
    }
  }, [router]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    loadAll();
  }, [loadAll, router]);

  const handleLink = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const acc = await api.linkAccount(platform, username.trim());
      setUsername("");
      setStatusMsg(
        `Linked ${acc.platform} handle '${acc.username}'. Add the verification code to your profile and click Verify.`
      );
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to link account");
    }
  };

  const handleVerify = async (accountId: string) => {
    setBusyId(accountId);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await api.verifyAccount(accountId);
      if (res.verified) {
        setStatusMsg(`${res.message} Initial snapshot sync has started.`);
      } else {
        setErrorMsg(res.message);
      }
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Verification error");
    } finally {
      setBusyId(null);
    }
  };

  const handleRefresh = async (accountId: string) => {
    setBusyId(accountId);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await api.refreshAccount(accountId);
      setStatusMsg(res.message);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Refresh failed");
    } finally {
      setBusyId(null);
    }
  };

  const handleUnlink = async (accountId: string) => {
    setBusyId(accountId);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      await api.unlinkAccount(accountId);
      setStatusMsg("Platform account unlinked.");
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Unlink failed");
    } finally {
      setBusyId(null);
    }
  };

  const copyCode = async (id: string, code: string) => {
    await navigator.clipboard.writeText(code);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  const handleSavePublicProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const updated = await api.updateProfile({
        public_username: publicUsername.trim().toLowerCase() || undefined,
        is_public: isPublic,
      });
      setUser(updated);
      setStatusMsg("Public profile settings saved.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not save public profile");
    }
  };

  return (
    <div className="min-h-screen pb-16">
      <Navbar displayName={user?.display_name} />

      <main className="mx-auto max-w-4xl px-4 pt-8 sm:px-6 space-y-6">
        <div className="animate-fade-up">
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
            Linked <span className="gradient-text">Accounts</span>
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Enter your public handle only. Ownership is verified with a one-time code in your profile bio — never a password.
          </p>
        </div>

        <form
          onSubmit={handleLink}
          className="glass-card rounded-2xl p-5 space-y-3 animate-fade-up"
        >
          <div className="flex flex-wrap gap-2">
            {(["codeforces", "leetcode", "atcoder", "codechef"] as const).map((plat) => (
              <button
                key={plat}
                type="button"
                onClick={() => setPlatform(plat)}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold capitalize transition-all ${
                  platform === plat
                    ? "bg-gradient-to-r from-indigo-500/30 to-fuchsia-500/25 text-white border border-indigo-400/40 shadow-[0_0_14px_rgba(99,102,241,0.2)]"
                    : "border border-white/10 bg-white/5 text-slate-400 hover:text-white"
                }`}
              >
                {plat}
              </button>
            ))}
          </div>

          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder={`Your ${platform} username or profile URL`}
              className="flex-1 rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
            />

            <button
              type="submit"
              className="btn-neon rounded-xl px-5 py-2.5 text-sm font-semibold text-white"
            >
              Link Handle
            </button>
          </div>
        </form>

        {statusMsg && (
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-300">
            {statusMsg}
          </div>
        )}
        {errorMsg && (
          <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300">
            {errorMsg}
          </div>
        )}

        <div className="space-y-4">
          {accounts.map((acc) => (
            <div
              key={acc.id}
              className="glass-card glass-card-hover rounded-2xl p-5 space-y-4 animate-fade-up"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <span className="text-base font-semibold capitalize text-white">
                    {acc.platform}
                  </span>
                  <span className="text-sm text-slate-300">@{acc.username}</span>
                  {acc.verified ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Verified
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/10 border border-amber-500/20 px-2.5 py-0.5 text-xs font-medium text-amber-300">
                      <ShieldAlert className="h-3.5 w-3.5" />
                      Unverified
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  {acc.verified ? (
                    <button
                      onClick={() => handleRefresh(acc.id)}
                      disabled={busyId === acc.id}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-700 disabled:opacity-50"
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      Sync Now
                    </button>
                  ) : (
                    <button
                      onClick={() => handleVerify(acc.id)}
                      disabled={busyId === acc.id}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
                    >
                      {busyId === acc.id ? "Checking..." : "Verify Ownership"}
                    </button>
                  )}

                  <button
                    onClick={() => handleUnlink(acc.id)}
                    disabled={busyId === acc.id}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 px-2.5 py-1.5 text-xs text-rose-300 hover:bg-rose-500/10"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Unlink
                  </button>
                </div>
              </div>

              {!acc.verified && acc.verification_code && (
                <div className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-3.5 text-xs text-slate-300 space-y-2">
                  <p>{acc.verification_instructions}</p>
                  <div className="flex items-center gap-2">
                    <code className="rounded bg-slate-950 px-2.5 py-1 text-amber-300 border border-slate-800">
                      {acc.verification_code}
                    </code>
                    <button
                      type="button"
                      onClick={() => copyCode(acc.id, acc.verification_code!)}
                      className="inline-flex items-center gap-1 rounded border border-slate-700 px-2 py-1 text-slate-300 hover:bg-slate-800"
                    >
                      {copiedId === acc.id ? (
                        <>
                          <Check className="h-3 w-3 text-emerald-400" />
                          Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3 w-3" />
                          Copy
                        </>
                      )}
                    </button>
                  </div>
                </div>
              )}

              <div className="text-xs text-slate-400 flex flex-wrap gap-4">
                <span>Status: {acc.sync_status}</span>
                <span>
                  Last synced:{" "}
                  {acc.last_synced_at
                    ? new Date(acc.last_synced_at).toLocaleString()
                    : "Never"}
                </span>
                {acc.last_error && (
                  <span className="text-amber-300">Last error: {acc.last_error}</span>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Public Shareable Profile Settings */}
        <section className="glass-card rounded-2xl p-5 space-y-4 animate-fade-up">
          <div>
            <h2 className="text-base font-semibold text-white">Public Shareable Profile</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Choose a public handle (3–32 lowercase letters, numbers, underscores, or hyphens) to share your progress at <code className="text-slate-300">/u/&lt;handle&gt;</code>.
            </p>
          </div>

          <form onSubmit={handleSavePublicProfile} className="flex flex-wrap items-center gap-3">
            <input
              type="text"
              pattern="^[a-z0-9_-]{3,32}$"
              value={publicUsername}
              onChange={(e) => setPublicUsername(e.target.value)}
              placeholder="e.g. ada_cp"
              className="flex-1 min-w-[200px] rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
            <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={isPublic}
                onChange={(e) => setIsPublic(e.target.checked)}
                className="accent-indigo-500"
              />
              Make profile public
            </label>
            <button
              type="submit"
              className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
            >
              Save
            </button>
          </form>

          {user?.is_public && user.public_username && (
            <div className="text-xs text-emerald-300 flex items-center gap-2">
              <span>Live public URL:</span>
              <a
                href={`/u/${user.public_username}`}
                className="inline-flex items-center gap-1 underline hover:text-emerald-200"
              >
                /u/{user.public_username}
                <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
