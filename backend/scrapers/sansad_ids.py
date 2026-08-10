"""Attach the official Lok Sabha member id (`mp_code`) to each neta.

    python -m scrapers.sansad_ids --dry-run
    python -m scrapers.sansad_ids

Requires migration db/migrations/002_mp_code.sql.

Source: sansad.in's own JSON API, no auth and no scraping —
`api_ls/member/getMemberAttendanceMemberWise?loksabha=18&session=N` returns the
official roster (mpsno, name, constituency, state) for every sitting member.

The same number appears as `mpCode` in the debates API, verified against the
attendance roster. Storing it converts every future join — debates, questions,
official attendance — from fuzzy name matching into an exact lookup.
"""

import argparse
import json
import logging
import sys
from datetime import date
from difflib import SequenceMatcher

import requests
from supabase import create_client

from config import get_settings
from scrapers.base import DATA_DIR, USER_AGENT
from scrapers.myneta_scraper import (
    CONSTITUENCY_SIMILARITY_FLOOR,
    _initials_match,
    normalise_constituency,
    normalise_name,
    normalise_state,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

API = "https://sansad.in/api_ls"
LOKSABHA = "18"
PRS_INPUT = DATA_DIR / "prs_mps.json"
OUTPUT = DATA_DIR / "sansad_mp_codes.json"

HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}


def fetch_roster() -> dict[int, dict]:
    """Official members, gathered across every session of the 18th Lok Sabha.

    Sessions are unioned because the roster changes: members who died, resigned
    or won a by-election appear only in the sessions they served.
    """
    sessions = requests.get(
        f"{API}/business/getAllLoksabhaAndSession", timeout=45, headers=HEADERS
    ).json()
    ls = next((x for x in sessions if str(x["loksabha"]) == LOKSABHA), None)
    if ls is None:
        raise RuntimeError(f"Lok Sabha {LOKSABHA} not in the session list")

    roster: dict[int, dict] = {}
    for session in ls["sessions"]:
        session_no = session["sessionNo"]
        try:
            rows = requests.get(
                f"{API}/member/getMemberAttendanceMemberWise",
                params={"loksabha": LOKSABHA, "session": str(session_no)},
                timeout=45,
                headers=HEADERS,
            ).json()
        except Exception as exc:  # noqa: BLE001
            logger.warning("session %s roster failed: %s", session_no, exc)
            continue

        for row in rows:
            roster.setdefault(row["mpsno"], row)
        logger.info("session %s: %s members (roster now %s)", session_no, len(rows), len(roster))

    return roster


