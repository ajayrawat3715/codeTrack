# CodeTrack SQL Migrations

Ordered, transactional PostgreSQL (15+) migrations.

## Files
1. `001_initial_schema.sql` — Core MVP tables (`users`, `platform_accounts`, `snapshots`, `submissions`, `daily_activity`, `contests`, `goals`) plus triggers and indexes.
2. `002_phase2_tables.sql` — Phase 2 forward-looking tables (`upcoming_contests` for `clist.by`, `push_subscriptions` for weekly goal reminders).
3. `003_daily_todo.sql` — Daily To-Do tables (`task_templates` for presets and recurring series, `daily_tasks` for timezone-aware daily instances and auto-tracking) plus seeded presets.
4. `004_codechef_atcoder_autotrack.sql` — Extends `auto_track_rule` and seeds AtCoder/CodeChef daily presets.
5. `005_dsa_sheets.sql` — DSA sheets (`dsa_sheets`, `dsa_sheet_items`) for pasting, viewing, and tracking DSA sheet URLs inside CodeTrack.
6. `006_student_academic_profile.sql` — Student academic and non-academic profile (`student_profiles`, `student_activities`).

## Applying manually
```bash
psql "$DATABASE_URL" -f backend/migrations/001_initial_schema.sql
psql "$DATABASE_URL" -f backend/migrations/002_phase2_tables.sql
psql "$DATABASE_URL" -f backend/migrations/003_daily_todo.sql
psql "$DATABASE_URL" -f backend/migrations/004_codechef_atcoder_autotrack.sql
psql "$DATABASE_URL" -f backend/migrations/005_dsa_sheets.sql
psql "$DATABASE_URL" -f backend/migrations/006_student_academic_profile.sql
```
