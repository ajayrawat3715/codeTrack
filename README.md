# CodeTrack

CodeTrack aggregates a programmer's competitive programming progress from **Codeforces**, **LeetCode**, **AtCoder**, and **CodeChef** into a single dashboard backed by daily snapshots, alongside a timezone-aware **Daily To-Do** tracker, **Topic Analytics**, **Upcoming Contests Calendar**, **Weekly Goals**, and **Public Shareable Profiles**.

## Key Features
- **Public data only**: Users link public handles and verify ownership by adding a generated code (`codetrack-xxxxxxxx`) to their public bio/profile. Passwords for external platforms are never requested.
- **Database-first reads**: Dashboard and contest views read persisted snapshots/caches—never triggering unthrottled live scrapes on page load.
- **Background daily snapshots**: Celery Beat + Worker (with Redis rate limiting, exponential backoff, and caching) refresh verified profiles daily. When Redis/Docker is unavailable locally, an automatic in-process fallback scheduler handles background refreshes and recurring tasks.
- **Graceful failure**: If an upstream platform is down or rate-limits requests, the dashboard serves the last known snapshot with a `Last updated` timestamp and a warning badge.
- **Unified analytics**:
  - Total solved problems across platforms
  - Easy / Medium / Hard breakdown (`Codeforces & AtCoder <1200 -> Easy`, `1200–1799 -> Medium`, `>=1800 -> Hard`)
  - Per-platform contest rating chart over time
  - 12-month activity heatmap & current/longest streaks
  - Topic-wise strength/weakness breakdown from problem tags
- **Daily To-Do**: Presets and custom tasks (one-time or recurring daily in the user's timezone), optimistic UI updates, progress bar, daily completion streak, and automatic progress updates when snapshots record new solves today.
- **DSA Sheets**: Paste any public DSA sheet URL (Google Sheets, GitHub Markdown, web sheets) to open inside CodeTrack via an interactive checklist or in-app embed, with auto-matching against synced Codeforces/LeetCode/AtCoder solves.
- **Academic & Non-Academic Profile**: Register college, degree, branch, CGPA, coursework, clubs, hobbies, hackathons, awards, and portfolio links, with optional showcase on `/u/<username>`.
- **Upcoming Contests & Goals**: Cached upcoming contests (`clist.by` API v4 or direct public endpoints across Codeforces, LeetCode, AtCoder, and CodeChef), weekly/rating/streak goals with optional email/push reminders, and shareable `/u/<username>` profiles.

---

## Setup

### Option A: Docker Compose (Full Stack: Postgres + Redis + Celery + FastAPI + Next.js)
```bash
cp .env.example .env
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API & Swagger docs: `http://localhost:8000/docs`

SQL migrations in `backend/migrations/` (`001`–`006`) are automatically applied on first PostgreSQL startup.

### Option B: Local Development (No Docker/Postgres/Redis required)
1. **Backend**
   ```bash
   cd backend
   python3.13 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```
   By default without `.env`, the backend uses `sqlite+aiosqlite:///./codetrack.db` and the local async background scheduler.

2. **Frontend**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Open `http://localhost:3000`.

### Running Tests
```bash
cd backend
pytest
```

---

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite+aiosqlite:///./codetrack.db` | Async SQLAlchemy URL (`postgresql+asyncpg://...` in Docker/prod) |
| `REDIS_URL` | unset | Redis URL for Celery broker + distributed rate limiting |
| `USE_LOCAL_SCHEDULER` | `true` | Enables in-process daily fallback scheduler when `REDIS_URL` is unset |
| `JWT_SECRET` | dev secret | HS256 signing secret (must be changed in production) |
| `GOOGLE_CLIENT_ID` | unset | Google OAuth client ID used to verify `aud` claim on `/auth/google` |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated allowed origins |
| `SYNC_CACHE_TTL_SECONDS` | `3600` | Cooldown window preventing duplicate syncs |
| `STALE_AFTER_HOURS` | `26` | Marks snapshots as stale if older than this threshold |
| `CLIST_API_USERNAME` / `CLIST_API_KEY` | unset | Optional credentials for unified `clist.by` contest calendar |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM` | unset | Optional SMTP config for weekly goal email reminders |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000/api/v1` | Backend API URL for Next.js frontend |

---

## API Examples

- **Register**: `POST /api/v1/auth/register`
  ```json
  { "email": "ada@example.com", "password": "strongpassword", "display_name": "Ada" }
  ```
- **Link Handle**: `POST /api/v1/accounts/link`
  ```json
  { "platform": "codeforces", "username": "tourist" }
  ```
- **Verify Ownership**: `POST /api/v1/accounts/{account_id}/verify`
- **Dashboard (DB-only)**: `GET /api/v1/dashboard`
- **Daily To-Do**: `GET /api/v1/task-templates`, `GET/POST /api/v1/tasks`, `PATCH/DELETE /api/v1/tasks/{task_id}`
- **DSA Sheets**: `GET/POST /api/v1/sheets`, `GET/DELETE /api/v1/sheets/{sheet_id}`, `POST /api/v1/sheets/{sheet_id}/items`, `PATCH /api/v1/sheets/{sheet_id}/items/{item_id}`, `POST /api/v1/sheets/{sheet_id}/sync-solved`
- **Student Academic Profile**: `GET/PUT /api/v1/student-profile`, `POST/DELETE /api/v1/student-profile/activities`
- **Upcoming Contests**: `GET /api/v1/contests/upcoming`, `POST /api/v1/contests/upcoming/refresh`
- **Goals & Push Subscribe**: `GET/POST/DELETE /api/v1/goals`, `POST /api/v1/goals/push-subscribe`
- **Public Profile**: `GET /api/v1/public/{public_username}`

---

## Known Limitations
- **LeetCode GraphQL stability**: LeetCode does not publish an official versioned public API. All GraphQL queries are isolated inside `backend/app/adapters/leetcode.py`. Additionally, `recentAcSubmissionList` returns only the ~20 most recent accepted problems, while the 365-day heatmap comes from `submissionCalendar` counts.
- **CodeChef public stats**: CodeChef's public profile page reports total solved count without per-difficulty tags and may return HTTP 403/429 under heavy traffic; failures gracefully fall back to cached snapshots.
- **AtCoder submissions**: Depends on the community Kenkoooo AtCoder Problems API alongside official `atcoder.jp` profile and `/history/json` endpoints.
- **Codeforces bio verification & cap**: Verification checks `firstName`, `lastName`, `organization`, and `city` from `user.info`; `user.status` fetches up to `10,000` recent submissions per sync.
- **Unified contests without `clist.by` key**: Falls back to Codeforces' unauthenticated `contest.list` endpoint when `CLIST_API_USERNAME`/`CLIST_API_KEY` are unset.
