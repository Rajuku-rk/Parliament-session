"""Write ECI affidavit-portal links onto the netas rows.

    python -m scrapers.load_eci --dry-run
    python -m scrapers.load_eci

Fills `netas.source_eci_url` — the Commission's own candidate page, carrying the
filed affidavit. Until now NetaTrack printed "as declared in the ECI affidavit"
while linking only to myneta.info, a secondary aggregator.

Touches nothing else. Assets and criminal cases stay as loaded from MyNeta;
this only adds the primary-source citation beside them.
"""

import argparse
import json
import logging
import sys
from pathlib import Path

from supabase import create_client

from config import get_settings
from scrapers.base import DATA_DIR

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

INPUT = DATA_DIR / "eci_affidavits.json"
CHUNK = 100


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
        "%s matched MPs in %s (scraped %s); %s unmatched upstream",
        len(mps), args.input.name, payload.get("scraped_at"), len(payload.get("unmatched", [])),
    )

    # Every row must carry a real affidavit link, keyed to an MP we can identify.
    rows = [
        mp for mp in mps
        if mp.get("source_eci_url") and mp.get("source_prs_url")
    ]
    skipped = len(mps) - len(rows)
    if skipped:
        logger.warning("%s records lack a usable URL or PRS key — skipped", skipped)

    multi = [mp for mp in rows if mp.get("filings", 1) > 1]
    logger.info("%s ready; %s have more than one nomination filing", len(rows), len(multi))

    if args.dry_run:
        for mp in rows[:5]:
            logger.info(
                "  %s (%s) -> %s…",
                mp["name"], mp.get("eci_constituency"), mp["source_eci_url"][:72],
            )
        logger.info("dry run — nothing written")
        return 0

    db = create_client(settings.supabase_url, settings.supabase_service_key)

    # One PATCH per MP, keyed on the PRS URL both scrapers share.
    #
    # Not upsert: PostgREST implements it as INSERT ... ON CONFLICT, so the
    # INSERT arm needs every NOT NULL column. Sending {id, source_eci_url}
    # alone fails on netas.name. update() issues a PATCH, which touches only
    # the column named here and leaves the rest of the row alone — which is
    # what we want, since assets and cases came from MyNeta.
    written, missing = 0, 0
    for mp in rows:
        result = (
            db.table("netas")
            .update({"source_eci_url": mp["source_eci_url"]})
            .eq("source_prs_url", mp["source_prs_url"])
            .execute()
        )
        if result.data:
            written += 1
        else:
            missing += 1
            logger.warning("not in database: %s", mp["name"])

        if written and written % 100 == 0:
            logger.info("updated %s/%s netas", written, len(rows))

    if missing:
        logger.warning("%s MPs were not found — run load_prs first", missing)

    logger.info("done: %s source_eci_url values written", written)
    return 0


if __name__ == "__main__":
    sys.exit(main())
