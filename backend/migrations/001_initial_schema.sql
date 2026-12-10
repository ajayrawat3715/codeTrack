-- CodeTrack Migration 001: Core MVP Schema (PostgreSQL 15+)
-- Supports:
--   - Email + Google OAuth authentication & Phase 2 public shareable profiles
--   - Platform account linking with bio-code verification & sync health tracking
--   - Daily snapshots (idempotent per account + date)
--   - Normalized problem submissions with tag array indexing (Phase 2 analytics)
--   - Daily activity counts for 12-month heatmap & streaks across platforms
--   - Contest rating history
--   - User goals (MVP schema + Phase 2 reminder fields)

BEGIN;

-- Automatically keep updated_at current on row updates
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ---------------------------------------------------------------------------
-- 1. users
-- ---------------------------------------------------------------------------
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           TEXT NOT NULL UNIQUE CHECK (email = lower(email)),
    password_hash   TEXT,
    google_sub      TEXT UNIQUE,
    display_name    TEXT NOT NULL CHECK (char_length(trim(display_name)) > 0),
    public_username TEXT UNIQUE CHECK (
        public_username IS NULL
        OR public_username ~ '^[a-z0-9_-]{3,32}$'
    ),
    is_public       BOOLEAN NOT NULL DEFAULT FALSE,
    avatar_url      TEXT,
    timezone        TEXT NOT NULL DEFAULT 'UTC',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Every account must authenticate via password, Google OAuth, or both
    CONSTRAINT chk_users_auth_method CHECK (
        password_hash IS NOT NULL OR google_sub IS NOT NULL
    )
);

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- 2. platform_accounts
-- ---------------------------------------------------------------------------
CREATE TABLE platform_accounts (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id               UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    platform              TEXT NOT NULL CHECK (
        platform IN ('codeforces', 'leetcode', 'codechef', 'atcoder')
    ),
    username              TEXT NOT NULL CHECK (char_length(trim(username)) > 0),

    -- Ownership verification via generated code in platform bio/name
    verified              BOOLEAN NOT NULL DEFAULT FALSE,
    verification_code     TEXT,
    verification_expires_at TIMESTAMPTZ,
    verified_at           TIMESTAMPTZ,

    -- Sync health & graceful failure tracking
    sync_status           TEXT NOT NULL DEFAULT 'pending' CHECK (
        sync_status IN ('pending', 'ok', 'stale', 'error')
    ),
    last_synced_at        TIMESTAMPTZ,
    last_attempted_at     TIMESTAMPTZ,
    last_error            TEXT,
    consecutive_failures  INT NOT NULL DEFAULT 0 CHECK (consecutive_failures >= 0),

    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- One linked handle per platform per user
    CONSTRAINT uq_platform_accounts_user_platform UNIQUE (user_id, platform)
);

-- Prevent two CodeTrack users from holding verified ownership of the same handle
CREATE UNIQUE INDEX uq_platform_accounts_verified_handle
    ON platform_accounts (platform, lower(username))
    WHERE verified = TRUE;

-- Fast lookup for daily background sync scheduling
CREATE INDEX idx_platform_accounts_sync_due
    ON platform_accounts (verified, last_synced_at NULLS FIRST)
    WHERE verified = TRUE;

CREATE TRIGGER trg_platform_accounts_updated_at
    BEFORE UPDATE ON platform_accounts
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- 3. snapshots
-- ---------------------------------------------------------------------------
CREATE TABLE snapshots (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id   UUID NOT NULL REFERENCES platform_accounts(id) ON DELETE CASCADE,
    date         DATE NOT NULL,
    solved_count INT NOT NULL DEFAULT 0 CHECK (solved_count >= 0),
    easy_count   INT NOT NULL DEFAULT 0 CHECK (easy_count >= 0),
    medium_count INT NOT NULL DEFAULT 0 CHECK (medium_count >= 0),
    hard_count   INT NOT NULL DEFAULT 0 CHECK (hard_count >= 0),
    rating       INT,
    max_rating   INT,
    raw_json     JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Idempotent daily upsert key
    CONSTRAINT uq_snapshots_account_date UNIQUE (account_id, date)
);

CREATE INDEX idx_snapshots_account_date_desc
    ON snapshots (account_id, date DESC);

