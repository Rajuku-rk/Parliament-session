"""Scrape ECI affidavit data (criminal cases, assets, liabilities) from MyNeta.

    python -m scrapers.myneta_scraper --index-only     # build the candidate index
    python -m scrapers.myneta_scraper --limit 5        # trial run
    python -m scrapers.myneta_scraper                  # all matched MPs

Input:  data/scraped/prs_mps.json  (who the sitting MPs are)
Output: data/scraped/myneta_index.json, data/scraped/myneta_mps.json

## What this deliberately does not do

MyNeta's bulk winners listing (`action=show_winners`) renders roughly every ninth
row through an obfuscated JavaScript block rather than as HTML. That is a
deliberate anti-bulk-scraping measure, and this scraper does not decode it or
touch that page at all.

Instead it uses only pages MyNeta serves as plain HTML and that robots.txt
permits (robots.txt disallows only `*printer=true` and `*print=true`):

* `index.php?action=show_constituencies&state_id=N` — 36 requests, one per state,
  listing every candidate with their `candidate_id`.
* `candidate.php?candidate_id=N` — one per sitting MP.

Who counts as a sitting MP comes from PRS, not from MyNeta's winners table.

## Page structure (verified 2026-08-04, LokSabha2024)

A candidate page carries several tables. Identified by their header cells rather
than by position, because the count varies between candidates:

* "Assets:" / "Liabilities:" summary pair
* pending-cases table — header includes "Charges Framed"
* convicted-cases table — header includes "Punishment Imposed"

Pending and convicted are separate tables on the source, and are kept separate
here. Collapsing them would misstate the record and break rule #3.
"""

import argparse
import json
import logging
import re
import sys
import unicodedata
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from scrapers.base import DATA_DIR, PoliteSession, TransientFetchError, clean, write_json

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

BASE = "https://www.myneta.info"
ELECTION = "LokSabha2024"
STATE_URL = f"{BASE}/{ELECTION}/index.php?action=show_constituencies&state_id={{}}"
CANDIDATE_URL = f"{BASE}/{ELECTION}/candidate.php?candidate_id={{}}"

PRS_INPUT = DATA_DIR / "prs_mps.json"
INDEX_OUTPUT = DATA_DIR / "myneta_index.json"
OUTPUT = DATA_DIR / "myneta_mps.json"

CONSTITUENCY_URL = f"{BASE}/{ELECTION}/index.php?action=show_candidates&constituency_id={{}}"
CONSTITUENCY_INDEX = DATA_DIR / "myneta_constituencies.json"

STATE_IDS = range(1, 37)
# Observed ids run into the 500s (Akola = 265). Probed with a stop-after-misses
# guard rather than assumed to be exactly 1..543.
CONSTITUENCY_ID_RANGE = range(1, 800)

# "Rs 3,09,16,833 ~ 3 Crore" -> 30916833
_RUPEES = re.compile(r"Rs[\s ]*([\d,]+)")
_NON_ALNUM = re.compile(r"[^a-z0-9 ]")
# Constituency decorations: "ADILABAD (ST)" -> "adilabad"
_RESERVATION = re.compile(r"\s*\((sc|st|general)\)\s*$", re.I)

CRORE = 10_000_000


def normalise_constituency(value: str | None) -> str:
    """Strip reservation suffixes, punctuation and *all* whitespace.

    Whitespace has to go, not just collapse: PRS writes "Coochbehar" where
    MyNeta writes "COOCH BEHAR (SC)", and "Mumbai North West" against
    "MUMBAI NORTH - WEST".
    """
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", value).lower()
    text = _RESERVATION.sub("", text)
    return "".join(_NON_ALNUM.sub("", text).split())


# The two sources transliterate seat names differently — Kurnoolu/Kurnool,
# Patliputra/Pataliputra, Bardhaman/Burdwan. Measured across every rejected
# pair, real variants scored 0.81–1.00 while the one genuine wrong-person match
# (Bahraich vs Ghaziabad) scored 0.22, so 0.80 separates them with a wide
# margin. Kept deliberately high: this check is the last thing standing between
# a fuzzy name match and one person's criminal record on another's profile.
CONSTITUENCY_SIMILARITY_FLOOR = 0.80


