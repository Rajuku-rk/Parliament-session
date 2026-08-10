"""Scrape ECI affidavit-portal links for the 18th Lok Sabha's MPs.

    python -m scrapers.eci_scraper --states S06          # trial: one state
    python -m scrapers.eci_scraper                       # all states

Input:  data/scraped/prs_mps.json  (who the sitting MPs are)
Output: data/scraped/eci_affidavits.json

## Why this exists

NetaTrack prints "as declared in the ECI affidavit" against every criminal case,
but until now linked only to myneta.info — a secondary aggregator. This fills
`netas.source_eci_url` with the primary record: the Commission's own candidate
page, which carries the filed affidavit itself.

## Access

affidavit.eci.gov.in/robots.txt is:

    User-agent: *
    Disallow:

An empty Disallow permits everything. (The main www.eci.gov.in host is a
different matter — it returns a hard 403 to automated requests, so nothing here
touches it.)

## How the portal works (verified 2026-08-05)

A Laravel app with a CSRF token and cascading dropdowns, driven off its own
js/common.js:

    electionType = "24-PC-GENERAL-1-46"   General Election 2024, Parliamentary
                    │  │       │     └── dbId
                    │  │       └── ElectType
                    │  └── constType (PC = Lok Sabha seat)
                    └── electionId

    POST /getElectionState   {electionId, constType, ElectType, dbId}     -> states
    POST /getElectionPhase   {..., st_code}                               -> phases
    GET  /allConstList/{st_code}/{electionId}/{constType}/{dbId}/{ElectType}/{phase}
    POST /CandidateCustomFilter {electionType, election, states, phase, constId}

Candidate profile URLs (`/show-profile/<encrypted>`) were verified to resolve
from a cold session with no cookies, so they are stable to store and cite.
"""

import argparse
import json
import logging
import re
import sys
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from bs4 import BeautifulSoup

