-- CodeTrack Migration 005: DSA Sheets & Problem Checklist Items

BEGIN;

CREATE TABLE dsa_sheets (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title         TEXT NOT NULL CHECK (char_length(trim(title)) > 0),
    source_url    TEXT NOT NULL,
    embed_url     TEXT NOT NULL,
    import_status TEXT NOT NULL DEFAULT 'parsed' CHECK (
        import_status IN ('parsed', 'embed_only', 'error')
    ),
    last_error    TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_dsa_sheets_user_created
    ON dsa_sheets (user_id, created_at DESC);

CREATE TRIGGER trg_dsa_sheets_updated_at
    BEFORE UPDATE ON dsa_sheets
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

CREATE TABLE dsa_sheet_items (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sheet_id     UUID NOT NULL REFERENCES dsa_sheets(id) ON DELETE CASCADE,
    title        TEXT NOT NULL CHECK (char_length(trim(title)) > 0),
    problem_url  TEXT,
    topic        TEXT NOT NULL DEFAULT 'General',
    difficulty   TEXT NOT NULL DEFAULT 'unknown' CHECK (
        difficulty IN ('easy', 'medium', 'hard', 'unknown')
    ),
    platform     TEXT,
    completed    BOOLEAN NOT NULL DEFAULT FALSE,
    completed_at TIMESTAMPTZ,
    position     INT NOT NULL DEFAULT 0,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_dsa_sheet_items_sheet_pos
    ON dsa_sheet_items (sheet_id, position ASC);

COMMIT;
