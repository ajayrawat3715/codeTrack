-- CodeTrack Migration 007: AI Learning Roadmaps & Cache

BEGIN;

CREATE TABLE roadmap_cache (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    normalized_field   TEXT NOT NULL,
    level              TEXT NOT NULL CHECK (level IN ('beginner', 'intermediate', 'advanced')),
    hours_per_week     INT NOT NULL CHECK (hours_per_week >= 1 AND hours_per_week <= 168),
    stats_signature    TEXT NOT NULL DEFAULT 'generic',
    display_field      TEXT NOT NULL,
    stages_json        JSONB NOT NULL,
    targeted_topics    TEXT[] NOT NULL DEFAULT '{}',
    hit_count          INT NOT NULL DEFAULT 0,
    expires_at         TIMESTAMPTZ NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_roadmap_cache_lookup UNIQUE (normalized_field, level, hours_per_week, stats_signature)
);

CREATE INDEX idx_roadmap_cache_expires
    ON roadmap_cache (expires_at);

CREATE TABLE user_roadmaps (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id            UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    field              TEXT NOT NULL CHECK (char_length(trim(field)) > 0),
    level              TEXT NOT NULL CHECK (level IN ('beginner', 'intermediate', 'advanced')),
    hours_per_week     INT NOT NULL CHECK (hours_per_week >= 1 AND hours_per_week <= 168),
    stages_json        JSONB NOT NULL,
    completed_topics   JSONB NOT NULL DEFAULT '{"keys": []}'::jsonb,
    targeted_topics    TEXT[] NOT NULL DEFAULT '{}',
    used_cp_stats      BOOLEAN NOT NULL DEFAULT FALSE,
    generation_source  TEXT NOT NULL DEFAULT 'llm' CHECK (generation_source IN ('llm', 'cache')),
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_user_roadmaps_user_created
    ON user_roadmaps (user_id, created_at DESC);

CREATE INDEX idx_user_roadmaps_rate_limit
    ON user_roadmaps (user_id, generation_source, created_at DESC);

CREATE TRIGGER trg_user_roadmaps_updated_at
    BEFORE UPDATE ON user_roadmaps
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

COMMIT;