def _initials_match(left: set[str], right: set[str]) -> bool:
    """True for pairs like {chandrakant, raghunath, patil} vs {c, r, patil}.

    Requires a shared full-length word (the surname) so initials alone can never
    carry a match on their own.
    """
    long_left = {t for t in left if len(t) > 1}
    long_right = {t for t in right if len(t) > 1}
    if not (long_left & long_right):
        return False

    short, full = (right, left) if len(long_right) < len(long_left) else (left, right)
    initials = {t for t in short if len(t) == 1}
    if not initials:
        return False

    available = {t[0] for t in full if len(t) > 1}
    return initials <= available


def normalise_state(value: str | None) -> str:
    """PRS says 'Jammu And Kashmir'; MyNeta says 'JAMMU & KASHMIR'."""
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", value).lower().replace("&", " and ")
    text = " ".join(_NON_ALNUM.sub(" ", text).split())
    return _STATE_ALIASES.get(text, text)


def normalise_name(value: str | None) -> str:
    """Drop honorifics and punctuation so PRS and MyNeta spellings line up."""
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", value).lower()
    text = _NON_ALNUM.sub(" ", text)
    tokens = [
        token
        for token in text.split()
        if token not in {"dr", "shri", "smt", "prof", "adv", "mr", "mrs", "ms", "kum", "md"}
    ]

    # "Kumari" is an honorific in leading position ("Kumari Selja", whom the ECI
    # records simply as "SELJA") but a real name elsewhere, so only strip it at
    # the front and never down to nothing.
    if len(tokens) > 1 and tokens[0] == "kumari":
        tokens = tokens[1:]

    return " ".join(tokens) or " ".join(text.split())


def rupees_to_crore(text: str | None) -> float | None:
    """Parse the exact rupee figure, never the rounded '~ 3 Crore' label.

    "Nil" is a *declared* zero and returns 0.0, not None. The distinction
    matters both ways: None means we hold no figure, 0.0 means the affidavit
    states there is nothing. Collapsing them would either hide a real
    declaration or invent one.
    """
    if not text:
        return None

    bare = text.replace("\xa0", " ").strip().lower()
    if bare.startswith("rs"):
        bare = bare[2:]
    if bare.strip(" .~+-") in {"nil", "none", "n/a", "0"}:
        return 0.0

    match = _RUPEES.search(text.replace(" ", " "))
    if not match:
        return None
    digits = match.group(1).replace(",", "")
    if not digits:
        return None
    return round(int(digits) / CRORE, 4)


# --------------------------------------------------------------------------
# Index: constituency -> candidates
# --------------------------------------------------------------------------


# Greedy to the final ")" — the Delhi heading is "List of Candidates (DELHI (NCT))"
# and a non-greedy match truncates it to "DELHI (NCT".
_STATE_HEADING = re.compile(r"List of Candidates\s*\((.+)\)\s*$", re.I)
# "List of Candidates - AKOLA:MAHARASHTRA ( Comparison Chart )"
_CONSTITUENCY_HEADING = re.compile(r"List of Candidates\s*-\s*(.+?)\s*:\s*([^(]+)", re.I)

# PRS and MyNeta name a few states differently.
_STATE_ALIASES = {
    "delhi nct": "delhi",
    "nct of delhi": "delhi",
    "dadra and nagar haveli and daman and diu": "dadra and nagar haveli",
    "orissa": "odisha",
    "pondicherry": "puducherry",
    "uttaranchal": "uttarakhand",
}


def build_index(session: PoliteSession) -> list[dict]:
    """One request per state (36 total). Returns every candidate with their state.

    The state listing is a flat table with no constituency column — MyNeta has no
    per-constituency page — so constituency is not available here. It is read
    later from each candidate page's own breadcrumb and used to verify the match.
    """
    entries: list[dict] = []

    for state_id in STATE_IDS:
        state_name = None
        found = 0
        page = 1
        last_page = 1

        while page <= last_page:
            url = STATE_URL.format(state_id) + (f"&page={page}" if page > 1 else "")
            try:
                soup = session.soup(url)
            except Exception as exc:  # noqa: BLE001
                logger.error("state %s page %s failed: %s", state_id, page, exc)
                break

            if page == 1:
                for heading in soup.find_all(["h2", "h3", "h4"]):
                    match = _STATE_HEADING.search(heading.get_text(" ", strip=True))
                    if match:
                        state_name = clean(match.group(1))
                        break
                # The listing is 18 rows per page; the "Last" link carries the
                # true page count (UP alone runs to 43 pages).
                pages = [
                    int(m.group(1))
                    for a in soup.find_all("a", href=True)
                    if (m := re.search(r"[?&]page=(\d+)", a["href"]))
                ]
                last_page = max(pages) if pages else 1

            for anchor in soup.find_all("a", href=True):
                match = re.search(r"candidate_id=(\d+)", anchor["href"])
                name = clean(anchor.get_text())
                if match and name:
                    entries.append(
                        {
                            "candidate_id": int(match.group(1)),
                            "name": name,
                            "state_id": state_id,
                            "state": state_name,
                        }
                    )
                    found += 1
            page += 1

        logger.info(
            "state %s (%s): %s candidates over %s page(s)", state_id, state_name, found, last_page
        )

    # The same anchor can appear twice on a page; keep one row per candidate.
    unique = {entry["candidate_id"]: entry for entry in entries}
    return sorted(unique.values(), key=lambda e: e["candidate_id"])


