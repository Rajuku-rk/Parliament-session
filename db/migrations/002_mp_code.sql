-- Migration 002 — store the official Lok Sabha member id.
-- Run in the Supabase SQL Editor after 001_prs_fields.sql.
--
-- Every source so far has been joined by fuzzy name matching plus a
-- constituency check, because none of them shared a key. sansad.in publishes
-- one: `mpsno` (called `mpCode` in the debates API — verified to be the same
-- number). Storing it turns future joins — debates, questions, attendance — into
-- exact lookups instead of name similarity, which is the single biggest source
-- of risk in this pipeline.

ALTER TABLE netas
  ADD COLUMN IF NOT EXISTS mp_code INTEGER;

COMMENT ON COLUMN netas.mp_code IS
  'Official Lok Sabha member number (sansad.in mpsno / mpCode). Null for MLAs '
  'and anyone not matched to the official roster.';

-- Partial: only Lok Sabha members have one, and it must not repeat.
CREATE UNIQUE INDEX IF NOT EXISTS netas_mp_code_key
  ON netas (mp_code)
  WHERE mp_code IS NOT NULL;