from scrapers.base import DATA_DIR, PoliteSession, TransientFetchError, clean, write_json
from scrapers.myneta_scraper import (
    CONSTITUENCY_SIMILARITY_FLOOR,
    _initials_match,
    normalise_constituency,
    normalise_name,
    normalise_state,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

BASE = "https://affidavit.eci.gov.in"
ELECTION_TYPE = "24-PC-GENERAL-1-46"
ELECTION_ID, CONST_TYPE, ELECT_TYPE, DB_ID = "24", "PC", "GENERAL", "46"

PRS_INPUT = DATA_DIR / "prs_mps.json"
OUTPUT = DATA_DIR / "eci_affidavits.json"

# Only nominations that made it to the ballot can belong to a sitting MP.
ACCEPTED_STATUSES = {"accepted", "valid", "contesting"}


class EciSession:
    """Holds the Laravel CSRF token alongside the polite HTTP session.

    The token is bound to the session cookie, so both must travel together.
    """

    def __init__(self, polite: PoliteSession):
        self.polite = polite
        self.http = polite.session
        self.token = self._fetch_token()

    def _fetch_token(self) -> str:
        """Always fetch live — never from the page cache.

        The token is tied to the session cookie issued in the same response, so
        a cached copy pairs an old token with a new cookie and every request
        comes back 419.
        """
        self.polite.wait()
        response = self.http.get(BASE + "/", timeout=45)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        meta = soup.find("meta", {"name": "csrf-token"})
        if meta and meta.get("content"):
            return meta["content"]
        field = soup.find("input", {"name": "_token"})
        if field and field.get("value"):
            return field["value"]
        raise RuntimeError("no CSRF token on the affidavit portal home page")

    def _with_retry(self, send) -> str:
        """Run a request, renewing the CSRF token once if the session expires.

        Laravel answers an expired or mismatched token with 419. Over a crawl
        this long the session will time out at some point; re-authenticating is
        the correct response, not aborting.
        """
        response = send()
        if response.status_code == 419:
            logger.info("session expired (419) — renewing CSRF token")
            self.token = self._fetch_token()
            response = send()
        response.raise_for_status()
        return response.text

    def post(self, path: str, data: dict) -> str:
        def send():
            self.polite.wait()
            return self.http.post(BASE + path, data={"_token": self.token, **data}, timeout=45)

        return self._with_retry(send)

    def get(self, path: str) -> str:
        return self.get_query(path, {})

    def get_query(self, path: str, params: dict) -> str:
        """GET with explicit query params — the portal paginates results this way."""

        def send():
            self.polite.wait()
            return self.http.get(
                BASE + path, params={"_token": self.token, **params}, timeout=45
            )

        return self._with_retry(send)


def _options(html: str) -> list[tuple[str, str]]:
    """Parse a dropdown fragment into (value, label), dropping the placeholder."""
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for option in soup.find_all("option"):
        value = (option.get("value") or "").strip()
        label = clean(option.get_text())
        if value and label:
            out.append((value, label))
    return out


def get_states(session: EciSession) -> list[tuple[str, str]]:
    return _options(
        session.post(
            "/getElectionState",
            {
                "electionId": ELECTION_ID,
                "constType": CONST_TYPE,
                "ElectType": ELECT_TYPE,
                "dbId": DB_ID,
            },
        )
    )


def get_phases(session: EciSession, st_code: str) -> list[tuple[str, str]]:
    return _options(
        session.post(
            "/getElectionPhase",
            {
                "electionId": ELECTION_ID,
                "constType": CONST_TYPE,
                "ElectType": ELECT_TYPE,
                "dbId": DB_ID,
                "st_code": st_code,
            },
        )
    )


def get_constituencies(session: EciSession, st_code: str, phase: str) -> list[tuple[str, str]]:
    path = f"/allConstList/{st_code}/{ELECTION_ID}/{CONST_TYPE}/{DB_ID}/{ELECT_TYPE}/{phase}"
    return _options(session.get(path))


_FIELD = re.compile(r"(Party|Status|State|Constituency)\s*:\s*(.+?)(?=\s+(?:Party|Status|State|Constituency)\s*:|\s*View more|$)")


def parse_candidates(html: str) -> list[dict]:
    """Pull one record per `show-profile` link out of a results page."""
    soup = BeautifulSoup(html, "html.parser")
    records, seen = [], set()

    for anchor in soup.find_all("a", href=True):
        if "show-profile" not in anchor["href"]:
            continue
        url = anchor["href"]
        if url in seen:
            continue
        seen.add(url)

        # Climb to the enclosing card — the smallest ancestor carrying the
        # "Party :" / "Status :" labels.
        block = anchor
        text = ""
        for _ in range(6):
            block = block.parent
            if block is None:
                break
            text = " ".join(block.get_text(" ", strip=True).split())
            if "Party :" in text and "Status :" in text:
                break

        if not text:
            continue

        fields = {key.lower(): clean(value) for key, value in _FIELD.findall(text)}
        # The name is whatever precedes the first label.
        name = clean(text.split("Party :")[0]) if "Party :" in text else None

        records.append(
            {
                "name": name,
                "party": fields.get("party"),
                "status": fields.get("status"),
                "state": fields.get("state"),
                "constituency": fields.get("constituency"),
                "eci_url": url if url.startswith("http") else BASE + url,
            }
        )

    return records


_RESULT_COUNT = re.compile(r"Showing\s+\d+\s+to\s+\d+\s+of\s+(\d+)\s+results", re.I)
PAGE_SIZE = 10


def search_constituency(
    session: EciSession,
    st_code: str,
    phases: list[str],
    const_id: str,
    max_pages: int = 40,
) -> list[dict]:
    """All candidates for one seat, following pagination.

    Two portal quirks are handled here:

    * **Pagination.** 10 per page — Gandhinagar alone has 53 candidates, and the
      winner is not necessarily on page 1. Reading only the first page silently
      loses most of the field, which is how Amit Shah first came back matched to
      a stranger.
    * **Phase identifiers.** The dropdown's option *value* is not always what
      the search expects: Bhopal is listed under option value 5 but only returns
      its 41 candidates for phase 2 (that option's *label*). The mapping is not
      consistent between states, so every phase this state uses is tried until
      one returns results. A silent empty result would look identical to "this
      MP has no affidavit".
    """
    for phase in phases:
        records = _search_one_phase(session, st_code, phase, const_id, max_pages)
        if records:
            return records
    return []


def _search_one_phase(
    session: EciSession, st_code: str, phase: str, const_id: str, max_pages: int
) -> list[dict]:
    query = {
        "electionType": ELECTION_TYPE,
        "election": ELECTION_TYPE,
        "states": st_code,
        "phase": phase,
        "constId": const_id,
    }

    html = session.post("/CandidateCustomFilter", query)
    records = parse_candidates(html)

    total_match = _RESULT_COUNT.search(" ".join(BeautifulSoup(html, "html.parser").get_text(" ").split()))
    total = int(total_match.group(1)) if total_match else len(records)
    pages = min(-(-total // PAGE_SIZE), max_pages)

    seen = {r["eci_url"] for r in records}
    for page in range(2, pages + 1):
        more = parse_candidates(session.get_query("/CandidateCustomFilter", {**query, "page": page}))
        for record in more:
            if record["eci_url"] not in seen:
                seen.add(record["eci_url"])
                records.append(record)

    if total and len(records) < total:
        logger.warning(
            "seat %s/%s: portal reports %s candidates, parsed %s",
            st_code, const_id, total, len(records),
        )

    return records


def pick_mp(mp: dict, candidates: list[dict]) -> tuple[dict | None, str]:
    """Choose the candidate who is this MP, or explain why we did not.

    Same discipline as the MyNeta matcher: the constituency printed by the
    source must agree, and the name must clear a floor. A wrong pick here would
    attach the Commission's affidavit link for one person to another's profile.
    """
    prs_seat = normalise_constituency(mp.get("constituency"))
    prs_state = normalise_state(mp.get("state"))

    pool = []
    for candidate in candidates:
        seat_similarity = SequenceMatcher(
            None, normalise_constituency(candidate.get("constituency")), prs_seat
        ).ratio()
        if seat_similarity < CONSTITUENCY_SIMILARITY_FLOOR:
            continue
        if normalise_state(candidate.get("state")) != prs_state:
            continue
        pool.append(candidate)

    if not pool:
        return None, "no candidate on this page matched the MP's state and constituency"

    # Rejected and withdrawn nominations never reached the ballot, so a sitting
    # MP cannot be one — but only filter when the portal actually says.
    contesting = [c for c in pool if (c.get("status") or "").lower() in ACCEPTED_STATUSES]
    pool = contesting or pool

    mp_tokens = set(normalise_name(mp["name"]).split())
    mp_squashed = normalise_name(mp["name"]).replace(" ", "")

    best, best_score = None, 0.0
    for candidate in pool:
        cand_name = normalise_name(candidate.get("name"))
        cand_tokens = set(cand_name.split())
        if not cand_tokens or not mp_tokens:
            continue
        overlap = len(mp_tokens & cand_tokens) / max(len(mp_tokens), len(cand_tokens))
        similarity = SequenceMatcher(None, mp_squashed, cand_name.replace(" ", "")).ratio()
        score = max(overlap, similarity)
        # The Commission often records the initialised form the candidate signs
        # with: "C R PATIL" for "Chandrakant Raghunath Patil".
        if _initials_match(mp_tokens, cand_tokens):
            score = max(score, 0.9)

        # The Commission records the full legal name where PRS uses a short
        # form: "SELJA" for "Kumari Selja", "RAJESH RANJAN ALIAS PAPPU YADAV"
        # for "Rajesh Ranjan". One token set contained in the other is the same
        # person — but require at least two shared tokens, so a lone surname
        # cannot carry a match between two people on the same ballot.
        shared = mp_tokens & cand_tokens
        if len(shared) >= 2 and (mp_tokens <= cand_tokens or cand_tokens <= mp_tokens):
            score = max(score, 0.88)

        if score > best_score:
            best, best_score = candidate, score

    if best is None or best_score < 0.66:
        return None, f"best name score {best_score:.2f}" + (
            f" vs {best['name']!r}" if best else " (no candidates)"
        )

    # A candidate may file several nomination sets, each producing its own
    # affidavit page (Amit Shah has four for Gandhinagar). They are the same
    # person, so this is not ambiguity — but record the alternates rather than
    # quietly dropping them, since a later filing can supersede an earlier one.
    same_name = [
        c for c in pool
        if normalise_name(c.get("name")) == normalise_name(best.get("name"))
        and c["eci_url"] != best["eci_url"]
    ]

    return (
        {
            **best,
            "match_score": round(best_score, 3),
            "filings": 1 + len(same_name),
            "other_filing_urls": [c["eci_url"] for c in same_name],
        },
        "",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prs", type=Path, default=PRS_INPUT)
    parser.add_argument("--states", nargs="*", help="limit to these state codes, e.g. S06")
    parser.add_argument("--delay", type=float, default=2.0)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()

    if not args.prs.exists():
        logger.error("%s not found — run scrapers.prs_scraper first", args.prs)
        return 1

    prs_mps = json.loads(args.prs.read_text(encoding="utf-8"))["mps"]

    # Group the MPs we are looking for by state, so each state's cascade is
    # walked once.
    mps_by_state: dict[str, list[dict]] = {}
    for mp in prs_mps:
        mps_by_state.setdefault(normalise_state(mp.get("state")), []).append(mp)

    polite = PoliteSession(crawl_delay=args.delay, use_cache=not args.no_cache)
    session = EciSession(polite)
    logger.info("CSRF token acquired")

    states = get_states(session)
    if args.states:
        wanted = {s.upper() for s in args.states}
        states = [(code, name) for code, name in states if code.upper() in wanted]
    logger.info("%s states to walk", len(states))

    matched, unmatched, failures = [], [], []

    for st_code, st_name in states:
        state_mps = mps_by_state.get(normalise_state(st_name), [])
        if not state_mps:
            logger.warning("%s (%s): no PRS MPs for this state, skipping", st_name, st_code)
            continue

        try:
            phases = get_phases(session, st_code)
        except (TransientFetchError, Exception) as exc:  # noqa: BLE001
            logger.error("%s: phase lookup failed — %s", st_name, exc)
            failures.append({"state": st_name, "error": str(exc)[:160]})
            continue

        # A state's seats are split across polling phases; collect them all.
        # Both the option value and its label are kept as phase candidates for
        # the search, because the portal is not consistent about which it wants.
        phase_ids: list[str] = []
        for value, label in phases:
            for candidate in (value, label):
                if candidate and candidate not in phase_ids:
                    phase_ids.append(candidate)

        seats: dict[str, str] = {}
        for phase_value, _ in phases:
            try:
                for const_id, const_name in get_constituencies(session, st_code, phase_value):
                    seats[const_id] = const_name
            except Exception as exc:  # noqa: BLE001
                logger.error("%s phase %s: constituency list failed — %s", st_name, phase_value, exc)

        logger.info("%s (%s): %s MPs, %s seats across %s phase(s)",
                    st_name, st_code, len(state_mps), len(seats), len(phases))

        # Fetch each seat once, then match this state's MPs against it.
        candidates_by_seat: dict[str, list[dict]] = {}
        for const_id, const_name in seats.items():
            try:
                found = search_constituency(session, st_code, phase_ids, const_id)
                if not found:
                    logger.warning("%s / %s: no candidates in any phase", st_name, const_name)
                candidates_by_seat[normalise_constituency(const_name)] = found
            except Exception as exc:  # noqa: BLE001
                logger.error("%s / %s: search failed — %s", st_name, const_name, exc)
                failures.append({"state": st_name, "constituency": const_name, "error": str(exc)[:160]})

        for mp in state_mps:
            seat_key = normalise_constituency(mp.get("constituency"))
            candidates = candidates_by_seat.get(seat_key)
            if candidates is None:
                # Seat names differ between sources; fall back to the closest.
                best_key, best_ratio = None, 0.0
                for key in candidates_by_seat:
                    ratio = SequenceMatcher(None, key, seat_key).ratio()
                    if ratio > best_ratio:
                        best_key, best_ratio = key, ratio
                if best_key and best_ratio >= CONSTITUENCY_SIMILARITY_FLOOR:
                    candidates = candidates_by_seat[best_key]

            if not candidates:
                unmatched.append({"name": mp["name"], "state": st_name,
                                  "constituency": mp.get("constituency"),
                                  "reason": "no seat page found"})
                continue

            picked, why = pick_mp(mp, candidates)
            if picked is None:
                unmatched.append({"name": mp["name"], "state": st_name,
                                  "constituency": mp.get("constituency"), "reason": why})
                continue

            matched.append({
                "name": mp["name"],
                "source_prs_url": mp["source_prs_url"],
                "eci_name": picked["name"],
                "eci_party": picked["party"],
                "eci_status": picked["status"],
                "eci_constituency": picked["constituency"],
                "eci_state": picked["state"],
                "match_score": picked["match_score"],
                "source_eci_url": picked["eci_url"],
                "filings": picked.get("filings", 1),
                "other_filing_urls": picked.get("other_filing_urls", []),
            })

        logger.info("  running totals: %s matched, %s unmatched", len(matched), len(unmatched))

    write_json(args.out, {
        "source": "Election Commission of India — Candidate Affidavit Portal",
        "source_url": BASE,
        "election": "General Election 2024 (18th Lok Sabha)",
        "scraped_at": date.today().isoformat(),
        "count": len(matched),
        "unmatched": unmatched,
        "failures": failures,
        "mps": matched,
    })

    logger.info("done: %s matched, %s unmatched, %s failures",
                len(matched), len(unmatched), len(failures))
    return 0


if __name__ == "__main__":
    sys.exit(main())