def build_constituency_index(session: PoliteSession) -> list[dict]:
    """Walk `action=show_candidates&constituency_id=N` for every constituency.

    Better than the state listing for two reasons: constituency is the correct
    match key (one winner each), and a candidate hidden from the paginated state
    listing may still be visible on their own constituency page.

    Rows obfuscated by MyNeta's JavaScript are still not readable here and are
    simply absent — see the module docstring. Nothing is decoded.
    """
    entries: list[dict] = []
    consecutive_misses = 0
    network_failures: list[int] = []

    for constituency_id in CONSTITUENCY_ID_RANGE:
        try:
            soup = session.soup(CONSTITUENCY_URL.format(constituency_id))
        except TransientFetchError as exc:
            # Network trouble says nothing about whether this id exists, so it
            # must not count toward the end-of-range guard.
            logger.error("constituency %s network failure: %s", constituency_id, exc)
            network_failures.append(constituency_id)
            continue
        except Exception as exc:  # noqa: BLE001
            logger.error("constituency %s failed: %s", constituency_id, exc)
            consecutive_misses += 1
            if consecutive_misses >= 30:
                break
            continue

        state, constituency = _breadcrumb_listing(soup)
        candidates = []
        for anchor in soup.find_all("a", href=True):
            match = re.search(r"candidate_id=(\d+)", anchor["href"])
            name = clean(anchor.get_text())
            if match and name:
                candidates.append({"candidate_id": int(match.group(1)), "name": name})

        if not candidates or not constituency:
            consecutive_misses += 1
            if consecutive_misses >= 30:
                logger.info("stopping at id %s after 30 empty pages", constituency_id)
                break
            continue

        consecutive_misses = 0
        seen: set[int] = set()
        for candidate in candidates:
            if candidate["candidate_id"] in seen:
                continue
            seen.add(candidate["candidate_id"])
            entries.append(
                {
                    **candidate,
                    "constituency_id": constituency_id,
                    "constituency": constituency,
                    "state": state,
                }
            )

        logger.info(
            "constituency %s (%s, %s): %s candidates",
            constituency_id, constituency, state, len(seen),
        )

    if network_failures:
        logger.warning(
            "%s constituency ids could not be fetched (network): %s",
            len(network_failures), network_failures[:20],
        )

    return entries


def _breadcrumb_listing(soup) -> tuple[str | None, str | None]:
    """State and constituency for a constituency listing page.

    The page's own heading names the constituency; the state is the
    `show_constituencies` crumb.
    """
    state = None
    for anchor in soup.find_all("a", href=True):
        if "action=show_constituencies" in anchor["href"]:
            text = clean(anchor.get_text())
            if text and text.upper() != "ALL CONSTITUENCIES":
                state = text
                break

    # "List of Candidates - AKOLA:MAHARASHTRA ( Comparison Chart )"
    constituency = None
    for heading in soup.find_all(["h2", "h3", "h4"]):
        match = _CONSTITUENCY_HEADING.search(" ".join(heading.get_text(" ", strip=True).split()))
        if match:
            constituency = clean(match.group(1))
            state = state or clean(match.group(2))
            break

    return state, constituency


