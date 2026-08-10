-- Migration 001 — make the schema fit what PRS India actually publishes.
-- Run in the Supabase SQL Editor after db/schema.sql.
--
-- Three gaps showed up when the real source was inspected:
--
-- 1. parliament_sessions stores total_days / days_attended, but PRS publishes
--    only a percentage per session ("Monsoon Session 2026 — 33%"). Without a
--    percent column the real figure would be thrown away and the UI would show
--    a dash for data we actually have.
-- 2. PRS publishes age and gender for every MP; netas had nowhere to put them.
--    Age is stored as a number-at-scrape-time, not a DOB, because PRS does not
--    publish DOB — deriving one would be inventing data.
-- 3. Loading needs an idempotent key. The PRS profile URL is one row per MP and
--    is stable, so it becomes the upsert target.

ALTER TABLE parliament_sessions
  ADD COLUMN IF NOT EXISTS attendance_percent NUMERIC(5,2);

ALTER TABLE netas
  ADD COLUMN IF NOT EXISTS age_years        INTEGER,
  ADD COLUMN IF NOT EXISTS gender           TEXT,
  -- False when PRS publishes "N/A" for this MP's activity metrics (union
  -- ministers). Their attendance/questions/debates are stored as NULL rather
  -- than 0, and the UI must say "not tracked" rather than show a count —
  -- printing "0 questions asked" for a minister would be a false claim.
  ADD COLUMN IF NOT EXISTS metrics_tracked  BOOLEAN DEFAULT true,
  -- What the source's own coverage window was, so a stale figure is visible
  -- as stale rather than silently current.
  ADD COLUMN IF NOT EXISTS data_period_note TEXT;

-- ---------------------------------------------------------------------------
-- "Unknown" must not look like "zero".
--
-- These columns default to 0, so an MP whose affidavit data has not been
-- loaded yet would display "Declared cases: 0" and "Bills passed: 0" as if
-- those were findings. They are not — they are absent data, and publishing
-- them as facts about a named person is exactly what rule #1 forbids.
--
-- Dropping the default makes a fresh row NULL, which the API returns as null
-- and the UI renders as an em dash. Existing rows are untouched; UPDATEs from
-- the loaders still write real values.
-- ---------------------------------------------------------------------------
ALTER TABLE netas ALTER COLUMN criminal_cases       DROP DEFAULT;
ALTER TABLE netas ALTER COLUMN questions_asked      DROP DEFAULT;
ALTER TABLE netas ALTER COLUMN questions_answered   DROP DEFAULT;
ALTER TABLE netas ALTER COLUMN debates_participated DROP DEFAULT;
ALTER TABLE netas ALTER COLUMN bills_introduced     DROP DEFAULT;
ALTER TABLE netas ALTER COLUMN bills_passed         DROP DEFAULT;

-- Idempotent upsert key for the loader. Partial, because only scraped MPs have
-- a PRS URL — MLAs and hand-entered rows keep NULL and are unaffected.
CREATE UNIQUE INDEX IF NOT EXISTS netas_source_prs_url_key
  ON netas (source_prs_url)
  WHERE source_prs_url IS NOT NULL;

-- Sessions are replaced wholesale per neta on each load; this makes the
-- delete-then-insert cheap.
CREATE INDEX IF NOT EXISTS idx_parliament_sessions_neta
  ON parliament_sessions (neta_id);