-- ---------------------------------------------------------------------------
-- 4. submissions
-- ---------------------------------------------------------------------------
CREATE TABLE submissions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id      UUID NOT NULL REFERENCES platform_accounts(id) ON DELETE CASCADE,
    problem_id      TEXT NOT NULL,
    problem_title   TEXT,
    problem_url     TEXT,
    difficulty      TEXT NOT NULL DEFAULT 'unknown' CHECK (
        difficulty IN ('easy', 'medium', 'hard', 'unknown')
    ),
    -- Raw numeric platform rating (e.g. Codeforces 800..3500) preserved alongside bucket
    platform_rating INT,
    tags            TEXT[] NOT NULL DEFAULT '{}',
    solved_at       TIMESTAMPTZ NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Deduplicate repeated accepted submissions on the same problem
    CONSTRAINT uq_submissions_account_problem UNIQUE (account_id, problem_id)
);

CREATE INDEX idx_submissions_account_solved_at
    ON submissions (account_id, solved_at DESC);

-- Supports Phase 2 topic-wise strength/weakness aggregation over tags
CREATE INDEX idx_submissions_tags_gin
    ON submissions USING GIN (tags);

-- ---------------------------------------------------------------------------
-- 5. daily_activity
-- ---------------------------------------------------------------------------
-- Stores per-day submission/solve counts across platforms.
-- Necessary because LeetCode's public GraphQL exposes a 365-day submissionCalendar
-- map rather than full lifetime per-problem records.
CREATE TABLE daily_activity (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id       UUID NOT NULL REFERENCES platform_accounts(id) ON DELETE CASCADE,
    activity_date    DATE NOT NULL,
    submission_count INT NOT NULL DEFAULT 0 CHECK (submission_count >= 0),
    solved_count     INT NOT NULL DEFAULT 0 CHECK (solved_count >= 0),

    CONSTRAINT uq_daily_activity_account_date UNIQUE (account_id, activity_date)
);

CREATE INDEX idx_daily_activity_account_date_desc
    ON daily_activity (account_id, activity_date DESC);

-- ---------------------------------------------------------------------------
-- 6. contests
-- ---------------------------------------------------------------------------
CREATE TABLE contests (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id          UUID NOT NULL REFERENCES platform_accounts(id) ON DELETE CASCADE,
    external_contest_id TEXT NOT NULL,
    contest_name        TEXT NOT NULL,
    rank                INT CHECK (rank IS NULL OR rank > 0),
    rating_before       INT,
    rating_after        INT,
    rating_change       INT NOT NULL DEFAULT 0,
    date                TIMESTAMPTZ NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_contests_account_external_id UNIQUE (account_id, external_contest_id)
);

CREATE INDEX idx_contests_account_date_asc
    ON contests (account_id, date ASC);

-- ---------------------------------------------------------------------------
-- 7. goals
-- ---------------------------------------------------------------------------
CREATE TABLE goals (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title            TEXT NOT NULL DEFAULT 'Solve problems',
    goal_type        TEXT NOT NULL DEFAULT 'problems_solved' CHECK (
        goal_type IN ('problems_solved', 'rating_target', 'streak_days')
    ),
    -- NULL means aggregate across all linked platforms
    platform         TEXT CHECK (
        platform IS NULL
        OR platform IN ('codeforces', 'leetcode', 'codechef', 'atcoder')
    ),
    target           INT NOT NULL CHECK (target > 0),
    period           TEXT NOT NULL CHECK (
        period IN ('daily', 'weekly', 'monthly', 'custom')
    ),
    progress         INT NOT NULL DEFAULT 0 CHECK (progress >= 0),
    period_start     DATE NOT NULL,
    period_end       DATE,
    reminder_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    reminder_channel TEXT CHECK (
        reminder_channel IS NULL OR reminder_channel IN ('email', 'push', 'both')
    ),
    status           TEXT NOT NULL DEFAULT 'active' CHECK (
        status IN ('active', 'completed', 'archived')
    ),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_goals_user_status
    ON goals (user_id, status, period_start DESC);

CREATE TRIGGER trg_goals_updated_at
    BEFORE UPDATE ON goals
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

COMMIT;
