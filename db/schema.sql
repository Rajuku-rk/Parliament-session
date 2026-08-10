-- ============================================
-- TABLE: netas (core politician profile)
-- ============================================
CREATE TABLE netas (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name                TEXT NOT NULL,
  name_hindi          TEXT,
  photo_url           TEXT,
  house               TEXT CHECK (house IN ('Lok Sabha', 'Rajya Sabha', 'MLA', 'MLC')),
  party               TEXT,
  state               TEXT NOT NULL,
  constituency        TEXT,
  constituency_type   TEXT CHECK (constituency_type IN ('General', 'SC', 'ST')),
  dob                 DATE,
  education           TEXT,
  profession          TEXT,
  bio                 TEXT,
  bio_hindi           TEXT,
  term_start          DATE,
  term_end            DATE,
  is_active           BOOLEAN DEFAULT true,
  -- Parliament Performance
  attendance_percent  NUMERIC(5,2),
  questions_asked     INTEGER DEFAULT 0,
  questions_answered  INTEGER DEFAULT 0,
  debates_participated INTEGER DEFAULT 0,
  bills_introduced    INTEGER DEFAULT 0,
  bills_passed        INTEGER DEFAULT 0,
  -- Background
  criminal_cases      INTEGER DEFAULT 0,
  total_assets_cr     NUMERIC(12,2),
  liabilities_cr      NUMERIC(12,2),
  -- Meta
  source_prs_url      TEXT,
  source_myneta_url   TEXT,
  source_eci_url      TEXT,
  last_data_refresh   TIMESTAMPTZ,
  created_at          TIMESTAMPTZ DEFAULT now(),
  updated_at          TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- TABLE: criminal_cases (one row per case)
-- ============================================
CREATE TABLE criminal_cases (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  neta_id         UUID REFERENCES netas(id) ON DELETE CASCADE,
  case_type       TEXT,
  section         TEXT,
  court           TEXT,
  status          TEXT,
  year            INTEGER,
  source_url      TEXT,
  source_name     TEXT DEFAULT 'ECI Affidavit',
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- TABLE: assets (declared assets per election)
-- ============================================
CREATE TABLE assets (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  neta_id         UUID REFERENCES netas(id) ON DELETE CASCADE,
  election_year   INTEGER,
  movable_cr      NUMERIC(12,2),
  immovable_cr    NUMERIC(12,2),
  liabilities_cr  NUMERIC(12,2),
  total_cr        NUMERIC(12,2),
  source_url      TEXT,
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- TABLE: parliament_sessions (attendance log)
-- ============================================
CREATE TABLE parliament_sessions (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  neta_id         UUID REFERENCES netas(id) ON DELETE CASCADE,
  session_name    TEXT,
  year            INTEGER,
  total_days      INTEGER,
  days_attended   INTEGER,
  questions_asked INTEGER DEFAULT 0,
  debates         INTEGER DEFAULT 0,
  source_url      TEXT DEFAULT 'https://prsindia.org',
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- TABLE: promises (manifesto / public promises)
-- ============================================
CREATE TABLE promises (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  neta_id         UUID REFERENCES netas(id) ON DELETE CASCADE,
  promise_text    TEXT NOT NULL,
  promise_hindi   TEXT,
  category        TEXT,
  date_made       DATE,
  source_url      TEXT,
  source_name     TEXT,
  status          TEXT CHECK (status IN ('pending', 'fulfilled', 'broken', 'partial', 'unknown')) DEFAULT 'unknown',
  evidence_url    TEXT,
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- TABLE: mplads (MPLADS fund data per year)
-- ============================================
CREATE TABLE mplads (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  neta_id             UUID REFERENCES netas(id) ON DELETE CASCADE,
  financial_year      TEXT,
  allocated_cr        NUMERIC(8,2),
  released_cr         NUMERIC(8,2),
  utilized_cr         NUMERIC(8,2),
  projects_sanctioned INTEGER DEFAULT 0,
  projects_completed  INTEGER DEFAULT 0,
  source_url          TEXT DEFAULT 'https://mplads.gov.in',
  created_at          TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- TABLE: media_links (rally / interview / speech links)
-- ============================================
CREATE TABLE media_links (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  neta_id         UUID REFERENCES netas(id) ON DELETE CASCADE,
  type            TEXT CHECK (type IN ('rally', 'interview', 'parliament_speech', 'press_conference', 'debate', 'other')),
  title           TEXT NOT NULL,
  title_hindi     TEXT,
  url             TEXT NOT NULL,
  source_name     TEXT NOT NULL,
  source_channel  TEXT,
  event_date      DATE,
  duration_min    INTEGER,
  language        TEXT DEFAULT 'Hindi',
  thumbnail_url   TEXT,
  added_by        TEXT DEFAULT 'system',
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- TABLE: election_history
-- ============================================
CREATE TABLE election_history (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  neta_id         UUID REFERENCES netas(id) ON DELETE CASCADE,
  election_year   INTEGER,
  election_type   TEXT,
  constituency    TEXT,
  state           TEXT,
  party           TEXT,
  votes_received  INTEGER,
  vote_percent    NUMERIC(5,2),
  result          TEXT CHECK (result IN ('won', 'lost')),
  margin          INTEGER,
  source_url      TEXT DEFAULT 'https://eci.gov.in',
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- TABLE: users (platform users)
-- ============================================
CREATE TABLE users (
  id              UUID PRIMARY KEY REFERENCES auth.users(id),
  email           TEXT,
  display_name    TEXT,
  preferred_lang  TEXT DEFAULT 'en',
  ai_queries_used INTEGER DEFAULT 0,
  ai_queries_date DATE DEFAULT CURRENT_DATE,
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- TABLE: user_scorecards (private, never public)
-- ============================================
CREATE TABLE user_scorecards (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id             UUID REFERENCES users(id) ON DELETE CASCADE,
  neta_id             UUID REFERENCES netas(id) ON DELETE CASCADE,
  score_attendance    INTEGER CHECK (score_attendance BETWEEN 1 AND 5),
  score_parliament    INTEGER CHECK (score_parliament BETWEEN 1 AND 5),
  score_local_dev     INTEGER CHECK (score_local_dev BETWEEN 1 AND 5),
  score_promises      INTEGER CHECK (score_promises BETWEEN 1 AND 5),
  score_background    INTEGER CHECK (score_background BETWEEN 1 AND 5),
  personal_notes      TEXT,
  created_at          TIMESTAMPTZ DEFAULT now(),
  updated_at          TIMESTAMPTZ DEFAULT now(),
  UNIQUE(user_id, neta_id)
);

-- ============================================
-- TABLE: data_errors (user reported errors)
-- ============================================
CREATE TABLE data_errors (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  neta_id         UUID REFERENCES netas(id) ON DELETE CASCADE,
  reported_by     UUID REFERENCES users(id),
  field_name      TEXT,
  current_value   TEXT,
  correct_value   TEXT,
  source_proof    TEXT,
  status          TEXT DEFAULT 'pending',
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- INDEXES for performance
-- ============================================
CREATE INDEX idx_netas_state ON netas(state);
CREATE INDEX idx_netas_party ON netas(party);
CREATE INDEX idx_netas_house ON netas(house);
CREATE INDEX idx_netas_name ON netas USING gin(to_tsvector('english', name));
CREATE INDEX idx_media_neta ON media_links(neta_id);
CREATE INDEX idx_promises_neta ON promises(neta_id);
CREATE INDEX idx_mplads_neta ON mplads(neta_id);

-- ============================================
-- ROW LEVEL SECURITY
-- ============================================
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_scorecards ENABLE ROW LEVEL SECURITY;
ALTER TABLE data_errors ENABLE ROW LEVEL SECURITY;

-- Users can only see/edit their own data
CREATE POLICY "users_own_data" ON users
  FOR ALL USING (auth.uid() = id);

CREATE POLICY "scorecards_own_data" ON user_scorecards
  FOR ALL USING (auth.uid() = user_id);

-- Public read for neta data
CREATE POLICY "netas_public_read" ON netas
  FOR SELECT USING (true);


-- ============================================
-- HARDENING (added during Phase 1 setup)
--
-- The plan enables RLS on users/user_scorecards/data_errors only. With RLS
-- OFF on the public tables, the anon key can INSERT/UPDATE/DELETE them and
-- the netas_public_read policy above never actually applies. Enable RLS
-- everywhere and grant explicit read-only access to the public data.
-- The backend uses the service_role key, which bypasses RLS, so writes from
-- the API and scrapers are unaffected.
-- ============================================
ALTER TABLE netas               ENABLE ROW LEVEL SECURITY;
ALTER TABLE criminal_cases      ENABLE ROW LEVEL SECURITY;
ALTER TABLE assets              ENABLE ROW LEVEL SECURITY;
ALTER TABLE parliament_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE promises            ENABLE ROW LEVEL SECURITY;
ALTER TABLE mplads              ENABLE ROW LEVEL SECURITY;
ALTER TABLE media_links         ENABLE ROW LEVEL SECURITY;
ALTER TABLE election_history    ENABLE ROW LEVEL SECURITY;

CREATE POLICY "criminal_cases_public_read"      ON criminal_cases      FOR SELECT USING (true);
CREATE POLICY "assets_public_read"              ON assets              FOR SELECT USING (true);
CREATE POLICY "parliament_sessions_public_read" ON parliament_sessions FOR SELECT USING (true);
CREATE POLICY "promises_public_read"            ON promises            FOR SELECT USING (true);
CREATE POLICY "mplads_public_read"              ON mplads              FOR SELECT USING (true);
CREATE POLICY "media_links_public_read"         ON media_links         FOR SELECT USING (true);
CREATE POLICY "election_history_public_read"    ON election_history    FOR SELECT USING (true);

-- data_errors has RLS on but no policy, so logged-in users cannot file a
-- report and cannot see their own. Rule: write your own, read your own.
CREATE POLICY "data_errors_insert_own" ON data_errors
  FOR INSERT WITH CHECK (auth.uid() = reported_by);
CREATE POLICY "data_errors_read_own" ON data_errors
  FOR SELECT USING (auth.uid() = reported_by);

-- ============================================
-- updated_at auto-touch
-- ============================================
CREATE OR REPLACE FUNCTION touch_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER netas_touch_updated_at
  BEFORE UPDATE ON netas
  FOR EACH ROW EXECUTE FUNCTION touch_updated_at();

CREATE TRIGGER user_scorecards_touch_updated_at
  BEFORE UPDATE ON user_scorecards
  FOR EACH ROW EXECUTE FUNCTION touch_updated_at();