def match_mps(prs_mps: list[dict], index: list[dict]) -> tuple[list[dict], list[dict]]:
    """Propose a MyNeta candidate_id for each PRS MP, by state + name.

    This is only a *proposal*. Every match is confirmed afterwards against the
    constituency printed on the candidate's own page before any data is kept —
    see `verify_match`. Attaching one person's criminal record to another is the
    worst failure this platform could have, so nothing is accepted on a name
    resemblance alone.
    """
    by_state: dict[str, list[dict]] = {}
    by_seat: dict[tuple[str, str], list[dict]] = {}
    for entry in index:
        by_state.setdefault(normalise_state(entry["state"]), []).append(entry)
        if entry.get("constituency"):
            seat = (normalise_state(entry["state"]), normalise_constituency(entry["constituency"]))
            by_seat.setdefault(seat, []).append(entry)

    # MyNeta lists the winner first on a constituency page — verified across all
    # 520 seats we could pair with PRS (517 exact, 3 differing only by spacing).
    # That makes position a stronger signal than name similarity, but it is an
    # observed convention rather than a documented one, so it is only ever used
    # to *corroborate* a name match. If the convention ever changes, matches
    # stop being confirmed rather than silently attaching to the wrong person.
    first_in_seat = {seat: rows[0]["candidate_id"] for seat, rows in by_seat.items() if rows}

    matched, unmatched = [], []

    for mp in prs_mps:
        key = normalise_state(mp.get("state"))
        # Prefer the candidates from this MP's own constituency when the index
        # carries constituencies — a far smaller and more accurate pool than the
        # whole state, which can hold a thousand names.
        seat = (key, normalise_constituency(mp.get("constituency")))
        candidates = by_seat.get(seat) or by_state.get(key, [])
        if not candidates:
            unmatched.append(
                {"name": mp["name"], "state": mp.get("state"), "reason": f"no state {key!r}"}
            )
            continue

        mp_name = normalise_name(mp["name"])
        mp_tokens = set(mp_name.split())
        mp_squashed = mp_name.replace(" ", "")

        scored = []
        for candidate in candidates:
            cand_name = normalise_name(candidate["name"])
            cand_tokens = set(cand_name.split())
            if not cand_tokens or not mp_tokens:
                continue

            overlap = len(mp_tokens & cand_tokens)
            score = overlap / max(len(mp_tokens), len(cand_tokens))

            cand_squashed = cand_name.replace(" ", "")

            # Spacing differs between the two sources often enough to matter
            # ("Bhupathiraju Srinivasa Varma" vs "Bhupathi Raju Srinivasa
            # Varma"). Compare with spaces removed as well and keep the better
            # score. Still only a proposal — the constituency check decides.
            if cand_squashed == mp_squashed:
                score = max(score, 1.0)

            # Transliteration differs constantly: Akshay/Akshaya,
            # Agrawal/Agarwal, Purandeswari/Purandheshwari. Character
            # similarity catches these; it is only safe because the pool here
            # is a single constituency and the winner is verified afterwards.
            score = max(score, SequenceMatcher(None, mp_squashed, cand_squashed).ratio())

            # Initialised forms: "C R Patil" for "Chandrakant Raghunath Patil".
            if _initials_match(mp_tokens, cand_tokens):
                score = max(score, 0.9)

            # Listed first in their constituency — i.e. the seat's winner. Only
            # lifts a candidate that already resembles the MP by name; it never
            # promotes a stranger.
            if (
                first_in_seat.get(seat) == candidate["candidate_id"]
                and score >= 0.4
            ):
                score = max(score, 0.95)

            scored.append((score, candidate))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        best_score, best = scored[0] if scored else (0.0, None)

        # Two thirds of the name tokens must agree. Below that we would be
        # guessing, so the MP is reported for manual review instead.
        if best and best_score >= 0.66:
            matched.append(
                {
                    **mp,
                    "myneta_candidate_id": best["candidate_id"],
                    "myneta_name": best["name"],
                    "match_score": round(best_score, 3),
                    # Kept so a rejected first choice can fall back to the runner-up.
                    "alternates": [
                        {"candidate_id": c["candidate_id"], "name": c["name"], "score": round(s, 3)}
                        for s, c in scored[1:4]
                        if s >= 0.66
                    ],
                }
            )
        else:
            unmatched.append(
                {
                    "name": mp["name"],
                    "state": mp.get("state"),
                    "constituency": mp.get("constituency"),
                    "reason": f"best name score {best_score:.2f}"
                    + (f" vs {best['name']!r}" if best else ""),
                }
            )

    return matched, unmatched


