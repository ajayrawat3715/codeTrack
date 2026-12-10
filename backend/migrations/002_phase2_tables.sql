-- CodeTrack Migration 002: Phase 2 Forward-Compatibility Tables
-- Supports:
--   - Unified upcoming contests calendar (clist.by API cache)
--   - Web Push notification subscriptions for weekly goal reminders

BEGIN;

-- ---------------------------------------------------------------------------
-- 1. upcoming_contests (Phase 2: clist.by cache)
-- ---------------------------------------------------------------------------
CREATE TABLE upcoming_contests (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_id      TEXT NOT NULL UNIQUE,
    platform         TEXT NOT NULL,
    name             TEXT NOT NULL,
    url              TEXT NOT NULL,
    start_time       TIMESTAMPTZ NOT NULL,
    end_time         TIMESTAMPTZ NOT NULL,
    duration_seconds INT NOT NULL CHECK (duration_seconds > 0),
    fetched_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_upcoming_contests_time_order CHECK (end_time > start_time)
);

CREATE INDEX idx_upcoming_contests_start_time
    ON upcoming_contests (start_time ASC);

CREATE INDEX idx_upcoming_contests_platform_start
    ON upcoming_contests (platform, start_time ASC);

-- ---------------------------------------------------------------------------
-- 2. push_subscriptions (Phase 2: goal reminders)
-- ---------------------------------------------------------------------------
CREATE TABLE push_subscriptions (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    endpoint   TEXT NOT NULL UNIQUE,
    p256dh     TEXT NOT NULL,
    auth       TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_push_subscriptions_user
    ON push_subscriptions (user_id);

COMMIT;
