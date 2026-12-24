import type {
  AuthResponse,
  CreateGoalPayload,
  CreateStudentActivityPayload,
  CreateTaskPayload,
  DailyTask,
  DailyTaskListResponse,
  DashboardData,
  DsaSheetDetail,
  DsaSheetItem,
  DsaSheetReader,
  DsaSheetSummary,
  GenerateRoadmapPayload,
  GoalItem,
  PlatformAccount,
  RefreshAccountResponse,
  StudentActivity,
  StudentProfileData,
  StudentProfileUpsertPayload,
  SupportedPlatform,
  TaskTemplate,
  UpcomingContest,
  UpdateTaskPayload,
  UserProfile,
  UserRoadmap,
  VerifyAccountResponse,
} from "@/types/api";

function getApiBase(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL;
  }
  if (
    typeof window !== "undefined" &&
    window.location.hostname !== "localhost" &&
    window.location.hostname !== "127.0.0.1"
  ) {
    return "/api/v1";
  }
  return "http://localhost:8000/api/v1";
}

const TOKEN_KEY = "codetrack_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  if (typeof window !== "undefined") {
    window.localStorage.setItem(TOKEN_KEY, token);
  }
}

export function clearToken(): void {
  if (typeof window !== "undefined") {
    window.localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function isAuthError(err: unknown): boolean {
  if (err instanceof ApiError && err.status === 401) {
    return true;
  }
  const msg = err instanceof Error ? err.message.toLowerCase() : "";
  return (
    msg.includes("authentication") ||
    msg.includes("token") ||
    msg.includes("user not found") ||
    msg.includes("session expired")
  );
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json");
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${getApiBase()}${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });

  if (res.status === 204) {
    return undefined as T;
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && token && !path.startsWith("/auth/login")) {
      clearToken();
    }
    const message =
      typeof data?.detail === "string"
        ? data.detail
        : `Request failed (${res.status})`;
    throw new ApiError(message, res.status);
  }
  return data as T;
}

