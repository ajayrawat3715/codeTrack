"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Award,
  ExternalLink,
  Globe,
  GraduationCap,
  Heart,
  Plus,
  Save,
  Sparkles,
  Trash2,
  Trophy,
  Users,
  X,
} from "lucide-react";
import { ConfettiBurst } from "@/components/ui/ConfettiBurst";
import { Navbar } from "@/components/ui/Navbar";
import { ApiError, api, clearToken, getToken } from "@/lib/api";
import type { StudentActivity, StudentProfileData, UserProfile } from "@/types/api";

const COURSEWORK_SUGGESTIONS = [
  "DSA",
  "OS",
  "DBMS",
  "Computer Networks",
  "OOP",
  "System Design",
  "AI / ML",
  "Compilers",
];

const HOBBY_SUGGESTIONS = [
  "Chess",
  "Badminton",
  "Open Source",
  "UI Design",
  "Music",
  "Photography",
  "Gaming",
  "Blogging",
];

const ACADEMIC_CATEGORIES = [
  { value: "dean_list", label: "Dean's List / Honors" },
  { value: "scholarship", label: "Scholarship" },
  { value: "research", label: "Research / Paper" },
  { value: "certification", label: "Certification" },
  { value: "other", label: "Other Academic" },
];

const NON_ACADEMIC_CATEGORIES = [
  { value: "hackathon", label: "Hackathon" },
  { value: "club", label: "Club / Society" },
  { value: "sports", label: "Sports" },
  { value: "volunteering", label: "Volunteering" },
  { value: "leadership", label: "Leadership" },
  { value: "creative", label: "Creative / Arts" },
  { value: "other", label: "Other" },
];

