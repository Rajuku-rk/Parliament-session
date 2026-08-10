"""Debate and question records for the 18th Lok Sabha, per member.

    python -m scrapers.sansad_activity --kind debate --limit 5   # trial
    python -m scrapers.sansad_activity                            # both, all pages
    python -m scrapers.sansad_activity --load                     # scrape then load

Requires migration db/migrations/003_parliament_activity.sql.

Source: sansad.in's own JSON API — no auth, no scraping, no HTML parsing.

    GET api_ls/debate/debate-search?loksabha=18&page=N&size=S
    GET api_ls/question/qetAllQuestions?loksabha=18&page=N&size=S

Both paginate **from page 1** — `page=0` returns a 500 dressed up as
"404 page not found", which is easy to mistake for an empty result.

Every record names its participants with `mpCode`, the same official id stored
in `netas.mp_code`. Attribution is therefore an exact integer match: no name
similarity, no constituency verification, none of the guarding the other
scrapers need. A debate with three participants becomes three rows.
"""

import argparse
import json
import logging
import sys
import time
from datetime import date, datetime

import requests
from supabase import create_client

from config import get_settings
from scrapers.base import DATA_DIR, USER_AGENT

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

API = "https://sansad.in/api_ls"
LOKSABHA = 18
PAGE_SIZE = 100
OUTPUT = DATA_DIR / "sansad_activity.json"
CHUNK = 200

HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "application/json",
    "Referer": "https://sansad.in/ls/debates/digitized",
}

ENDPOINTS = {
    "debate": "/debate/debate-search",
    "question": "/question/qetAllQuestions",
}


def _parse_date(value: str | None) -> str | None:
    """The API mixes DD/MM/YYYY and ISO-ish timestamps."""
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def fetch_pages(kind: str, max_pages: int | None = None, delay: float = 0.6) -> list[dict]:
    """Walk the paginated endpoint. Pages are 1-indexed."""
    path = ENDPOINTS[kind]
    records: list[dict] = []
    page, total_pages = 1, None

    while True:
        params = {"loksabha": str(LOKSABHA), "page": str(page), "size": str(PAGE_SIZE)}
        response = requests.get(API + path, params=params, timeout=60, headers=HEADERS)
        if response.status_code != 200:
            logger.error("%s page %s -> HTTP %s", kind, page, response.status_code)
            break

        payload = response.json()
        meta = payload.get("_metadata") or {}
        batch = payload.get("records") or []
        if total_pages is None:
            total_pages = meta.get("totalPages")
            logger.info(
                "%s: %s records across %s pages", kind, meta.get("totalElements"), total_pages
            )

        if not batch:
            break

        records.extend(batch)
        if page % 10 == 0 or page == 1:
            logger.info("  %s page %s/%s (%s so far)", kind, page, total_pages, len(records))

        page += 1
        if total_pages and page > total_pages:
            break
        if max_pages and page > max_pages:
            break
        time.sleep(delay)

    return records


def to_rows(kind: str, records: list[dict]) -> list[dict]:
    """Flatten source records into one row per participating member."""
    rows: list[dict] = []

    for rec in records:
        if kind == "debate":
            ref = str(rec.get("dbSlno") or "")
            title = (rec.get("debateTitle") or "").strip()
            participants = rec.get("mpPartDetailList") or []
            activity_type = rec.get("debateTypeDesc")
            ministry = None
            when = rec.get("debateDate")
            keywords = rec.get("keywordUsed") or []
            url = "https://sansad.in/ls/debates/digitized"
        else:
            ref = str(rec.get("quesNo") or rec.get("questionNo") or rec.get("id") or "")
            title = (rec.get("subject") or rec.get("questionText") or "").strip()
            participants = rec.get("mpPartDetailList") or rec.get("memberDetails") or []
            activity_type = rec.get("type") or rec.get("questionType")
            ministry = rec.get("ministry") or rec.get("ministryName")
            when = rec.get("questionDate") or rec.get("date")
            keywords = []
            url = "https://sansad.in/ls/questions/questions-and-answers"

        if not ref or not title:
            continue

        for member in participants:
            mp_code = member.get("mpCode") or member.get("mpsno")
            if not mp_code:
                continue
            rows.append(
                {
                    "mp_code": int(mp_code),
                    "kind": kind,
                    "loksabha": rec.get("loksabha") or LOKSABHA,
                    "session_no": rec.get("session") or rec.get("sessionNo"),
                    "title": title[:1000],
                    "activity_type": activity_type,
                    "ministry": ministry,
                    "keywords": [k for k in keywords if k][:12] or None,
                    "activity_date": _parse_date(when),
                    "source_ref": ref,
                    "source_url": url,
                }
            )

    return rows


def load(rows: list[dict]) -> int:
    settings = get_settings()
    if not settings.supabase_configured:
        logger.error("SUPABASE_URL / SUPABASE_SERVICE_KEY missing")
        return 0

    db = create_client(settings.supabase_url, settings.supabase_service_key)

    # mp_code -> neta id. Rows for codes we do not hold are dropped, not
    # invented: an activity record must belong to a profile that exists.
    netas = db.table("netas").select("id,mp_code").not_.is_("mp_code", "null").execute().data
    id_by_code = {row["mp_code"]: row["id"] for row in netas}
    logger.info("%s netas carry an mp_code", len(id_by_code))

    attached, orphans = [], 0
    for row in rows:
        neta_id = id_by_code.get(row["mp_code"])
        if neta_id is None:
            orphans += 1
            continue
        attached.append({**row, "neta_id": neta_id})

    logger.info("%s rows attach to a profile, %s dropped (member not in our data)",
                len(attached), orphans)

    written = 0
    for start in range(0, len(attached), CHUNK):
        batch = attached[start : start + CHUNK]
        db.table("parliament_activity").upsert(
            batch, on_conflict="kind,source_ref,mp_code"
        ).execute()
        written += len(batch)
        if written % 2000 == 0:
            logger.info("  upserted %s/%s", written, len(attached))

    logger.info("done: %s activity rows written", written)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    # Debates only by default. The questions endpoint
    # (api_ls/question/qetAllQuestions) rejects every parameter combination
    # tried so far — it is reachable and unauthenticated, but its query
    # signature has not been worked out, so asking for it would silently
    # produce nothing. Pass --kind question to retry once that is solved.
    parser.add_argument("--kind", choices=["debate", "question", "both"], default="debate")
    parser.add_argument("--limit", type=int, help="max pages per kind (trial runs)")
    parser.add_argument("--delay", type=float, default=0.6)
    parser.add_argument("--load", action="store_true", help="write to Supabase")
    args = parser.parse_args()

    kinds = ["debate", "question"] if args.kind == "both" else [args.kind]

    all_rows, summary = [], {}
    for kind in kinds:
        records = fetch_pages(kind, max_pages=args.limit, delay=args.delay)
        rows = to_rows(kind, records)
        summary[kind] = {"records": len(records), "rows": len(rows)}
        logger.info("%s: %s source records -> %s member rows", kind, len(records), len(rows))
        all_rows.extend(rows)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(
            {
                "source": "sansad.in api_ls",
                "loksabha": LOKSABHA,
                "scraped_at": date.today().isoformat(),
                "summary": summary,
                "count": len(all_rows),
                "rows": all_rows,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    logger.info("wrote %s (%s rows)", OUTPUT, len(all_rows))

    if args.load:
        load(all_rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
