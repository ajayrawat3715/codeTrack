-- CodeTrack Migration 003: Daily To-Do (task_templates + daily_tasks)
-- Supports:
--   - System presets + user-defined recurring task templates
--   - Timezone-aware daily task instances (task_date in user's local timezone)
--   - Auto-tracking progress from Codeforces/LeetCode daily snapshots
--   - Idempotent recurring generation & safe deletion of recurring instances/series

BEGIN;

-- ---------------------------------------------------------------------------
-- 1. task_templates
-- ---------------------------------------------------------------------------
-- Holds both:
--   a) Built-in preset definitions (is_system_preset = TRUE, user_id IS NULL)
--   b) User recurring task definitions (is_system_preset = FALSE, user_id NOT NULL)
CREATE TABLE task_templates (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID REFERENCES users(id) ON DELETE CASCADE,
    preset_key       TEXT,
    title            TEXT NOT NULL CHECK (char_length(trim(title)) > 0),
    description      TEXT,
    category         TEXT NOT NULL DEFAULT 'custom' CHECK (
        category IN ('solve', 'upsolve', 'revise', 'editorial', 'contest', 'custom')
    ),
    platform         TEXT CHECK (
        platform IS NULL
        OR platform IN ('codeforces', 'leetcode', 'codechef', 'atcoder')
    ),
    auto_track_rule  TEXT NOT NULL DEFAULT 'manual' CHECK (
        auto_track_rule IN ('manual', 'leetcode_daily_solve', 'codeforces_daily_solve')
    ),
    target_count     INT NOT NULL DEFAULT 1 CHECK (target_count > 0),
    is_system_preset BOOLEAN NOT NULL DEFAULT FALSE,
    is_active        BOOLEAN NOT NULL DEFAULT TRUE,
    archived_at      TIMESTAMPTZ,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_task_templates_ownership CHECK (
        (is_system_preset = TRUE AND user_id IS NULL)
        OR (is_system_preset = FALSE AND user_id IS NOT NULL)
    )
);

CREATE UNIQUE INDEX uq_task_templates_system_preset_key
    ON task_templates (preset_key)
    WHERE is_system_preset = TRUE;

CREATE INDEX idx_task_templates_user_active
    ON task_templates (user_id, is_active)
    WHERE user_id IS NOT NULL AND is_active = TRUE;

CREATE TRIGGER trg_task_templates_updated_at
    BEFORE UPDATE ON task_templates
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- 2. daily_tasks
-- ---------------------------------------------------------------------------
CREATE TABLE daily_tasks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    template_id     UUID REFERENCES task_templates(id) ON DELETE SET NULL,
    -- Stored in the user's configured timezone (users.timezone)
    task_date       DATE NOT NULL,
    title           TEXT NOT NULL CHECK (char_length(trim(title)) > 0),
    category        TEXT NOT NULL DEFAULT 'custom' CHECK (
        category IN ('solve', 'upsolve', 'revise', 'editorial', 'contest', 'custom')
    ),
    platform        TEXT CHECK (
        platform IS NULL
        OR platform IN ('codeforces', 'leetcode', 'codechef', 'atcoder')
    ),
    auto_track_rule TEXT NOT NULL DEFAULT 'manual' CHECK (
        auto_track_rule IN ('manual', 'leetcode_daily_solve', 'codeforces_daily_solve')
    ),
    target_count    INT NOT NULL DEFAULT 1 CHECK (target_count > 0),
    progress_count  INT NOT NULL DEFAULT 0 CHECK (progress_count >= 0),
    is_recurring    BOOLEAN NOT NULL DEFAULT FALSE,
    completed       BOOLEAN NOT NULL DEFAULT FALSE,
    completed_at    TIMESTAMPTZ,
    auto_completed  BOOLEAN NOT NULL DEFAULT FALSE,
    -- Soft-delete prevents the recurring scheduler from recreating a deleted
    -- instance on the same task_date
    deleted_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Guarantees idempotent midnight generation per (user, template, local date)
CREATE UNIQUE INDEX uq_daily_tasks_template_date
    ON daily_tasks (user_id, template_id, task_date)
    WHERE template_id IS NOT NULL;

-- Prevents accidental duplicate active one-time tasks with the same title on a day
CREATE UNIQUE INDEX uq_daily_tasks_active_one_time_title
    ON daily_tasks (user_id, task_date, lower(trim(title)))
    WHERE template_id IS NULL AND deleted_at IS NULL;

-- Fast daily list, progress bar, and streak calculations
CREATE INDEX idx_daily_tasks_user_date
    ON daily_tasks (user_id, task_date DESC)
    WHERE deleted_at IS NULL;

-- Fast lookup during snapshot auto-tracking
CREATE INDEX idx_daily_tasks_auto_track
    ON daily_tasks (user_id, task_date, auto_track_rule)
    WHERE deleted_at IS NULL AND completed = FALSE AND auto_track_rule <> 'manual';

CREATE TRIGGER trg_daily_tasks_updated_at
    BEFORE UPDATE ON daily_tasks
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- 3. Seed built-in preset options
-- ---------------------------------------------------------------------------
INSERT INTO task_templates (
    preset_key,
    title,
    description,
    category,
    platform,
    auto_track_rule,
    target_count,
    is_system_preset,
    is_active
)
VALUES
    (
        'daily_leetcode',
        'Solve Daily LeetCode Problem',
        'Complete at least 1 LeetCode problem today (auto-tracked on sync).',
        'solve',
        'leetcode',
        'leetcode_daily_solve',
        1,
        TRUE,
        TRUE
    ),
    (
        'solve_n_codeforces',
        'Solve 2 Codeforces Problems',
        'Solve N Codeforces problems today (auto-tracked on sync).',
        'solve',
        'codeforces',
        'codeforces_daily_solve',
        2,
        TRUE,
        TRUE
    ),
    (
        'upsolve_contest',
        'Upsolve 1 Contest Problem',
        'Revisit a problem you could not solve during a recent contest.',
        'upsolve',
        NULL,
        'manual',
        1,
        TRUE,
        TRUE
    ),
    (
        'revise_topic',
        'Revise a DSA Topic',
        'Review patterns, templates, or notes for a weak algorithm topic.',
        'revise',
        NULL,
        'manual',
        1,
        TRUE,
        TRUE
    ),
    (
        'read_editorial',
        'Read an Editorial',
        'Study the official editorial and complexity analysis of a tough problem.',
        'editorial',
        NULL,
        'manual',
        1,
        TRUE,
        TRUE
    ),
    (
        'join_contest',
        'Join an Upcoming Contest',
        'Participate live in a scheduled Codeforces or LeetCode contest.',
        'contest',
        NULL,
        'manual',
        1,
        TRUE,
        TRUE
    )
ON CONFLICT (preset_key) WHERE is_system_preset = TRUE DO NOTHING;

COMMIT;