export default function AcademicsPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [confettiKey, setConfettiKey] = useState(0);
  const [toast, setToast] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Profile form state
  const [completeness, setCompleteness] = useState(0);
  const [institution, setInstitution] = useState("");
  const [degree, setDegree] = useState("");
  const [branch, setBranch] = useState("");
  const [currentYear, setCurrentYear] = useState("");
  const [graduationYear, setGraduationYear] = useState("");
  const [gpa, setGpa] = useState("");
  const [coursework, setCoursework] = useState<string[]>([]);
  const [newCourse, setNewCourse] = useState("");

  const [bioHeadline, setBioHeadline] = useState("");
  const [clubs, setClubs] = useState<string[]>([]);
  const [newClub, setNewClub] = useState("");
  const [hobbies, setHobbies] = useState<string[]>([]);
  const [newHobby, setNewHobby] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [portfolioUrl, setPortfolioUrl] = useState("");
  const [resumeUrl, setResumeUrl] = useState("");
  const [showPublic, setShowPublic] = useState(true);

  // Activities state
  const [activities, setActivities] = useState<StudentActivity[]>([]);
  const [addingSection, setAddingSection] = useState<"academic" | "non_academic" | null>(null);
  const [actCategory, setActCategory] = useState("hackathon");
  const [actTitle, setActTitle] = useState("");
  const [actOrg, setActOrg] = useState("");
  const [actRole, setActRole] = useState("");
  const [actPeriod, setActPeriod] = useState("");
  const [actDesc, setActDesc] = useState("");
  const [actLink, setActLink] = useState("");

  const hydrate = (p: StudentProfileData) => {
    setCompleteness(p.completeness_pct);
    setInstitution(p.institution || "");
    setDegree(p.degree || "");
    setBranch(p.branch || "");
    setCurrentYear(p.current_year || "");
    setGraduationYear(p.graduation_year ? String(p.graduation_year) : "");
    setGpa(p.gpa || "");
    setCoursework(p.coursework || []);
    setBioHeadline(p.bio_headline || "");
    setClubs(p.clubs || []);
    setHobbies(p.hobbies || []);
    setGithubUrl(p.github_url || "");
    setLinkedinUrl(p.linkedin_url || "");
    setPortfolioUrl(p.portfolio_url || "");
    setResumeUrl(p.resume_url || "");
    setShowPublic(p.show_on_public_profile);
    setActivities(p.activities || []);
  };

  const loadData = useCallback(async () => {
    try {
      const [me, prof] = await Promise.all([api.me(), api.getStudentProfile()]);
      setUser(me);
      hydrate(prof);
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
        setError(msg || "Failed to load academic profile");
      }
    } finally {
      setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    loadData();
  }, [loadData, router]);

  const toggleTag = (list: string[], setList: (v: string[]) => void, tag: string) => {
    const exists = list.some((t) => t.toLowerCase() === tag.toLowerCase());
    if (exists) {
      setList(list.filter((t) => t.toLowerCase() !== tag.toLowerCase()));
    } else {
      setList([...list, tag]);
    }
  };

  const addCustomTag = (
    value: string,
    setValue: (s: string) => void,
    list: string[],
    setList: (v: string[]) => void
  ) => {
    const clean = value.trim();
    if (!clean) return;
    if (!list.some((t) => t.toLowerCase() === clean.toLowerCase())) {
      setList([...list, clean]);
    }
    setValue("");
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setToast(null);
    try {
      const saved = await api.saveStudentProfile({
        institution: institution || null,
        degree: degree || null,
        branch: branch || null,
        current_year: currentYear || null,
        graduation_year: graduationYear ? Number(graduationYear) : null,
        gpa: gpa || null,
        coursework,
        bio_headline: bioHeadline || null,
        clubs,
        hobbies,
        github_url: githubUrl || null,
        linkedin_url: linkedinUrl || null,
        portfolio_url: portfolioUrl || null,
        resume_url: resumeUrl || null,
        show_on_public_profile: showPublic,
      });
      hydrate(saved);
      setConfettiKey((k) => k + 1);
      setToast("Saved! Your academic & non-academic profile is updated ✨");
      setTimeout(() => setToast(null), 3500);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save profile");
    } finally {
      setSaving(false);
    }
  };

  const handleAddActivity = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!addingSection || !actTitle.trim()) return;
    setError(null);
    try {
      const created = await api.addStudentActivity({
        section: addingSection,
        category: actCategory,
        title: actTitle.trim(),
        organization: actOrg.trim() || undefined,
        role: actRole.trim() || undefined,
        period: actPeriod.trim() || undefined,
        description: actDesc.trim() || undefined,
        link_url: actLink.trim() || undefined,
      });
      setActivities((prev) => [created, ...prev]);
      setAddingSection(null);
      setActTitle("");
      setActOrg("");
      setActRole("");
      setActPeriod("");
      setActDesc("");
      setActLink("");
      setConfettiKey((k) => k + 1);
      const updated = await api.getStudentProfile();
      setCompleteness(updated.completeness_pct);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add highlight");
    }
  };

  const handleDeleteActivity = async (activityId: string) => {
    const prev = activities;
    setActivities((curr) => curr.filter((a) => a.id !== activityId));
    try {
      await api.deleteStudentActivity(activityId);
      const updated = await api.getStudentProfile();
      setCompleteness(updated.completeness_pct);
    } catch (err) {
      setActivities(prev);
      setError(err instanceof Error ? err.message : "Could not delete highlight");
    }
  };

  const academicItems = activities.filter((a) => a.section === "academic");
  const nonAcademicItems = activities.filter((a) => a.section === "non_academic");

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-slate-400">
        Loading student profile...
      </div>
    );
  }

  return (
    <div className="min-h-screen pb-16">
      <ConfettiBurst triggerKey={confettiKey} />
      <Navbar displayName={user?.display_name} />

      <main className="mx-auto max-w-6xl px-4 pt-8 sm:px-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4 animate-fade-up">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white flex items-center gap-2.5">
              <GraduationCap className="h-7 w-7 text-indigo-400" />
              Academic &amp; <span className="gradient-text">Non-Academic</span>
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Register your college info, coursework, clubs, hackathons, sports, and links in one student portfolio.
            </p>
          </div>

          <div className="flex items-center gap-3">
            {user?.is_public && user.public_username && (
              <a
                href={`/u/${user.public_username}`}
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-white/10"
              >
                View Public Portfolio
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            )}
          </div>
        </div>

        {/* Profile Completeness Bar */}
        <div className="glass-card rounded-2xl p-4 animate-fade-up">
          <div className="flex items-center justify-between text-xs mb-2">
            <span className="font-semibold text-white inline-flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-fuchsia-400" />
              Student Profile Completeness
            </span>
            <span className="font-bold text-indigo-300">{completeness}%</span>
          </div>
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-fuchsia-500 to-emerald-400 transition-all duration-500"
              style={{ width: `${completeness}%` }}
            />
          </div>
        </div>

        {toast && (
          <div className="animate-slide-in rounded-xl border border-emerald-400/35 bg-emerald-500/15 px-4 py-2.5 text-xs font-semibold text-emerald-200">
            {toast}
          </div>
        )}
        {error && (
          <div className="animate-pop-in rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSaveProfile} className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Academic Details Card */}
            <section className="glass-card rounded-2xl p-5 space-y-4 animate-fade-up">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-500/15 text-indigo-300 border border-indigo-400/25">
                  <GraduationCap className="h-4 w-4" />
                </span>
                <div>
                  <h2 className="text-base font-bold text-white">Academic Details</h2>
                  <p className="text-xs text-slate-400">College, degree, grades &amp; core subjects</p>
                </div>
              </div>

              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    College / University / School
                  </label>
                  <input
                    type="text"
                    value={institution}
                    onChange={(e) => setInstitution(e.target.value)}
                    placeholder="e.g. NIT Trichy / Stanford University"
                    className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">
                      Degree / Program
                    </label>
                    <input
                      type="text"
                      value={degree}
                      onChange={(e) => setDegree(e.target.value)}
                      placeholder="e.g. B.Tech / B.Sc"
                      className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">
                      Branch / Major
                    </label>
                    <input
                      type="text"
                      value={branch}
                      onChange={(e) => setBranch(e.target.value)}
                      placeholder="e.g. Computer Science"
                      className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">
                      Current Year
                    </label>
                    <select
                      value={currentYear}
                      onChange={(e) => setCurrentYear(e.target.value)}
                      className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-2.5 py-2 text-xs text-white focus:border-indigo-400 focus:outline-none"
                    >
                      <option value="">Select</option>
                      <option value="High School">High School</option>
                      <option value="1st Year">1st Year</option>
                      <option value="2nd Year">2nd Year</option>
                      <option value="3rd Year">3rd Year</option>
                      <option value="4th Year">4th Year</option>
                      <option value="Postgrad">Postgrad</option>
                      <option value="Graduate">Graduate</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">
                      Grad Year
                    </label>
                    <input
                      type="number"
                      min={1990}
                      max={2040}
                      value={graduationYear}
                      onChange={(e) => setGraduationYear(e.target.value)}
                      placeholder="2027"
                      className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">
                      CGPA / %
                    </label>
                    <input
                      type="text"
                      value={gpa}
                      onChange={(e) => setGpa(e.target.value)}
                      placeholder="9.0 / 10"
                      className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                    />
                  </div>
                </div>

                {/* Coursework chips */}
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Core Coursework
                  </label>
                  <div className="flex flex-wrap gap-1.5 mb-2">
                    {COURSEWORK_SUGGESTIONS.map((subj) => {
                      const active = coursework.some(
                        (c) => c.toLowerCase() === subj.toLowerCase()
                      );
                      return (
                        <button
                          key={subj}
                          type="button"
                          onClick={() => toggleTag(coursework, setCoursework, subj)}
                          className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition ${
                            active
                              ? "bg-indigo-500/25 border border-indigo-400/40 text-indigo-200"
                              : "border border-white/10 bg-white/5 text-slate-400 hover:text-white"
                          }`}
                        >
                          {active ? `✓ ${subj}` : `+ ${subj}`}
                        </button>
                      );
                    })}
                  </div>
                  {coursework.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mb-2">
                      {coursework.map((c) => (
                        <span
                          key={c}
                          className="inline-flex items-center gap-1 rounded-full bg-indigo-500/15 border border-indigo-400/30 px-2.5 py-0.5 text-[11px] text-indigo-200"
                        >
                          {c}
                          <button
                            type="button"
                            onClick={() => toggleTag(coursework, setCoursework, c)}
                            className="hover:text-white"
                          >
                            <X className="h-3 w-3" />
                          </button>
                        </span>
                      ))}
                    </div>
                  )}
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={newCourse}
                      onChange={(e) => setNewCourse(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          addCustomTag(newCourse, setNewCourse, coursework, setCoursework);
                        }
                      }}
                      placeholder="Add custom subject..."
                      className="flex-1 rounded-xl border border-white/10 bg-slate-950/80 px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() =>
                        addCustomTag(newCourse, setNewCourse, coursework, setCoursework)
                      }
                      className="rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs text-white hover:bg-white/10"
                    >
                      Add
                    </button>
                  </div>
                </div>
              </div>
            </section>

            {/* Non-Academic Details Card */}
            <section className="glass-card rounded-2xl p-5 space-y-4 animate-fade-up">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-fuchsia-500/15 text-fuchsia-300 border border-fuchsia-400/25">
                  <Heart className="h-4 w-4" />
                </span>
                <div>
                  <h2 className="text-base font-bold text-white">Non-Academic &amp; Links</h2>
                  <p className="text-xs text-slate-400">
                    Clubs, hobbies, sports &amp; portfolio links
                  </p>
                </div>
              </div>

              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Bio Headline
                  </label>
                  <input
                    type="text"
                    value={bioHeadline}
                    onChange={(e) => setBioHeadline(e.target.value)}
                    placeholder="e.g. Competitive programmer · Open source contributor · Chess player"
                    className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                  />
                </div>

                {/* Clubs */}
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Clubs &amp; Societies
                  </label>
                  {clubs.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mb-2">
                      {clubs.map((c) => (
                        <span
                          key={c}
                          className="inline-flex items-center gap-1 rounded-full bg-fuchsia-500/15 border border-fuchsia-400/30 px-2.5 py-0.5 text-[11px] text-fuchsia-200"
                        >
                          <Users className="h-3 w-3" />
                          {c}
                          <button
                            type="button"
                            onClick={() => toggleTag(clubs, setClubs, c)}
                            className="hover:text-white"
                          >
                            <X className="h-3 w-3" />
                          </button>
                        </span>
                      ))}
                    </div>
                  )}
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={newClub}
                      onChange={(e) => setNewClub(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          addCustomTag(newClub, setNewClub, clubs, setClubs);
                        }
                      }}
                      placeholder="e.g. Coding Club, GDG, Robotics Society..."
                      className="flex-1 rounded-xl border border-white/10 bg-slate-950/80 px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => addCustomTag(newClub, setNewClub, clubs, setClubs)}
                      className="rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs text-white hover:bg-white/10"
                    >
                      Add
                    </button>
                  </div>
                </div>

                {/* Hobbies */}
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Sports, Hobbies &amp; Interests
                  </label>
                  <div className="flex flex-wrap gap-1.5 mb-2">
                    {HOBBY_SUGGESTIONS.map((h) => {
                      const active = hobbies.some((x) => x.toLowerCase() === h.toLowerCase());
                      return (
                        <button
                          key={h}
                          type="button"
                          onClick={() => toggleTag(hobbies, setHobbies, h)}
                          className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition ${
                            active
                              ? "bg-cyan-500/25 border border-cyan-400/40 text-cyan-200"
                              : "border border-white/10 bg-white/5 text-slate-400 hover:text-white"
                          }`}
                        >
                          {active ? `✓ ${h}` : `+ ${h}`}
                        </button>
                      );
                    })}
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={newHobby}
                      onChange={(e) => setNewHobby(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          addCustomTag(newHobby, setNewHobby, hobbies, setHobbies);
                        }
                      }}
                      placeholder="Add custom hobby or sport..."
                      className="flex-1 rounded-xl border border-white/10 bg-slate-950/80 px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => addCustomTag(newHobby, setNewHobby, hobbies, setHobbies)}
                      className="rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs text-white hover:bg-white/10"
                    >
                      Add
                    </button>
                  </div>
                </div>

                {/* Links */}
                <div className="grid grid-cols-2 gap-2.5">
                  <input
                    type="url"
                    value={githubUrl}
                    onChange={(e) => setGithubUrl(e.target.value)}
                    placeholder="GitHub URL (https://...)"
                    className="rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                  />
                  <input
                    type="url"
                    value={linkedinUrl}
                    onChange={(e) => setLinkedinUrl(e.target.value)}
                    placeholder="LinkedIn URL (https://...)"
                    className="rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                  />
                  <input
                    type="url"
                    value={portfolioUrl}
                    onChange={(e) => setPortfolioUrl(e.target.value)}
                    placeholder="Portfolio URL (https://...)"
                    className="rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                  />
                  <input
                    type="url"
                    value={resumeUrl}
                    onChange={(e) => setResumeUrl(e.target.value)}
                    placeholder="Resume PDF URL (https://...)"
                    className="rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
                  />
                </div>
              </div>
            </section>
          </div>

          {/* Save bar */}
          <div className="glass-card rounded-2xl p-4 flex flex-wrap items-center justify-between gap-4">
            <label className="inline-flex items-center gap-2 text-xs text-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={showPublic}
                onChange={(e) => setShowPublic(e.target.checked)}
                className="accent-indigo-500 h-4 w-4"
              />
              <Globe className="h-3.5 w-3.5 text-cyan-300" />
              Show academic &amp; non-academic details on my public profile
            </label>

            <button
              type="submit"
              disabled={saving}
              className="btn-neon inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
            >
              <Save className="h-4 w-4" />
              {saving ? "Saving..." : "Save Profile Details"}
            </button>
          </div>
        </form>

        {/* Academic & Non-Academic Achievements / Activities */}
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Academic Highlights */}
          <section className="glass-card rounded-2xl p-5 space-y-4 animate-fade-up">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Award className="h-4 w-4 text-amber-300" />
                <h2 className="text-base font-bold text-white">Academic Highlights</h2>
              </div>
              <button
                type="button"
                onClick={() => {
                  setAddingSection("academic");
                  setActCategory("dean_list");
                }}
                className="inline-flex items-center gap-1 rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-white hover:bg-white/10"
              >
                <Plus className="h-3.5 w-3.5" />
                Add Academic
              </button>
            </div>

            {academicItems.length === 0 ? (
              <p className="text-xs text-slate-400">
                Add scholarships, Dean&apos;s list honors, research papers, or certifications.
              </p>
            ) : (
              <div className="space-y-2.5">
                {academicItems.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border border-white/10 bg-slate-950/60 p-3.5 flex items-start justify-between gap-3"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-semibold text-white">{item.title}</span>
                        <span className="rounded-full bg-indigo-500/15 px-2 py-0.5 text-[10px] capitalize text-indigo-300">
                          {item.category.replace("_", " ")}
                        </span>
                      </div>
                      {(item.organization || item.period) && (
                        <div className="text-xs text-slate-400 mt-0.5">
                          {[item.organization, item.role, item.period].filter(Boolean).join(" · ")}
                        </div>
                      )}
                      {item.description && (
                        <p className="text-xs text-slate-300 mt-1">{item.description}</p>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDeleteActivity(item.id)}
                      className="text-slate-500 hover:text-rose-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Non-Academic Highlights */}
          <section className="glass-card rounded-2xl p-5 space-y-4 animate-fade-up">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Trophy className="h-4 w-4 text-fuchsia-300" />
                <h2 className="text-base font-bold text-white">Extracurriculars &amp; Hackathons</h2>
              </div>
              <button
                type="button"
                onClick={() => {
                  setAddingSection("non_academic");
                  setActCategory("hackathon");
                }}
                className="inline-flex items-center gap-1 rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-white hover:bg-white/10"
              >
                <Plus className="h-3.5 w-3.5" />
                Add Non-Academic
              </button>
            </div>

            {nonAcademicItems.length === 0 ? (
              <p className="text-xs text-slate-400">
                Add hackathons, club leadership, sports medals, volunteering, or creative projects.
              </p>
            ) : (
              <div className="space-y-2.5">
                {nonAcademicItems.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border border-white/10 bg-slate-950/60 p-3.5 flex items-start justify-between gap-3"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-semibold text-white">{item.title}</span>
                        <span className="rounded-full bg-fuchsia-500/15 px-2 py-0.5 text-[10px] capitalize text-fuchsia-300">
                          {item.category.replace("_", " ")}
                        </span>
                      </div>
                      {(item.organization || item.role || item.period) && (
                        <div className="text-xs text-slate-400 mt-0.5">
                          {[item.organization, item.role, item.period].filter(Boolean).join(" · ")}
                        </div>
                      )}
                      {item.description && (
                        <p className="text-xs text-slate-300 mt-1">{item.description}</p>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDeleteActivity(item.id)}
                      className="text-slate-500 hover:text-rose-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>

        {/* Add Highlight Modal */}
        {addingSection && (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm"
            onClick={(e) => {
              if (e.target === e.currentTarget) setAddingSection(null);
            }}
          >
            <div className="glass-card animate-pop-in w-full max-w-md rounded-2xl p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-white">
                  {addingSection === "academic"
                    ? "Add Academic Highlight"
                    : "Add Non-Academic Activity"}
                </h3>
                <button
                  type="button"
                  onClick={() => setAddingSection(null)}
                  className="text-slate-400 hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <form onSubmit={handleAddActivity} className="space-y-3">
                <select
                  value={actCategory}
                  onChange={(e) => setActCategory(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white"
                >
                  {(addingSection === "academic"
                    ? ACADEMIC_CATEGORIES
                    : NON_ACADEMIC_CATEGORIES
                  ).map((cat) => (
                    <option key={cat.value} value={cat.value}>
                      {cat.label}
                    </option>
                  ))}
                </select>

                <input
                  type="text"
                  required
                  value={actTitle}
                  onChange={(e) => setActTitle(e.target.value)}
                  placeholder="Title (e.g. SIH Winner / Dean's List / Football Captain)"
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm text-white"
                />

                <div className="grid grid-cols-2 gap-2.5">
                  <input
                    type="text"
                    value={actOrg}
                    onChange={(e) => setActOrg(e.target.value)}
                    placeholder="Organization / Event"
                    className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white"
                  />
                  <input
                    type="text"
                    value={actRole}
                    onChange={(e) => setActRole(e.target.value)}
                    placeholder="Role / Award"
                    className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white"
                  />
                </div>

                <div className="grid grid-cols-2 gap-2.5">
                  <input
                    type="text"
                    value={actPeriod}
                    onChange={(e) => setActPeriod(e.target.value)}
                    placeholder="Year / Period (e.g. 2026)"
                    className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white"
                  />
                  <input
                    type="url"
                    value={actLink}
                    onChange={(e) => setActLink(e.target.value)}
                    placeholder="Certificate / Proof URL"
                    className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white"
                  />
                </div>

                <textarea
                  rows={2}
                  value={actDesc}
                  onChange={(e) => setActDesc(e.target.value)}
                  placeholder="Short description (optional)"
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white"
                />

                <div className="flex justify-end gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => setAddingSection(null)}
                    className="rounded-xl border border-white/15 px-4 py-2 text-xs text-slate-300"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="btn-neon rounded-xl px-4 py-2 text-xs font-semibold text-white"
                  >
                    Save Highlight
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
