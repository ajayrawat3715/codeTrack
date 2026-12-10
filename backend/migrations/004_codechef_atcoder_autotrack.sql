-- CodeTrack Migration 004: Enable AtCoder & CodeChef Daily To-Do auto-tracking

BEGIN;

ALTER TABLE task_templates
    DROP CONSTRAINT IF EXISTS task_templates_auto_track_rule_check;

ALTER TABLE task_templates
    ADD CONSTRAINT task_templates_auto_track_rule_check CHECK (
        auto_track_rule IN (
            'manual',
            'leetcode_daily_solve',
            'codeforces_daily_solve',
            'atcoder_daily_solve',
            'codechef_daily_solve'
        )
    );

ALTER TABLE daily_tasks
    DROP CONSTRAINT IF EXISTS daily_tasks_auto_track_rule_check;

ALTER TABLE daily_tasks
    ADD CONSTRAINT daily_tasks_auto_track_rule_check CHECK (
        auto_track_rule IN (
            'manual',
            'leetcode_daily_solve',
            'codeforces_daily_solve',
            'atcoder_daily_solve',
            'codechef_daily_solve'
        )
    );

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
        'daily_atcoder',
        'Solve 1 AtCoder Problem',
        'Solve at least 1 AtCoder problem today (auto-tracked on sync).',
        'solve',
        'atcoder',
        'atcoder_daily_solve',
        1,
        TRUE,
        TRUE
    ),
    (
        'daily_codechef',
        'Solve 1 CodeChef Problem',
        'Solve or submit on CodeChef today (auto-tracked on sync).',
        'solve',
        'codechef',
        'codechef_daily_solve',
        1,
        TRUE,
        TRUE
    )
ON CONFLICT (preset_key) WHERE is_system_preset = TRUE DO NOTHING;

COMMIT;
