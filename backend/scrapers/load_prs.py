"""Load data/scraped/prs_mps.json into Supabase.

    python -m scrapers.load_prs --dry-run     # show what would change
    python -m scrapers.load_prs               # write

Requires migration db/migrations/001_prs_fields.sql to have been run.

Upserts on `source_prs_url`, so re-running refreshes rather than duplicating.
Session rows are replaced wholesale per MP — PRS restates the full history each
time, so a merge would leave orphans from renamed sessions.
"""

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from supabase import create_client

from config import get_settings
from scrapers.base import DATA_DIR

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

INPUT = DATA_DIR / "prs_mps.json"
CHUNK = 100


# PRS is internally inconsistent about state names — "Jammu And Kashmir" on
# three MP pages and "Jammu and Kashmir" on two others. Left alone they become
# two entries in the state filter, each hiding the other's MPs. Canonicalise on
# the way in so the filter and /api/stats/states show one row per state.
_STATE_CANONICAL = {
    "jammu and kashmir": "Jammu and Kashmir",
    "andaman & nicobar islands": "Andaman and Nicobar Islands",
    "dadra and nagar haveli": "Dadra and Nagar Haveli",
    "nct of delhi": "Delhi",
}


def canonical_state(value: str | None) -> str | None:
    if not value:
        return value
    key = " ".join(value.replace("&", "and").split()).lower()
    return _STATE_CANONICAL.get(key, " ".join(value.replace("&", "and").split()))


def to_neta_row(mp: dict, period_note: str | None, refreshed_at: str) -> dict:
    """Map a scraped MP onto the netas table.

    Only fields PRS actually publishes are set. Anything PRS does not cover
    (assets, criminal cases, MPLADS) is deliberately left alone so a later
    MyNeta/MPLADS load can fill it without this loader stamping zeros over it.
    """
    return {
        "name": mp["name"],
        "photo_url": mp.get("photo_url"),
        "house": mp.get("house") or "Lok Sabha",
        "party": mp.get("party"),
        "state": canonical_state(mp.get("state")),
        "constituency": mp.get("constituency"),
        "education": mp.get("education"),
        "age_years": mp.get("age"),
        "gender": mp.get("gender"),
        "term_start": mp.get("term_start"),
        "term_end": mp.get("term_end"),
        "is_active": (mp.get("term_end_raw") or "").strip().lower() == "in office",
        # NULL, not 0, when PRS does not track this MP (union ministers). `or 0`
        # here would republish "not tracked" as a measured zero.
        "metrics_tracked": mp.get("metrics_tracked", True),
        "attendance_percent": mp.get("attendance_percent"),
        "questions_asked": mp.get("questions_asked"),
        "debates_participated": mp.get("debates_participated"),
        "bills_introduced": mp.get("private_member_bills"),
        "source_prs_url": mp["source_prs_url"],
        "data_period_note": period_note,
        # A real timestamp — PostgREST takes JSON values, so a literal "now()"
        # string would be sent to Postgres as text, not evaluated as SQL.
        "last_data_refresh": refreshed_at,
    }


def validate(mp: dict) -> str | None:
    """Reject anything that would put an unsourced or malformed row in the DB."""
    if not mp.get("name"):
        return "missing name"
    if not mp.get("state"):
        return "missing state (NOT NULL in schema)"
    if not mp.get("source_prs_url"):
        return "missing source URL — rule #1"
    percent = mp.get("attendance_percent")
    if percent is not None and not 0 <= percent <= 100:
        return f"attendance {percent} out of range"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    settings = get_settings()
    if not settings.supabase_configured:
        logger.error("SUPABASE_URL / SUPABASE_SERVICE_KEY missing")
        return 1

    with args.input.open(encoding="utf-8") as fh:
        payload = json.load(fh)

    mps = payload["mps"]
    period_note = payload.get("data_period")
    logger.info("%s MPs in %s (scraped %s)", len(mps), args.input.name, payload.get("scraped_at"))

    refreshed_at = datetime.now(timezone.utc).isoformat()

    rows, rejected = [], []
    for mp in mps:
        problem = validate(mp)
        if problem:
            rejected.append((mp.get("name") or mp.get("source_prs_url"), problem))
        else:
            rows.append(to_neta_row(mp, period_note, refreshed_at))

    for name, problem in rejected:
        logger.warning("skipped %s — %s", name, problem)

    logger.info("%s rows ready, %s rejected", len(rows), len(rejected))

    if args.dry_run:
        for row in rows[:5]:
            logger.info(
                "  %s | %s | %s | attendance=%s Q=%s",
                row["name"],
                row["party"],
                row["constituency"],
                row["attendance_percent"],
                row["questions_asked"],
            )
        logger.info("dry run — nothing written")
        return 0

    db = create_client(settings.supabase_url, settings.supabase_service_key)

    # Look up what already exists before writing. `on_conflict="source_prs_url"`
    # cannot be used: that index is partial (WHERE source_prs_url IS NOT NULL)
    # and PostgREST does not emit the predicate, so Postgres rejects it with
    # 42P10. Resolving ids up front and upserting on the primary key instead
    # gives the same idempotency without needing a schema change.
    urls = [row["source_prs_url"] for row in rows]
    id_by_url: dict[str, str] = {}
    for start in range(0, len(urls), CHUNK):
        found = (
            db.table("netas")
            .select("id,source_prs_url")
            .in_("source_prs_url", urls[start : start + CHUNK])
            .execute()
            .data
        )
        id_by_url.update({row["source_prs_url"]: row["id"] for row in found})

    to_update = [{**row, "id": id_by_url[row["source_prs_url"]]} for row in rows if row["source_prs_url"] in id_by_url]
    to_insert = [row for row in rows if row["source_prs_url"] not in id_by_url]
    logger.info("%s existing to update, %s new to insert", len(to_update), len(to_insert))

    written = 0
    for start in range(0, len(to_update), CHUNK):
        batch = to_update[start : start + CHUNK]
        db.table("netas").upsert(batch).execute()  # conflicts on the primary key
        written += len(batch)

    for start in range(0, len(to_insert), CHUNK):
        batch = to_insert[start : start + CHUNK]
        inserted = db.table("netas").insert(batch).execute().data
        id_by_url.update({row["source_prs_url"]: row["id"] for row in inserted})
        written += len(batch)
        logger.info("written %s/%s netas", written, len(rows))

    session_rows = []
    for mp in mps:
        neta_id = id_by_url.get(mp.get("source_prs_url"))
        if not neta_id:
            continue
        for session in mp.get("sessions", []):
            session_rows.append(
                {
                    "neta_id": neta_id,
                    "session_name": session["session_name"],
                    "year": session["year"],
                    "attendance_percent": session["attendance_percent"],
                    "source_url": mp["source_prs_url"],
                }
            )

    # Replace, don't merge: PRS restates the full session history each refresh.
    neta_ids = list(id_by_url.values())
    for start in range(0, len(neta_ids), CHUNK):
        db.table("parliament_sessions").delete().in_(
            "neta_id", neta_ids[start : start + CHUNK]
        ).execute()

    for start in range(0, len(session_rows), CHUNK):
        db.table("parliament_sessions").insert(session_rows[start : start + CHUNK]).execute()

    logger.info("done: %s netas, %s session rows", written, len(session_rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
