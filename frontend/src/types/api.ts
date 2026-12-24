export interface UserProfile {
  id: string;
  email: string;
  display_name: string;
  public_username: string | null;
  is_public: boolean;
  avatar_url: string | null;
  timezone: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export type SupportedPlatform = "codeforces" | "leetcode" | "codechef" | "atcoder";

export interface PlatformAccount {
  id: string;
  platform: SupportedPlatform | string;
  username: string;
  verified: boolean;
  verification_code: string | null;
  verification_expires_at: string | null;
  verified_at: string | null;
  sync_status: "pending" | "ok" | "stale" | "error";
  last_synced_at: string | null;
  last_attempted_at: string | null;
  last_error: string | null;
  consecutive_failures: number;
  verification_instructions?: string | null;
}

export interface VerifyAccountResponse {
  verified: boolean;
  message: string;
  account: PlatformAccount;
}

export interface RefreshAccountResponse {
  queued: boolean;
  message: string;
  account: PlatformAccount;
}

export interface DifficultySummary {
  easy: number;
  medium: number;
  hard: number;
  unknown: number;
  total: number;
  codeforces_mapping_note: string;
}

export interface PlatformStatusCard {
  account_id: string;
  platform: string;
  username: string;
  verified: boolean;
  solved_count: number;
  rating: number | null;
  max_rating: number | null;
  sync_status: "pending" | "ok" | "stale" | "error";
  is_stale: boolean;
  last_synced_at: string | null;
  last_error: string | null;
}

export interface ContestPoint {
  contest_name: string;
  date: string;
  rating: number | null;
  rating_change: number;
  rank: number | null;
}

export interface PlatformRatingSeries {
  platform: string;
  username: string;
  current_rating: number | null;
  max_rating: number | null;
  history: ContestPoint[];
}

export interface HeatmapDay {
  date: string;
  count: number;
}

export interface StreakSummary {
  current_streak: number;
  longest_streak: number;
}

export interface RecentSubmissionItem {
  platform: string;
  problem_id: string;
  problem_title: string | null;
  problem_url: string | null;
  difficulty: string;
  platform_rating: number | null;
  tags: string[];
  solved_at: string;
}

export interface TopicStat {
  tag: string;
  solved_count: number;
  easy_count: number;
  medium_count: number;
  hard_count: number;
  avg_rating: number | null;
  strength: "strong" | "developing" | "weak";
}

export interface DashboardData {
  total_solved: number;
  difficulty_breakdown: DifficultySummary;
  platforms: PlatformStatusCard[];
  rating_series: PlatformRatingSeries[];
  heatmap: HeatmapDay[];
  streaks: StreakSummary;
  recent_submissions: RecentSubmissionItem[];
  topic_analytics: TopicStat[];
  student_profile?: StudentProfileData | null;
}

export interface UpcomingContest {
  id: string;
  external_id: string;
  platform: string;
  name: string;
  url: string;
  start_time: string;
  end_time: string;
  duration_seconds: number;
  reminder_active?: boolean;
  reminder_status?: string | null;
  reminder_lead_minutes?: number | null;
}

export interface ContestReminderPreferences {
  enabled: boolean;
  lead_minutes: 30 | 60;
  platforms: SupportedPlatform[];
  auto_remind_all: boolean;
  registered_email: string;
  email_configured: boolean;
  supports_exact_scheduling: boolean;
}

export interface ContestRemindToggleResponse {
  external_id: string;
  reminder_active: boolean;
  status: string | null;
  lead_minutes: number | null;
  scheduled_for: string | null;
}

export interface ContestReminderTestResponse {
  sent: boolean;
  email: string;
  message: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ChatReplyResponse {
  reply: string;
  used_personal_stats: boolean;
}

export interface GoalItem {
  id: string;
  title: string;
  goal_type: string;
  platform: string | null;
  target: number;
  period: string;
  progress: number;
  period_start: string;
  period_end: string | null;
  reminder_enabled: boolean;
  reminder_channel: string | null;
  status: string;
}

export interface CreateGoalPayload {
  title: string;
  goal_type: "problems_solved" | "rating_target" | "streak_days";
  platform?: SupportedPlatform | null;
  target: number;
  period: "daily" | "weekly" | "monthly" | "custom";
  reminder_enabled: boolean;
  reminder_channel?: "email" | "push" | "both" | null;
}

export interface DsaSheetItem {
  id: string;
  title: string;
  problem_url: string | null;
  topic: string;
  difficulty: string;
  platform: string | null;
  completed: boolean;
  completed_at: string | null;
  position: number;
}

export interface DsaSheetSummary {
  id: string;
  title: string;
  source_url: string;
  embed_url: string;
  import_status: "parsed" | "embed_only" | "error" | string;
  last_error: string | null;
  completed_count: number;
  total_count: number;
  created_at: string;
}

export interface DsaSheetDetail extends DsaSheetSummary {
  items: DsaSheetItem[];
}

export interface DsaSheetReader {
  sheet_id: string;
  title: string;
  source_url: string;
  embed_url: string;
  can_iframe: boolean;
  content_kind: "iframe" | "reader" | "markdown" | "unavailable";
  reader_html: string | null;
}

export interface StudentActivity {
  id: string;
  section: "academic" | "non_academic" | string;
  category: string;
  title: string;
  organization: string | null;
  role: string | null;
  period: string | null;
  description: string | null;
  link_url: string | null;
  created_at: string;
}

export interface StudentProfileData {
  institution: string | null;
  degree: string | null;
  branch: string | null;
  current_year: string | null;
  graduation_year: number | null;
  gpa: string | null;
  coursework: string[];
  bio_headline: string | null;
  clubs: string[];
  hobbies: string[];
  github_url: string | null;
  linkedin_url: string | null;
  portfolio_url: string | null;
  resume_url: string | null;
  show_on_public_profile: boolean;
  completeness_pct: number;
  activities: StudentActivity[];
}

export interface StudentProfileUpsertPayload {
  institution?: string | null;
  degree?: string | null;
  branch?: string | null;
  current_year?: string | null;
  graduation_year?: number | null;
  gpa?: string | null;
  coursework: string[];
  bio_headline?: string | null;
  clubs: string[];
  hobbies: string[];
  github_url?: string | null;
  linkedin_url?: string | null;
  portfolio_url?: string | null;
  resume_url?: string | null;
  show_on_public_profile: boolean;
}

export interface CreateStudentActivityPayload {
  section: "academic" | "non_academic";
  category: string;
  title: string;
  organization?: string;
  role?: string;
  period?: string;
  description?: string;
  link_url?: string;
}

export interface TaskTemplate {
  id: string;
  preset_key: string | null;
  title: string;
  description: string | null;
  category: string;
  platform: string | null;
  auto_track_rule:
    | "manual"
    | "leetcode_daily_solve"
    | "codeforces_daily_solve"
    | "atcoder_daily_solve"
    | "codechef_daily_solve"
    | string;
  target_count: number;
  is_system_preset: boolean;
  is_active: boolean;
}

export interface DailyTask {
  id: string;
  template_id: string | null;
  task_date: string;
  title: string;
  category: string;
  platform: string | null;
  auto_track_rule: string;
  target_count: number;
  progress_count: number;
  is_recurring: boolean;
  completed: boolean;
  completed_at: string | null;
  auto_completed: boolean;
  created_at: string;
}

export interface DailyTaskListResponse {
  date: string;
  timezone: string;
  tasks: DailyTask[];
  completed_count: number;
  total_count: number;
  daily_streak: number;
}

export interface CreateTaskPayload {
  template_id?: string;
  preset_key?: string;
  title?: string;
  category?: "solve" | "upsolve" | "revise" | "editorial" | "contest" | "custom";
  platform?: SupportedPlatform | null;
  auto_track_rule?:
    | "manual"
    | "leetcode_daily_solve"
    | "codeforces_daily_solve"
    | "atcoder_daily_solve"
    | "codechef_daily_solve";
  target_count?: number;
  is_recurring?: boolean;
  task_date?: string;
}

export interface UpdateTaskPayload {
  completed?: boolean;
  progress_count?: number;
  title?: string;
  target_count?: number;
}

export type RoadmapLevel = "beginner" | "intermediate" | "advanced";

export interface RoadmapStage {
  title: string;
  weeks: number;
  topics: string[];
  project: string;
}

export interface UserRoadmap {
  id: string;
  field: string;
  level: RoadmapLevel | string;
  hours_per_week: number;
  stages: RoadmapStage[];
  completed_topic_keys: string[];
  completed_count: number;
  total_topics: number;
  progress_pct: number;
  targeted_topics: string[];
  used_cp_stats: boolean;
  generation_source: "llm" | "cache" | string;
  created_at: string;
  updated_at: string;
}

export interface GenerateRoadmapPayload {
  field: string;
  level: RoadmapLevel;
  hours_per_week: number;
}