def verify_match(mp: dict, parsed: dict) -> str | None:
    """Confirm the fetched page is really this MP. Returns a reason on failure.

    Both state and constituency must agree. Constituency alone is not unique —
    Aurangabad, Hamirpur, Nanded and Maharajganj each name a seat in two
    different states — so matching on it alone could file one MP's affidavit
    under another's name.
    """
    page_constituency = normalise_constituency(parsed.get("myneta_constituency"))
    prs_constituency = normalise_constituency(mp.get("constituency"))
    if not page_constituency:
        return "candidate page has no constituency breadcrumb"

    similarity = SequenceMatcher(None, page_constituency, prs_constituency).ratio()
    if similarity < CONSTITUENCY_SIMILARITY_FLOOR:
        return (
            f"constituency mismatch ({similarity:.2f}): PRS {mp.get('constituency')!r} "
            f"vs MyNeta {parsed.get('myneta_constituency')!r}"
        )

    # State must match outright — it is a short, closed vocabulary with aliases
    # already handled, so there is no reason to allow slack here.
    page_state = normalise_state(parsed.get("myneta_state"))
    prs_state = normalise_state(mp.get("state"))
    if not page_state:
        return "candidate page has no state breadcrumb"
    if page_state != prs_state:
        return f"state mismatch: PRS {mp.get('state')!r} vs MyNeta {parsed.get('myneta_state')!r}"

    parsed["match_confidence"] = round(similarity, 3)
    return None


# --------------------------------------------------------------------------
# Candidate page
# --------------------------------------------------------------------------


def _table_by_header(soup, *required: str):
    """Find a table whose header row contains all the given phrases."""
    wanted = [phrase.lower() for phrase in required]
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if not rows:
            continue
        header = " ".join(c.get_text(" ", strip=True).lower() for c in rows[0].find_all(["td", "th"]))
        if all(phrase in header for phrase in wanted):
            return table
    return None


def _case_rows(table, status: str) -> list[dict]:
    if table is None:
        return []

    rows = table.find_all("tr")
    headers = [clean(c.get_text(" ", strip=True)) or "" for c in rows[0].find_all(["td", "th"])]

    cases = []
    for tr in rows[1:]:
        cells = [clean(c.get_text(" ", strip=True)) for c in tr.find_all("td")]
        if not cells or not any(cells):
            continue
        joined = " ".join(c for c in cells if c)
        if "no cases" in joined.lower():
            continue

        record = dict(zip(headers, cells))
        cases.append(
            {
                "status": status,
                "serial": record.get("Serial No."),
                "fir_no": record.get("FIR No."),
                "case_no": record.get("Case No."),
                "court": record.get("Court"),
                "ipc_sections": record.get("IPC Sections Applicable"),
                "other_acts": next(
                    (v for k, v in record.items() if k.startswith("Other Details")), None
                ),
                "charges_framed": record.get("Charges Framed"),
                "charges_framed_date": next(
                    (v for k, v in record.items() if "charges were framed" in k.lower()), None
                ),
                "appeal_filed": record.get("Appeal Filed"),
                "present_status": next(
                    (v for k, v in record.items() if "present status" in k.lower()), None
                ),
                "punishment": record.get("Punishment Imposed"),
                "convicted_date": next(
                    (v for k, v in record.items() if "convicted" in k.lower()), None
                ),
            }
        )
    return cases


def _breadcrumb(soup) -> tuple[str | None, str | None]:
    """The candidate page links back to its state and constituency — the ground
    truth used to verify we fetched the right person.

    The two crumbs use different actions: the state links to
    `action=show_constituencies&state_id=N`, the constituency to
    `action=show_candidates&constituency_id=N`.
    """
    state = constituency = None

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        text = clean(anchor.get_text())
        if not text or text.upper() == "ALL CONSTITUENCIES":
            continue
        if state is None and "action=show_constituencies" in href:
            state = text
        elif constituency is None and "action=show_candidates" in href:
            constituency = text
        if state and constituency:
            break

    return state, constituency


