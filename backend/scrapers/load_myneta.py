"""Load data/scraped/myneta_mps.json into Supabase.

    python -m scrapers.load_myneta --dry-run
    python -m scrapers.load_myneta

Run after `scrapers.load_prs` — rows are matched to netas by `source_prs_url`,
so the MPs must already exist.

Writes three things:

* netas — assets, liabilities, case count, MyNeta source URL
* criminal_cases — one row per declared case, pending and convicted kept apart
* assets — one declaration row for the 2024 election

Every case row is written with source_name "ECI Affidavit (via MyNeta)" and the
candidate's MyNeta URL, because rule #3 requires the affidavit framing to travel
with the data rather than be added by the UI.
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

INPUT = DATA_DIR / "myneta_mps.json"
CHUNK = 100
ELECTION_YEAR = 2024


def case_row(neta_id: str, case: dict, source_url: str) -> dict:
    """One declared case.

    `status` records what the affidavit says — "Pending" or "Convicted" — never
    an inference. MyNeta lists these in two separate tables and that separation
    is preserved: conflating them would state that someone was convicted when
    the record says only that a case exists.
    """
    sections = " / ".join(
        part for part in [case.get("ipc_sections"), case.get("other_acts")] if part
    )
    detail = case.get("present_status") or case.get("punishment")

    return {
        "neta_id": neta_id,
        "case_type": "Declared in election affidavit",
        "section": sections or None,
        "court": case.get("court") or case.get("fir_no"),
        "status": (
            f"{case['status'].capitalize()}"
            + (f" — {detail}" if detail else "")
        ),
        "year": None,
        "source_url": source_url,
        "source_name": "ECI Affidavit (via MyNeta)",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    settings = get_settings()
    if not settings.supabase_configured:
        logger.error("SUPABASE_URL / SUPABASE_SERVICE_KEY missing")
        return 1

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    mps = payload["mps"]
    logger.info(
        "%s verified MPs in %s (scraped %s); %s rejected, %s unmatched upstream",
        len(mps), args.input.name, payload.get("scraped_at"),
        len(payload.get("rejected", [])), len(payload.get("unmatched", [])),
    )

    if args.dry_run:
        for mp in mps[:5]:
            logger.info(
                "  %s | %s | assets=%s cr liab=%s cr | pending=%s convicted=%s",
                mp["name"], mp.get("myneta_constituency"),
                mp["total_assets_cr"], mp["liabilities_cr"],
                mp["pending_cases"], mp["convicted_cases"],
            )
        with_cases = sum(1 for mp in mps if mp["criminal_cases"])
        logger.info("  %s of %s have at least one declared case", with_cases, len(mps))
        logger.info("dry run — nothing written")
        return 0

    db = create_client(settings.supabase_url, settings.supabase_service_key)
    refreshed_at = datetime.now(timezone.utc).isoformat()

    # Resolve PRS URL -> neta id.
    prs_urls = [mp["source_prs_url"] for mp in mps]
    id_by_url: dict[str, str] = {}
    for start in range(0, len(prs_urls), CHUNK):
        found = (
            db.table("netas")
            .select("id,source_prs_url")
            .in_("source_prs_url", prs_urls[start : start + CHUNK])
            .execute()
            .data
        )
        id_by_url.update({row["source_prs_url"]: row["id"] for row in found})

    missing = [mp["name"] for mp in mps if mp["source_prs_url"] not in id_by_url]
    if missing:
        logger.warning("%s MPs not found in netas (run load_prs first): %s", len(missing), missing[:5])

    updated = 0
    case_rows, asset_rows, neta_ids = [], [], []

    for mp in mps:
        neta_id = id_by_url.get(mp["source_prs_url"])
        if not neta_id:
            continue
        neta_ids.append(neta_id)

        db.table("netas").update(
            {
                "total_assets_cr": mp["total_assets_cr"],
                "liabilities_cr": mp["liabilities_cr"],
                "criminal_cases": mp["criminal_cases"],
                "source_myneta_url": mp["source_myneta_url"],
                "last_data_refresh": refreshed_at,
            }
        ).eq("id", neta_id).execute()
        updated += 1
        if updated % 50 == 0:
            logger.info("updated %s/%s netas", updated, len(mps))

        for case in mp.get("cases", []):
            case_rows.append(case_row(neta_id, case, mp["source_myneta_url"]))

        if mp["total_assets_cr"] is not None or mp["liabilities_cr"] is not None:
            asset_rows.append(
                {
                    "neta_id": neta_id,
                    "election_year": ELECTION_YEAR,
                    "total_cr": mp["total_assets_cr"],
                    "liabilities_cr": mp["liabilities_cr"],
                    "source_url": mp["source_myneta_url"],
                }
            )

    # Replace this election's rows rather than merge, so a corrected affidavit
    # does not leave the superseded version behind.
    for start in range(0, len(neta_ids), CHUNK):
        batch = neta_ids[start : start + CHUNK]
        db.table("criminal_cases").delete().in_("neta_id", batch).execute()
        db.table("assets").delete().in_("neta_id", batch).eq(
            "election_year", ELECTION_YEAR
        ).execute()

    for table, rows in [("criminal_cases", case_rows), ("assets", asset_rows)]:
        for start in range(0, len(rows), CHUNK):
            db.table(table).insert(rows[start : start + CHUNK]).execute()
        logger.info("inserted %s %s rows", len(rows), table)

    logger.info("done: %s netas updated, %s cases, %s asset rows", updated, len(case_rows), len(asset_rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
