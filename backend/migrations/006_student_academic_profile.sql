-- CodeTrack Migration 006: Student Academic & Non-Academic Details

BEGIN;

CREATE TABLE student_profiles (
    id                     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,

    -- Academic details
    institution            TEXT,
    degree                 TEXT,
    branch                 TEXT,
    current_year           TEXT,
    graduation_year        INT CHECK (graduation_year IS NULL OR (graduation_year >= 1990 AND graduation_year <= 2040)),
    gpa                    TEXT,
    coursework             TEXT[] NOT NULL DEFAULT '{}',

    -- Non-academic details & portfolio links
    bio_headline           TEXT,
    clubs                  TEXT[] NOT NULL DEFAULT '{}',
    hobbies                TEXT[] NOT NULL DEFAULT '{}',
    github_url             TEXT,
    linkedin_url           TEXT,
    portfolio_url          TEXT,
    resume_url             TEXT,

    show_on_public_profile BOOLEAN NOT NULL DEFAULT TRUE,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_student_profiles_updated_at
    BEFORE UPDATE ON student_profiles
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

CREATE TABLE student_activities (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    section      TEXT NOT NULL CHECK (section IN ('academic', 'non_academic')),
    category     TEXT NOT NULL DEFAULT 'other' CHECK (
        category IN (
            'scholarship',
            'research',
            'certification',
            'dean_list',
            'hackathon',
            'club',
            'sports',
            'volunteering',
            'leadership',
            'creative',
            'other'
        )
    ),
    title        TEXT NOT NULL CHECK (char_length(trim(title)) > 0),
    organization TEXT,
    role         TEXT,
    period       TEXT,
    description  TEXT,
    link_url     TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_student_activities_user_section
    ON student_activities (user_id, section, created_at DESC);

COMMIT;
