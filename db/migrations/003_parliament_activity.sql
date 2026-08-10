-- Migration 003 — individual debate and question records.
-- Run in the Supabase SQL Editor after 002_mp_code.sql.
--
-- Until now the Parliament tab could only show counts ("46 questions asked").
-- sansad.in publishes the underlying records, keyed by the official member id,
-- so each one can be attributed exactly rather than by name similarity.
--
-- One table with a `kind` discriminator rather than two: debates and questions
-- share every column that matters here (date, session, title, ministry, link),
-- and the UI lists them together on one tab.

CREATE TABLE IF NOT EXISTS parliament_activity (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  neta_id         UUID REFERENCES netas(id) ON DELETE CASCADE,
  mp_code         INTEGER NOT NULL,
  kind            TEXT NOT NULL CHECK (kind IN ('debate', 'question')),
  loksabha        INTEGER,
  session_no      INTEGER,
  title           TEXT NOT NULL,
  activity_type   TEXT,          -- e.g. GOVERNMENT BILLS, Starred, Unstarred
  ministry        TEXT,
  keywords        TEXT[],
  activity_date   DATE,
  -- The source's own row id, so a re-run updates rather than duplicates.
  source_ref      TEXT NOT NULL,
  source_url      TEXT NOT NULL,
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- One row per source record per member: a debate with three participants
-- yields three rows, one each, and re-running the loader replaces rather than
-- appends.
CREATE UNIQUE INDEX IF NOT EXISTS parliament_activity_unique
  ON parliament_activity (kind, source_ref, mp_code);

CREATE INDEX IF NOT EXISTS idx_parliament_activity_neta
  ON parliament_activity (neta_id, kind, activity_date DESC);

ALTER TABLE parliament_activity ENABLE ROW LEVEL SECURITY;

CREATE POLICY "parliament_activity_public_read" ON parliament_activity
  FOR SELECT USING (true);
