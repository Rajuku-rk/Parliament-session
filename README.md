# 🏛️ NetaTrack

India's political accountability platform. See [NETATRACK_PLAN.md](NETATRACK_PLAN.md)
for the full build plan.

**Phase 1 complete.** **Phase 2 complete** — real data from four official
sources, Supabase Auth, the Mistral AI assistant with an enforced response
policy, private scorecards, and a Hindi/English toggle.

Live in the database: **544 MPs** of the 18th Lok Sabha · **3,855** attendance
rows · **1,341** affidavit-declared cases · **544** asset declarations · three
independent source links and an official `mp_code` on every record.

## Run both halves

Windows PowerShell 5.1 has **no `&&`** — use separate lines. Calling the venv's
own `uvicorn.exe` skips activation entirely:

```powershell
# terminal 1 — backend (must run from backend/, it imports routers/ and models/)
cd "D:\Pariliment session\backend"
.\venv\Scripts\uvicorn.exe main:app --reload
```

```powershell
# terminal 2 — frontend
cd "D:\Pariliment session\frontend"
npm run dev
```

To activate the venv instead, it is `.\venv\Scripts\Activate.ps1` (needs the
leading `.\` and the `.ps1`), then `uvicorn main:app --reload`.

<details>
<summary>bash / Git Bash</summary>

```bash
cd backend && source venv/Scripts/activate && uvicorn main:app --reload
cd frontend && npm run dev
```
</details>

Open http://localhost:5173. In dev the frontend calls `/api/...` and Vite
forwards it to FastAPI, so there is no CORS setup to do locally.

---

## Backend setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 1. Create the Supabase project

1. New project at [supabase.com](https://supabase.com).
2. SQL Editor → paste all of [db/schema.sql](db/schema.sql) → Run.
3. Project Settings → API → copy the **Project URL** and the **`service_role`** key.

> The `service_role` key bypasses Row Level Security. It belongs on the server
> only — never in the frontend, never in git. The frontend uses the `anon` key.

### 2. Configure

```powershell
Copy-Item .env.example .env    # then fill in SUPABASE_URL and SUPABASE_SERVICE_KEY
```

### 3. Run

```powershell
.\venv\Scripts\uvicorn.exe main:app --reload
```

- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health — reports `supabase: connected` once
  credentials are valid, `degraded` otherwise.

### 4. Load real data

Run migration [db/migrations/001_prs_fields.sql](db/migrations/001_prs_fields.sql)
in the Supabase SQL Editor first, then:

```powershell
# scrape (slow by design — PRS robots.txt asks for Crawl-delay: 10)
.\venv\Scripts\python.exe -m scrapers.prs_scraper
.\venv\Scripts\python.exe -m scrapers.myneta_scraper

# load into Supabase (idempotent — re-running updates, never duplicates)
.\venv\Scripts\python.exe -m scrapers.load_prs
.\venv\Scripts\python.exe -m scrapers.load_myneta
```

Add `--dry-run` to either loader to see what would change without writing.

Pages are cached under `data/scraped/cache/`, so re-running a scraper re-parses
from disk instead of re-fetching. Delete that folder (or pass `--no-cache`) to
force a fresh crawl.

Currently loaded: **544 MPs** of the 18th Lok Sabha, **3,855** attendance rows,
**1,341** declared cases, **544** asset declarations.

<details>
<summary>Fictional fixture (local UI testing only)</summary>

```powershell
.\venv\Scripts\python.exe seed.py           # load
.\venv\Scripts\python.exe seed.py --clear   # remove
```

⚠️ [data/seed/sample_netas.json](data/seed/sample_netas.json) is **invented** —
fake people, fake numbers, `example.invalid` URLs. It predates the scrapers and
must never reach a public database; `seed.py` refuses to run unless
`ENVIRONMENT=development`. It is *not* currently loaded.
</details>

---

## Endpoints (Phase 1)

| Method | Path | Notes |
|--------|------|-------|
| GET | `/health` | Liveness + live Supabase round-trip |
| GET | `/api/netas/search` | `?q=&state=&party=&house=&limit=&offset=` |
| GET | `/api/netas/{id}` | Full profile |
| GET | `/api/netas/{id}/attendance` | Session-wise, source PRS India |
| GET | `/api/netas/{id}/criminal` | As declared in ECI affidavit |
| GET | `/api/netas/{id}/assets` | Declarations per election |
| GET | `/api/netas/{id}/mplads` | Fund allocation vs utilisation |
| GET | `/api/netas/{id}/promises` | Promises + tracked status |
| GET | `/api/netas/{id}/media` | Links only — nothing re-hosted |
| GET | `/api/netas/{id}/elections` | Contest history |
| GET | `/api/stats/states` | Distinct states, for filters |
| GET | `/api/stats/parties` | Distinct parties, for filters |
| GET | `/api/stats/counts` | Home-page stats bar |
| GET | `/api/ai/quota` | Queries used today (auth) |
| POST | `/api/ai/chat` | Ask about one neta (auth, 5/day) |
| GET | `/api/users/scorecard/{id}` | Your own rating (auth) |
| PUT | `/api/users/scorecard` | Save your rating (auth) |
| DELETE | `/api/users/scorecard/{id}` | Delete your rating (auth) |

Search returns a paging envelope: `{ items, total, limit, offset }`. The
per-neta endpoints return plain arrays.

---

## Frontend

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173
npm run build    # production build into dist/
```

React 19 + Vite + Tailwind v4 + React Router + Recharts.

> Deviation from the plan: the plan specifies Tailwind v3 (`npx tailwindcss init -p`).
> This uses **Tailwind v4** via `@tailwindcss/vite` — no `tailwind.config.js` and no
> PostCSS config; the theme lives in `@theme` at the top of `src/index.css`.

Routes: `/` · `/search` · `/neta/:id` · `/about` · `/privacy-policy` ·
`/terms-of-use` · `/disclaimer` · `/grievance`.

Search state lives in the URL, so results and profile tabs are shareable and the
back button works (`/search?q=…&state=…`, `/neta/<id>?tab=mplads`).

---

## Layout

```
backend/
  main.py                    FastAPI app, CORS, /health
  config.py                  Settings from .env
  seed.py                    Load/clear the sample fixture
  routers/netas.py           Search, profile, per-neta data
  routers/stats.py           Filter lookups + counts
  models/schemas.py          Pydantic response models
  utils/supabase_client.py   Lazy client + ping
  utils/queries.py           Shared query helpers
  scrapers/                  Phase 3
frontend/
  src/pages/                 Home, SearchResults, NetaProfile, legal/
  src/components/layout/     Navbar, Footer
  src/components/search/     SearchBar, FilterBar, NetaCard
  src/components/profile/    ProfileHeader + one file per tab
  src/components/common/     SourceBadge, Disclaimer, DataCard, States
  src/hooks/                 useAsync, useNeta
  src/utils/                 api.js, formatters.js, constants.js
db/schema.sql                Full Supabase schema (run once)
data/seed/                   states, parties, sample fixture
data/scraped/                Phase 3 scraper output (gitignored)
render.yaml                  Backend deploy blueprint
frontend/vercel.json         Frontend deploy config (SPA fallback)
```

---

## Ground rules baked into the code

1. Every data point carries a source URL — no unsourced claims.
2. Criminal cases are **"as declared in the ECI affidavit"** — never "committed".
3. Media is linked, never re-hosted.
4. User scorecards are private and never published.

---

## Deploying

**Backend → Render.** New → Blueprint, point at this repo; [render.yaml](render.yaml)
does the rest. Set `SUPABASE_SERVICE_KEY` by hand in the dashboard (it is
deliberately `sync: false` so it never lives in git), and put the real Vercel
domain in `ALLOWED_ORIGINS`.

**Frontend → Vercel.** Import the repo with root directory `frontend`. Set
`VITE_API_URL` to the Render URL. [vercel.json](frontend/vercel.json) carries the
SPA rewrite — without it, refreshing `/neta/<id>` returns a 404.

---

## Before this can go public

- [ ] Replace the fictional fixture with real scraped data (Phase 3)
- [ ] Fill in the real Grievance Officer name, email and address — the page ships with placeholders
- [ ] Have an advocate review the four legal pages (each is marked as draft in the UI)
- [ ] Rotate the Supabase `service_role` key if it has been shared anywhere

## Data sources

| Source | What it gives | Access |
|---|---|---|
| [PRS India](https://prsindia.org/mptrack) | Attendance, questions, debates | scraped, `Crawl-delay: 10` honoured |
| [MyNeta / ADR](https://myneta.info) | Assets, liabilities, declared cases | scraped, plainly-served pages only |
| [ECI affidavit portal](https://affidavit.eci.gov.in) | Primary-source affidavit links | scraped, robots.txt allows all |
| [sansad.in `api_ls`](https://sansad.in/ls) | Official `mp_code`, attendance register | official JSON API, no auth |

`www.eci.gov.in` returns 403 to automated requests; nothing here touches it.
MyNeta obfuscates some rows behind JavaScript — that is **not** decoded; the same
records are reached through pages the site serves as plain HTML.

## Next: Phase 3 / 4

Debate and question records (both available from `api_ls`) · MPLADS · MLAs ·
Compare page · AdSense · SEO.