def parse_candidate(soup, url: str) -> dict:
    state, constituency = _breadcrumb(soup)
    assets_cr = liabilities_cr = None
    for table in soup.find_all("table"):
        for tr in table.find_all("tr"):
            cells = [clean(c.get_text(" ", strip=True)) for c in tr.find_all(["td", "th"])]
            if len(cells) < 2 or not cells[0]:
                continue
            label = cells[0].lower()
            if label.startswith("assets") and assets_cr is None:
                assets_cr = rupees_to_crore(cells[1])
            elif label.startswith("liabilities") and liabilities_cr is None:
                liabilities_cr = rupees_to_crore(cells[1])

    pending = _case_rows(_table_by_header(soup, "charges framed"), "pending")
    convicted = _case_rows(_table_by_header(soup, "punishment imposed"), "convicted")

    return {
        "myneta_state": state,
        "myneta_constituency": constituency,
        "total_assets_cr": assets_cr,
        "liabilities_cr": liabilities_cr,
        "pending_cases": len(pending),
        "convicted_cases": len(convicted),
        "criminal_cases": len(pending) + len(convicted),
        "cases": pending + convicted,
        "source_myneta_url": url,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prs", type=Path, default=PRS_INPUT)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--delay", type=float, default=5.0)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--index-only", action="store_true")
    args = parser.parse_args()

    session = PoliteSession(crawl_delay=args.delay, use_cache=not args.no_cache)

    # Constituency index first (accurate match key); state index as a fallback
    # for anyone their constituency page does not show.
    if CONSTITUENCY_INDEX.exists() and not args.no_cache:
        constituency_index = json.loads(CONSTITUENCY_INDEX.read_text(encoding="utf-8"))["candidates"]
        logger.info("reusing constituency index of %s candidates", len(constituency_index))
    else:
        constituency_index = build_constituency_index(session)
        write_json(
            CONSTITUENCY_INDEX,
            {"election": ELECTION, "count": len(constituency_index), "candidates": constituency_index},
        )

    if INDEX_OUTPUT.exists() and not args.no_cache:
        state_index = json.loads(INDEX_OUTPUT.read_text(encoding="utf-8"))["candidates"]
        logger.info("reusing state index of %s candidates", len(state_index))
    else:
        state_index = build_index(session)
        write_json(INDEX_OUTPUT, {"election": ELECTION, "count": len(state_index), "candidates": state_index})

    known = {entry["candidate_id"] for entry in constituency_index}
    index = constituency_index + [e for e in state_index if e["candidate_id"] not in known]
    logger.info(
        "index: %s from constituency pages + %s extra from state pages = %s",
        len(constituency_index), len(index) - len(constituency_index), len(index),
    )

    if args.index_only:
        return 0

    if not args.prs.exists():
        logger.error("%s not found — run scrapers.prs_scraper first", args.prs)
        return 1

    prs_mps = json.loads(args.prs.read_text(encoding="utf-8"))["mps"]
    matched, unmatched = match_mps(prs_mps, index)
    logger.info("matched %s of %s MPs (%s unmatched)", len(matched), len(prs_mps), len(unmatched))
    for miss in unmatched[:20]:
        logger.warning("  unmatched: %s (%s) — %s", miss["name"], miss.get("constituency"), miss["reason"])

    targets = matched[: args.limit] if args.limit else matched

    records, failures, rejected = [], [], []
    for i, mp in enumerate(targets, 1):
        # Try the best name match, then any runner-up, until the constituency on
        # the page agrees with PRS. If none does, this MP is skipped entirely
        # rather than recorded against the wrong person.
        attempts = [
            {"candidate_id": mp["myneta_candidate_id"], "name": mp["myneta_name"]},
            *mp.get("alternates", []),
        ]

        accepted = None
        reasons = []
        for attempt in attempts:
            url = CANDIDATE_URL.format(attempt["candidate_id"])
            try:
                parsed = parse_candidate(session.soup(url), url)
            except Exception as exc:  # noqa: BLE001
                logger.error("[%s/%s] FETCH FAILED %s — %s", i, len(targets), url, exc)
                failures.append({"url": url, "name": mp["name"], "error": str(exc)})
                continue

            problem = verify_match(mp, parsed)
            if problem:
                reasons.append(f"{attempt['name']!r}: {problem}")
                continue

            accepted = {
                **parsed,
                "name": mp["name"],
                "myneta_name": attempt["name"],
                "source_prs_url": mp["source_prs_url"],
            }
            break

        if accepted is None:
            logger.warning("[%s/%s] REJECTED %s — %s", i, len(targets), mp["name"], "; ".join(reasons) or "no candidate verified")
            rejected.append({"name": mp["name"], "constituency": mp.get("constituency"), "reasons": reasons})
            continue

        records.append(accepted)
        logger.info(
            "[%s/%s] %s (%s) — assets=%s cr, pending=%s, convicted=%s",
            i, len(targets), mp["name"], accepted["myneta_constituency"],
            accepted["total_assets_cr"], accepted["pending_cases"], accepted["convicted_cases"],
        )

    write_json(
        OUTPUT,
        {
            "source": "MyNeta / ADR — ECI affidavit declarations",
            "election": ELECTION,
            "scraped_at": date.today().isoformat(),
            "count": len(records),
            "unmatched": unmatched,
            "rejected": rejected,
            "failures": failures,
            "mps": records,
        },
    )
    logger.info(
        "done: %s verified, %s rejected on verification, %s unmatched by name, %s fetch failures",
        len(records), len(rejected), len(unmatched), len(failures),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
