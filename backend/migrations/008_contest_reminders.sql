-- Migration 008: Contest email reminder preferences & delivery log

CREATE TABLE IF NOT EXISTS contest_reminder_preferences (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    lead_minutes INTEGER NOT NULL DEFAULT 30,
    platforms JSONB NOT NULL DEFAULT '["codeforces","leetcode","atcoder","codechef"]'::jsonb,
    auto_remind_all BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS contest_reminders (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    contest_external_id VARCHAR(128) NOT NULL,
    contest_name VARCHAR(256) NOT NULL,
    platform VARCHAR(64) NOT NULL,
    contest_url TEXT NOT NULL,
    start_time TIMESTAMPTZ NOT NULL,
    lead_minutes INTEGER NOT NULL DEFAULT 30,
    status VARCHAR(24) NOT NULL DEFAULT 'pending',
    source VARCHAR(16) NOT NULL DEFAULT 'manual',
    provider_email_id VARCHAR(128),
    scheduled_for TIMESTAMPTZ NOT NULL,
    sent_at TIMESTAMPTZ,
    last_error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, contest_external_id)
);

CREATE INDEX IF NOT EXISTS idx_contest_reminders_due
    ON contest_reminders(status, scheduled_for);
