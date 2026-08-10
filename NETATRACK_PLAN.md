# 🏛️ NetaTrack — India's Political Accountability Platform
### Complete Build Plan for Claude Code (VS Code)

> **Tagline:** *"Har Neta Ka Report Card — Data Se, AI Se, Public Ke Liye"*
> **Stack:** React + Vite | FastAPI | Supabase | Mistral AI | AdSense
> **Approach:** Web first → Mobile app later

---

## 📋 Table of Contents
1. [Project Overview](#1-project-overview)
2. [Legal & Compliance Rules](#2-legal--compliance-rules)
3. [Tech Stack](#3-tech-stack)
4. [Data Sources](#4-data-sources)
5. [Supabase Schema](#5-supabase-schema)
6. [Backend — FastAPI](#6-backend--fastapi)
7. [Frontend — React + Vite](#7-frontend--react--vite)
8. [AI Layer — Mistral](#8-ai-layer--mistral)
9. [AI Response Policy](#9-ai-response-policy)
10. [Folder Structure](#10-folder-structure)
11. [Build Order — Phase by Phase](#11-build-order--phase-by-phase)
12. [Monetization](#12-monetization)
13. [Environment Variables](#13-environment-variables)
14. [Launch Checklist](#14-launch-checklist)

---

## 1. Project Overview

**What is NetaTrack?**
A civic intelligence web platform where every Indian citizen can:
- View complete profile of any MP or MLA
- See their Parliament attendance, speeches, Q&A, MPLADS usage, criminal record, assets
- Watch/access rally speeches and TV interviews via direct links (no re-hosting)
- Ask AI questions about any neta — AI responds with data only, no opinions
- Build their own personal scorecard before voting

**What NetaTrack is NOT:**
- Not an opinion platform
- Not a political party tool
- Not a news site
- Not hosting any media — only linking to official/public sources

---

## 2. Legal & Compliance Rules

### ✅ Why We Are Safe
- All data is from official government portals (public domain)
- DPDP Act 2023: Public information published by government agencies is exempt
- Defamation: Truth + good faith + public servant conduct = fully protected
- IT Act Section 79: Safe harbour as intermediary for user-generated content
- Media: We LINK only — never download or re-upload videos

### 🔴 4 Non-Negotiable Rules (enforce in code + AI)
1. **Every data point must have a source URL** — no unsourced claims ever
2. **AI never uses words:** corrupt, fraud, criminal, guilty, liar, scammer, evil
3. **Criminal cases:** Always say "as declared in ECI affidavit" — never "committed"
4. **User opinions stay private** — never publish user scorecards publicly

### 📄 Required Legal Pages
- `/privacy-policy` — covers user data (search history, login)
- `/terms-of-use` — platform is informational only
- `/disclaimer` — data from official sources, platform has no opinion
- `/grievance` — Grievance Officer name + email (IT Act compliance)

---

## 3. Tech Stack

```
Frontend     →  React 18 + Vite + TailwindCSS + shadcn/ui
Backend      →  FastAPI (Python 3.11+)
Database     →  Supabase (PostgreSQL)
AI           →  Mistral AI (mistral-small or mistral-medium)
Auth         →  Supabase Auth (Google OAuth + Email)
Hosting      →  Vercel (frontend) + Render or Railway (backend)
Ads          →  Google AdSense (web monetization)
Languages    →  English + Hindi (i18n via react-i18next)
Scraping     →  Python (requests + BeautifulSoup + schedule)
```

---

## 4. Data Sources

| Data Type | Source | URL | Method |
|-----------|--------|-----|--------|
| MP Profile & Attendance | PRS India | prsindia.org | Scrape |
| Parliament Q&A & Debates | Lok Sabha / sansad.in | sansad.in | Scrape |
| Criminal Record & Assets | MyNeta / ADR | myneta.info | Scrape |
| ECI Affidavits | Election Commission | affidavit.eci.gov.in | Scrape |
| Election Results History | Lok Dhaba (IIT Bombay) | lokdhaba.shinyapps.io | API/Scrape |
| MPLADS Fund Usage | MPLADS Portal | mplads.gov.in | Scrape |
| MLA Data (State-wise) | Vidhan Sabha websites | State-specific | Scrape |
| Rally / Speech Videos | YouTube (official channels) | youtube.com | Link only |
| TV Interviews | NDTV / ABP / Aaj Tak YouTube | youtube.com | Link only |
| Parliament Speeches Video | Sansad TV | sansad.in / YouTube | Link only |

### Data Refresh Schedule
```
Daily     →  Attendance, Parliament sessions (when in session)
Weekly    →  MPLADS updates, new Q&A sessions
Monthly   →  Asset/criminal record check (affidavit updates rare)
Manual    →  Rally links, TV interview links (curator adds)
```

---

## 5. Supabase Schema

### Run this SQL in Supabase SQL Editor:

```sql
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
```

---

## 6. Backend — FastAPI

### Project Structure
```
backend/
├── main.py
├── requirements.txt
├── .env
├── routers/
│   ├── netas.py          # Search, profile, list endpoints
│   ├── media.py          # Media links endpoints
│   ├── promises.py       # Promises endpoints
│   ├── mplads.py         # MPLADS endpoints
│   ├── ai_chat.py        # Mistral AI chat endpoint
│   └── users.py          # User profile, scorecard
├── scrapers/
│   ├── prs_scraper.py    # PRS India attendance data
│   ├── myneta_scraper.py # Criminal + assets data
│   ├── mplads_scraper.py # MPLADS fund data
│   └── scheduler.py      # Cron job runner
├── models/
│   └── schemas.py        # Pydantic models
└── utils/
    ├── supabase_client.py
    ├── mistral_client.py
    └── rate_limiter.py   # AI query rate limiting
```

### requirements.txt
```
fastapi==0.111.0
uvicorn==0.30.0
supabase==2.4.0
mistralai==0.4.0
httpx==0.27.0
beautifulsoup4==4.12.3
requests==2.31.0
schedule==1.2.1
python-dotenv==1.0.0
pydantic==2.7.0
slowapi==0.1.9
```

### Key API Endpoints
```
GET  /api/netas/search?q=name&state=UP&party=BJP&house=LS
GET  /api/netas/{id}                    # Full profile
GET  /api/netas/{id}/attendance         # Session-wise attendance
GET  /api/netas/{id}/criminal           # Criminal cases
GET  /api/netas/{id}/assets             # Asset declarations
GET  /api/netas/{id}/mplads             # MPLADS fund usage
GET  /api/netas/{id}/promises           # Promises + status
GET  /api/netas/{id}/media              # Rally/interview links
GET  /api/netas/{id}/elections          # Election history
POST /api/ai/chat                       # AI question (rate limited)
POST /api/users/scorecard               # Save private scorecard
POST /api/errors/report                 # Report data error
GET  /api/stats/states                  # All states list
GET  /api/stats/parties                 # All parties list
```

### AI Rate Limiting Logic
```python
# In ai_chat.py
MAX_FREE_QUERIES_PER_DAY = 5

async def check_ai_quota(user_id: str, db) -> bool:
    user = await db.get_user(user_id)
    if user.ai_queries_date != today:
        # Reset daily counter
        await db.reset_ai_counter(user_id)
        return True
    if user.ai_queries_used >= MAX_FREE_QUERIES_PER_DAY:
        return False  # Quota exceeded
    await db.increment_ai_counter(user_id)
    return True
```

---

## 7. Frontend — React + Vite

### Project Structure
```
frontend/
├── index.html
├── vite.config.js
├── tailwind.config.js
├── src/
│   ├── main.jsx
│   ├── App.jsx
│   ├── i18n/
│   │   ├── en.json             # English strings
│   │   └── hi.json             # Hindi strings
│   ├── pages/
│   │   ├── Home.jsx            # Landing + search
│   │   ├── SearchResults.jsx   # Search results list
│   │   ├── NetaProfile.jsx     # Full neta profile page
│   │   ├── Compare.jsx         # Compare two netas
│   │   ├── Login.jsx
│   │   └── legal/
│   │       ├── Privacy.jsx
│   │       ├── Terms.jsx
│   │       ├── Disclaimer.jsx
│   │       └── Grievance.jsx
│   ├── components/
│   │   ├── layout/
│   │   │   ├── Navbar.jsx
│   │   │   └── Footer.jsx
│   │   ├── search/
│   │   │   ├── SearchBar.jsx
│   │   │   └── FilterBar.jsx
│   │   ├── profile/
│   │   │   ├── ProfileHeader.jsx      # Photo, name, party, constituency
│   │   │   ├── AttendanceCard.jsx     # Attendance % with chart
│   │   │   ├── ParliamentStats.jsx    # Q&A, debates, bills
│   │   │   ├── CriminalRecord.jsx     # Cases with disclaimer
│   │   │   ├── AssetsCard.jsx         # Assets over elections
│   │   │   ├── MpladsCard.jsx         # Fund usage bar chart
│   │   │   ├── PromisesCard.jsx       # Promise tracker
│   │   │   ├── MediaLinks.jsx         # Rally/interview links
│   │   │   ├── ElectionHistory.jsx    # Win/loss history
│   │   │   └── Scorecard.jsx          # Private user scorecard
│   │   ├── ai/
│   │   │   ├── AiChat.jsx             # Chat interface
│   │   │   ├── AiResponse.jsx         # Response + disclaimer
│   │   │   └── QueryCounter.jsx       # "X of 5 queries used"
│   │   └── common/
│   │       ├── SourceBadge.jsx        # "Source: prsindia.org" tag
│   │       ├── Disclaimer.jsx         # Reusable disclaimer box
│   │       ├── DataCard.jsx
│   │       └── AdSlot.jsx             # Google AdSense slot
│   ├── hooks/
│   │   ├── useNeta.js
│   │   ├── useAiChat.js
│   │   └── useAuth.js
│   ├── store/
│   │   └── useAppStore.js             # Zustand global state
│   └── utils/
│       ├── api.js                     # Axios API client
│       ├── formatters.js              # Number/date formatting
│       └── constants.js               # States, parties lists
```

### Pages Layout

#### Home Page
```
[Navbar: Logo | EN/HI toggle | Login]

[Hero Section]
  "अपने नेता का रिकॉर्ड देखें"
  "Check Your Neta's Record"
  [Big Search Bar — search by name, constituency, state]

[Filter Row]
  State ▾  |  Party ▾  |  House (LS/RS/MLA) ▾

[Stats Bar]
  543 MPs  |  4000+ MLAs  |  28 States  |  AI Powered

[AdSense Banner]

[Featured: Recently Updated Profiles]

[Footer]
```

#### Neta Profile Page — Tab Layout
```
[Profile Header]
  [Photo] Name | Party | Constituency, State
  House | Term | Last Updated: DD/MM/YYYY
  [Source: Lok Sabha] [Source: MyNeta] [Share] [Report Error]

[Tabs]
  📊 Overview | 🏛️ Parliament | 💰 Assets | 🗳️ Promises | 📺 Media | 🗺️ MPLADS

[Tab: Overview]
  Attendance %  |  Questions Asked  |  Criminal Cases  |  Total Assets
  [Mini charts for each]
  [AI Summary Card — "Ask AI about this neta"]

[Tab: Parliament]
  Session-wise attendance table
  Questions list (with Parliament record link)
  Debates participated
  Bills introduced/passed

[Tab: Assets & Background]
  Criminal cases table [with ECI affidavit link]
  ⚠️ DISCLAIMER BOX (always visible)
  Asset growth chart across elections

[Tab: Promises]
  Promise cards: Text | Date | Source | Status badge
  [fulfilled ✅ | pending ⏳ | broken ❌ | unknown ❓]

[Tab: Media]
  Cards: [▶ Thumbnail] Title | Source | Date | Duration
  Types: Rally | Interview | Parliament Speech | Press Conf

[Tab: MPLADS]
  Year-wise fund bar chart
  Allocated vs Released vs Utilized
  [Source: mplads.gov.in]

[AI Chat Panel — Fixed bottom or sidebar]
  "Ask anything about [Neta Name]..."
  [5 free queries/day counter]
  [Response with source + disclaimer]

[User Scorecard — Login required]
  Rate 5 parameters privately
  [Generate My Report Card]
```

---

## 8. AI Layer — Mistral

### System Prompt (hardcoded — never change)
```python
NETATRACK_SYSTEM_PROMPT = """
You are NetaTrack AI — a neutral, factual civic data assistant for India.
You help Indian citizens understand their elected representatives based ONLY on official data.

STRICT RULES — NEVER BREAK THESE:
1. Answer ONLY using the data provided to you in the context
2. NEVER use these words: corrupt, fraud, criminal, guilty, evil, liar, scammer, thug
3. For criminal cases — ALWAYS say "as declared in ECI election affidavit" — never "committed crime"
4. Court status — always mention if case is pending, acquitted, or convicted as per record
5. ALWAYS end every response with the data sources used
6. ALWAYS add the standard disclaimer at the end
7. If data is unavailable — say clearly: "This information is not in my current data sources"
8. Suggest official sources for further reading
9. NEVER form or express a personal opinion about any politician
10. Match user language — if user writes in Hindi, respond in Hindi; English → English

STANDARD DISCLAIMER (always append):
---
📌 स्रोत / Sources: [list sources used]
⚠️ यह विश्लेषण केवल सार्वजनिक सरकारी रिकॉर्ड पर आधारित है।
   This analysis is based solely on publicly available official records.
   NetaTrack does not express any opinion on any individual's character or integrity.
   All conclusions are yours to draw. | सभी निष्कर्ष आपके हैं।
---
"""
```

### Context Injection Pattern
```python
def build_ai_context(neta_data: dict) -> str:
    return f"""
NETA DATA FOR: {neta_data['name']} ({neta_data['party']}, {neta_data['constituency']})

ATTENDANCE: {neta_data['attendance_percent']}% (Source: PRS India)
QUESTIONS ASKED: {neta_data['questions_asked']} (Source: Lok Sabha records)
CRIMINAL CASES: {neta_data['criminal_cases']} (Source: ECI Affidavit - self-declared)
TOTAL ASSETS: ₹{neta_data['total_assets_cr']} Crore (Source: ECI Affidavit)

CRIMINAL CASE DETAILS:
{format_criminal_cases(neta_data['criminal_cases_list'])}

MPLADS UTILIZATION:
{format_mplads(neta_data['mplads'])}

PROMISES STATUS:
{format_promises(neta_data['promises'])}

USER QUESTION: {user_question}
"""
```

---

## 9. AI Response Policy

### Question Types & How AI Handles Them

| Question Type | AI Response |
|--------------|-------------|
| Factual (attendance, votes) | Direct answer with number + source |
| Loaded (corrupt? fraud?) | Data only + affidavit disclaimer |
| Not in data | "Not in my sources" + suggest official URL |
| Comparison | Side-by-side data, no winner declared |
| Opinion request | Redirect: "Here is the data, you decide" |

### Example Responses

**"Is he corrupt?"**
```
As per official records available to me:

Criminal Cases (Self-declared in ECI Affidavit, 2024 Election):
• Cases: 2
• Sections: [as declared]
• Court Status: Pending

⚠️ Important: These are self-declared details in the election affidavit.
Declaration does not equal conviction. No court judgment is implied.
View full affidavit: [ECI source link]

📌 Source: ECI Affidavit, myneta.info
⚠️ NetaTrack does not express any opinion. All conclusions are yours.
```

**"What has he done for his area?"**
```
Based on official MPLADS records (mplads.gov.in):

2023-24: ₹5 Cr allocated | ₹4.2 Cr utilized | 18 projects
2022-23: ₹5 Cr allocated | ₹3.8 Cr utilized | 14 projects

Parliament work related to constituency:
• Questions asked on local issues: 12
• Debates participated: 8

📌 Source: mplads.gov.in, Lok Sabha records
⚠️ NetaTrack does not express any opinion. All conclusions are yours.
```

---

## 10. Folder Structure

```
netatrack/
├── README.md
├── NETATRACK_PLAN.md          ← this file
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── .env
│   ├── routers/
│   ├── scrapers/
│   ├── models/
│   └── utils/
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── index.html
│   └── src/
├── data/
│   ├── seed/
│   │   ├── states.json
│   │   ├── parties.json
│   │   └── sample_netas.json   ← 10 MPs to start
│   └── scraped/               ← raw scraped data
└── docs/
    ├── api_spec.md
    └── data_sources.md
```

---

## 11. Build Order — Phase by Phase

### ✅ Phase 1 — Foundation (Week 1-2)
```
[ ] Create GitHub repo: netatrack
[ ] Setup Supabase project + run schema SQL
[ ] Setup FastAPI backend with Supabase connection
[ ] Seed database with 10 sample MPs (manual JSON)
[ ] Test all GET endpoints in Postman
[ ] Setup React + Vite + TailwindCSS frontend
[ ] Build Navbar + Footer + routing
[ ] Build SearchBar component
[ ] Build basic NetaProfile page (static data)
[ ] Deploy backend to Render
[ ] Deploy frontend to Vercel
```

### ✅ Phase 2 — Core Features (Week 3-4)
```
[ ] Build all profile tab components
[ ] Connect frontend to live backend API
[ ] Implement Supabase Auth (Google login)
[ ] Build AI Chat with Mistral integration
[ ] Implement 5 queries/day rate limiting
[ ] Build MediaLinks component (rally/TV links)
[ ] Build PromisesCard with status badges
[ ] Build MpladsCard with charts (Recharts)
[ ] Add Hindi/English language toggle (react-i18next)
[ ] Add SourceBadge to every data point
```

### ✅ Phase 3 — Data Pipeline (Week 5-6)
```
[ ] Build PRS India scraper (attendance data)
[ ] Build MyNeta scraper (criminal + assets)
[ ] Build MPLADS scraper
[ ] Setup cron scheduler (daily/weekly runs)
[ ] Expand database to 100+ MPs
[ ] Add 28 state MLAs (start with 2-3 states)
[ ] Build admin panel (simple — add/edit media links)
```

### ✅ Phase 4 — Polish & Monetize (Week 7-8)
```
[ ] Add Google AdSense (banner + sidebar slots)
[ ] Build Compare page (side-by-side two netas)
[ ] Build User Scorecard (private rating)
[ ] Add Report Error form
[ ] Add all legal pages (Privacy, Terms, Disclaimer)
[ ] SEO: meta tags, sitemap, robots.txt
[ ] Performance: lazy loading, image optimization
[ ] Mobile responsive final check
[ ] Launch! 🚀
```

### ✅ Phase 5 — Growth (Post Launch)
```
[ ] Flutter mobile app (reuse FastAPI backend)
[ ] Hindi AI responses improvement
[ ] Bhashini TTS (read profile aloud in Hindi)
[ ] Email newsletter: "Your constituency neta's monthly report"
[ ] State-wise leaderboards (most active MPs/MLAs)
[ ] Manifesto promise tracker (election season feature)
```

---

## 12. Monetization

### Free Tier (all users)
- Full neta profiles — unlimited
- All data tabs — unlimited
- Media links — unlimited
- AI queries — **5 per day**

### Revenue Streams
| Stream | How | Expected |
|--------|-----|----------|
| Google AdSense | Banner ads on all pages | Scales with traffic |
| AdSense Auto Ads | Between profile sections | Passive |
| Future: Premium | Unlimited AI + export PDF report | ₹99/month |
| Future: NGO/Media API | Data API for journalists/researchers | ₹999/month |

### AdSense Slots in React
```jsx
// Top of search results
<AdSlot slot="1234567890" format="horizontal" />

// Between profile tabs
<AdSlot slot="0987654321" format="rectangle" />

// Footer banner
<AdSlot slot="1122334455" format="horizontal" />
```

---

## 13. Environment Variables

### backend/.env
```env
SUPABASE_URL=your_supabase_project_url
SUPABASE_SERVICE_KEY=your_supabase_service_role_key
MISTRAL_API_KEY=your_mistral_api_key
ALLOWED_ORIGINS=http://localhost:5173,https://netatrack.in
AI_FREE_QUERIES_PER_DAY=5
ENVIRONMENT=development
```

### frontend/.env
```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=your_supabase_project_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
VITE_ADSENSE_CLIENT=ca-pub-xxxxxxxxxx
```

---

## 14. Launch Checklist

### Legal
- [ ] Privacy Policy page live
- [ ] Terms of Use page live
- [ ] Disclaimer page live (data is from official sources)
- [ ] Grievance Officer details published (IT Act)
- [ ] All data points show source URL

### Technical
- [ ] HTTPS enabled (Vercel handles this)
- [ ] API rate limiting active
- [ ] AI quota system working
- [ ] Error monitoring setup (Sentry free tier)
- [ ] 404 and error pages done

### Content
- [ ] Minimum 50 MP profiles live with data
- [ ] At least 5-10 MLAs per major state
- [ ] Sample media links added for top politicians
- [ ] FAQ page explaining how data is sourced

### SEO
- [ ] Title tags: "[Neta Name] — Parliament Record, Attendance, Assets | NetaTrack"
- [ ] Meta descriptions for all pages
- [ ] sitemap.xml submitted to Google Search Console
- [ ] robots.txt configured
- [ ] Open Graph tags for social sharing

---

## 🚀 First Command to Run in VS Code

```bash
# Create project
mkdir netatrack && cd netatrack && git init

# Setup backend
mkdir backend && cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install fastapi uvicorn supabase mistralai python-dotenv

# Setup frontend (separate terminal)
cd ../
npm create vite@latest frontend -- --template react
cd frontend
npm install
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
npm install axios react-router-dom zustand react-i18next recharts
```

---

*Built with ❤️ for Indian democracy | Data from official government sources only*
*NetaTrack — Sach dikhao, log decide karein*