def match(prs_mps: list[dict], roster: dict[int, dict]) -> tuple[list[dict], list[dict]]:
    """Pair each MP with their official record on constituency + state + name."""
    by_seat: dict[tuple[str, str], list[dict]] = {}
    for row in roster.values():
        key = (normalise_state(row.get("state")), normalise_constituency(row.get("constituency")))
        by_seat.setdefault(key, []).append(row)

    matched, unmatched = [], []

    for mp in prs_mps:
        state = normalise_state(mp.get("state"))
        seat = normalise_constituency(mp.get("constituency"))

        pool = by_seat.get((state, seat))
        if pool is None:
            # Seat spellings differ between sources; take the closest in-state.
            best_key, best_ratio = None, 0.0
            for key in by_seat:
                if key[0] != state:
                    continue
                ratio = SequenceMatcher(None, key[1], seat).ratio()
                if ratio > best_ratio:
                    best_key, best_ratio = key, ratio
            if best_key and best_ratio >= CONSTITUENCY_SIMILARITY_FLOOR:
                pool = by_seat[best_key]

        if not pool:
            unmatched.append({"name": mp["name"], "state": mp.get("state"),
                              "constituency": mp.get("constituency"),
                              "reason": "no official record for this seat"})
            continue

        mp_tokens = set(normalise_name(mp["name"]).split())
        mp_squashed = normalise_name(mp["name"]).replace(" ", "")

        best, best_score = None, 0.0
        for row in pool:
            cand = normalise_name(row.get("memberName"))
            cand_tokens = set(cand.split())
            if not cand_tokens or not mp_tokens:
                continue
            score = max(
                len(mp_tokens & cand_tokens) / max(len(mp_tokens), len(cand_tokens)),
                SequenceMatcher(None, mp_squashed, cand.replace(" ", "")).ratio(),
            )
            if _initials_match(mp_tokens, cand_tokens):
                score = max(score, 0.9)
            shared = mp_tokens & cand_tokens
            if len(shared) >= 2 and (mp_tokens <= cand_tokens or cand_tokens <= mp_tokens):
                score = max(score, 0.88)

            # One squashed name being a prefix of the other: the House lists
            # "Hema Malini" where PRS records "Hemamalini Dharmendra Deol".
            # Requires 10+ characters so a short given name cannot carry it,
            # and the seat is already pinned to one constituency.
            cand_squashed = cand.replace(" ", "")
            shorter, longer = sorted((mp_squashed, cand_squashed), key=len)
            if len(shorter) >= 10 and longer.startswith(shorter):
                score = max(score, 0.88)

            if score > best_score:
                best, best_score = row, score

        if best is None or best_score < 0.66:
            unmatched.append({"name": mp["name"], "state": mp.get("state"),
                              "constituency": mp.get("constituency"),
                              "reason": f"best name score {best_score:.2f}"
                                        + (f" vs {best['memberName']!r}" if best else "")})
            continue

        matched.append({
            "name": mp["name"],
            "source_prs_url": mp["source_prs_url"],
            "mp_code": best["mpsno"],
            "official_name": best["memberName"],
            "official_constituency": best.get("constituency"),
            "match_score": round(best_score, 3),
        })

    return matched, unmatched


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    settings = get_settings()
    if not settings.supabase_configured:
        logger.error("SUPABASE_URL / SUPABASE_SERVICE_KEY missing")
        return 1

    prs_mps = json.loads(PRS_INPUT.read_text(encoding="utf-8"))["mps"]
    roster = fetch_roster()
    logger.info("official roster: %s members", len(roster))

    matched, unmatched = match(prs_mps, roster)
    logger.info("matched %s of %s MPs (%s unmatched)", len(matched), len(prs_mps), len(unmatched))
    for miss in unmatched[:10]:
        logger.warning("  unmatched: %s (%s) — %s", miss["name"], miss.get("constituency"), miss["reason"])

    # An mp_code must never land on two different MPs.
    seen: dict[int, str] = {}
    duplicates = []
    for row in matched:
        if row["mp_code"] in seen:
            duplicates.append((row["name"], seen[row["mp_code"]], row["mp_code"]))
        seen[row["mp_code"]] = row["name"]
    if duplicates:
        logger.error("DUPLICATE mp_code assignments — refusing to write: %s", duplicates[:5])
        return 1

    payload = {
        "source": "sansad.in api_ls (official Lok Sabha API)",
        "loksabha": LOKSABHA,
        "scraped_at": date.today().isoformat(),
        "count": len(matched),
        "unmatched": unmatched,
        "mps": matched,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("wrote %s", OUTPUT)

    if args.dry_run:
        for row in matched[:5]:
            logger.info("  %s -> mp_code %s (%s)", row["name"], row["mp_code"], row["official_name"])
        logger.info("dry run — nothing written to the database")
        return 0

    db = create_client(settings.supabase_url, settings.supabase_service_key)

    written, missing = 0, 0
    for row in matched:
        # PATCH, not upsert: upsert is INSERT..ON CONFLICT and would need every
        # NOT NULL column. See load_eci.py for the same reasoning.
        result = (
            db.table("netas")
            .update({"mp_code": row["mp_code"]})
            .eq("source_prs_url", row["source_prs_url"])
            .execute()
        )
        if result.data:
            written += 1
        else:
            missing += 1
        if written and written % 100 == 0:
            logger.info("updated %s/%s", written, len(matched))

    if missing:
        logger.warning("%s MPs not found in the database — run load_prs first", missing)
    logger.info("done: %s mp_code values written", written)
    return 0


if __name__ == "__main__":
    sys.exit(main())