export const api = {
  register(email: string, password: string, display_name: string) {
    return request<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, display_name }),
    });
  },
  login(email: string, password: string) {
    return request<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },
  googleLogin(id_token: string) {
    return request<AuthResponse>("/auth/google", {
      method: "POST",
      body: JSON.stringify({ id_token }),
    });
  },
  me() {
    return request<UserProfile>("/auth/me");
  },
  getDashboard() {
    return request<DashboardData>("/dashboard");
  },
  getPublicProfile(username: string) {
    return request<DashboardData>(`/public/${encodeURIComponent(username)}`);
  },
  listAccounts() {
    return request<PlatformAccount[]>("/accounts");
  },
  linkAccount(platform: SupportedPlatform, username: string) {
    return request<PlatformAccount>("/accounts/link", {
      method: "POST",
      body: JSON.stringify({ platform, username }),
    });
  },
  verifyAccount(accountId: string) {
    return request<VerifyAccountResponse>(`/accounts/${accountId}/verify`, {
      method: "POST",
    });
  },
  refreshAccount(accountId: string) {
    return request<RefreshAccountResponse>(`/accounts/${accountId}/refresh`, {
      method: "POST",
    });
  },
  unlinkAccount(accountId: string) {
    return request<void>(`/accounts/${accountId}`, {
      method: "DELETE",
    });
  },
  updateTimezone(timezone: string) {
    return request<UserProfile>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ timezone }),
    });
  },
  updateProfile(payload: {
    display_name?: string;
    public_username?: string;
    is_public?: boolean;
    timezone?: string;
  }) {
    return request<UserProfile>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
  getUpcomingContests(platform?: string) {
    const query = platform ? `?platform=${encodeURIComponent(platform)}` : "";
    return request<UpcomingContest[]>(`/contests/upcoming${query}`);
  },
  refreshUpcomingContests() {
    return request<{ synced: number }>("/contests/upcoming/refresh", {
      method: "POST",
    });
  },
  getContestReminderPreferences() {
    return request<import("@/types/api").ContestReminderPreferences>(
      "/contests/reminders/preferences"
    );
  },
  updateContestReminderPreferences(payload: {
    enabled: boolean;
    lead_minutes: 30 | 60;
    platforms: SupportedPlatform[];
    auto_remind_all: boolean;
  }) {
    return request<import("@/types/api").ContestReminderPreferences>(
      "/contests/reminders/preferences",
      {
        method: "PUT",
        body: JSON.stringify(payload),
      }
    );
  },
  toggleContestReminder(
    externalId: string,
    payload: { subscribe: boolean; lead_minutes?: 30 | 60 }
  ) {
    return request<import("@/types/api").ContestRemindToggleResponse>(
      `/contests/${encodeURIComponent(externalId)}/remind`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },
  sendTestContestReminder() {
    return request<import("@/types/api").ContestReminderTestResponse>(
      "/contests/reminders/test",
      {
        method: "POST",
      }
    );
  },
  sendChatMessage(
    messages: import("@/types/api").ChatMessage[],
    currentPage?: string
  ) {
    return request<import("@/types/api").ChatReplyResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({
        messages,
        current_page: currentPage || undefined,
      }),
    });
  },
  getGoals() {
    return request<GoalItem[]>("/goals");
  },
  createGoal(payload: CreateGoalPayload) {
    return request<GoalItem>("/goals", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  deleteGoal(goalId: string) {
    return request<void>(`/goals/${goalId}`, {
      method: "DELETE",
    });
  },
  getTaskTemplates() {
    return request<TaskTemplate[]>("/task-templates");
  },
  getTasks(date?: string) {
    const query = date ? `?date=${encodeURIComponent(date)}` : "";
    return request<DailyTaskListResponse>(`/tasks${query}`);
  },
  createTask(payload: CreateTaskPayload) {
    return request<DailyTask>("/tasks", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  updateTask(taskId: string, payload: UpdateTaskPayload) {
    return request<DailyTask>(`/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
  deleteTask(taskId: string, scope: "instance" | "series" = "instance") {
    return request<void>(`/tasks/${taskId}?scope=${scope}`, {
      method: "DELETE",
    });
  },
  listSheets() {
    return request<DsaSheetSummary[]>("/sheets");
  },
  createSheet(url: string, title?: string) {
    return request<DsaSheetDetail>("/sheets", {
      method: "POST",
      body: JSON.stringify({ url, title: title || undefined }),
    });
  },
  getSheet(sheetId: string) {
    return request<DsaSheetDetail>(`/sheets/${sheetId}`);
  },
  getSheetReader(sheetId: string) {
    return request<DsaSheetReader>(`/sheets/${sheetId}/reader`);
  },
  addSheetItem(
    sheetId: string,
    payload: {
      title: string;
      problem_url?: string;
      topic?: string;
      difficulty?: "easy" | "medium" | "hard" | "unknown";
    }
  ) {
    return request<DsaSheetItem>(`/sheets/${sheetId}/items`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  toggleSheetItem(sheetId: string, itemId: string, completed: boolean) {
    return request<DsaSheetItem>(`/sheets/${sheetId}/items/${itemId}`, {
      method: "PATCH",
      body: JSON.stringify({ completed }),
    });
  },
  syncSheetSolved(sheetId: string) {
    return request<{ matched: number }>(`/sheets/${sheetId}/sync-solved`, {
      method: "POST",
    });
  },
  deleteSheet(sheetId: string) {
    return request<void>(`/sheets/${sheetId}`, {
      method: "DELETE",
    });
  },
  getStudentProfile() {
    return request<StudentProfileData>("/student-profile");
  },
  saveStudentProfile(payload: StudentProfileUpsertPayload) {
    return request<StudentProfileData>("/student-profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },
  addStudentActivity(payload: CreateStudentActivityPayload) {
    return request<StudentActivity>("/student-profile/activities", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  deleteStudentActivity(activityId: string) {
    return request<void>(`/student-profile/activities/${activityId}`, {
      method: "DELETE",
    });
  },
  getRoadmaps() {
    return request<UserRoadmap[]>("/roadmap");
  },
  generateRoadmap(payload: GenerateRoadmapPayload) {
    return request<UserRoadmap>("/roadmap/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  toggleRoadmapTopic(
    roadmapId: string,
    stageIndex: number,
    topicIndex: number,
    completed: boolean
  ) {
    return request<UserRoadmap>(`/roadmap/${roadmapId}/progress`, {
      method: "PATCH",
      body: JSON.stringify({
        stage_index: stageIndex,
        topic_index: topicIndex,
        completed,
      }),
    });
  },
  deleteRoadmap(roadmapId: string) {
    return request<void>(`/roadmap/${roadmapId}`, {
      method: "DELETE",
    });
  },
};
