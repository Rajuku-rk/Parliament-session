"""Scrape MP records from PRS India's MP Track.

    python -m scrapers.prs_scraper --limit 10          # small trial run
    python -m scrapers.prs_scraper                     # all MPs (slow: crawl-delay 10s)
    python -m scrapers.prs_scraper --no-cache          # force refetch

Output: data/scraped/prs_mps.json

Page structure this parser depends on (verified 2026-08-04 against
prsindia.org/mptrack, 18th Lok Sabha):

* Listing `/mptrack?page=N` — 9 `div.views-row` per page. `page=0` and `page=1`
  return the same first page, so results are deduped by profile URL.
* Profile page:
  - `div.mp_profile_header_info` — label/value pairs keyed off `div.field-label`
    text ("State :", "Constituency :", "Party :", "Start of Term :", …). Parsed by
    label rather than CSS class because the classes are reused (`mp_state` wraps
    both State and Party; `age` wraps three different fields).
  - `div.parliamentary-performance-details` — four boxes, `.mp-attendance`,
    `.mp-debate`, `.mp-questions`, `.mp-pmb`. Each holds three `.field-item`s in
    the order [this MP, national average, state average]; we take the first.
  - First `table.views-table` — session-wise attendance (Session | Attendance).

If PRS restructures the page, the parser raises rather than silently writing
nulls — a missing figure must never look like a real zero.
"""

import argparse
import logging
import re
import sys
from datetime import date
from pathlib import Path

from scrapers.base import DATA_DIR, PoliteSession, clean, write_json

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

BASE = "https://prsindia.org"
LISTING = f"{BASE}/mptrack"
OUTPUT = DATA_DIR / "prs_mps.json"

# "West Bengal ( 41 more MPs )" -> "West Bengal"
_MORE_MPS = re.compile(r"\s*\(\s*\d+\s*more MPs?\s*\)\s*$", re.I)
_PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s*%")
_YEAR = re.compile(r"(19|20)\d{2}")
# "Data corresponds to the period from 24-06-2024 to 30-07-2026."
_DATA_PERIOD = re.compile(r"Data corresponds to the period from[^.]*\.", re.I)


class ParseError(RuntimeError):
    """The page did not look the way we expect. Better to stop than guess."""


def strip_more_mps(value: str | None) -> str | None:
    return clean(_MORE_MPS.sub("", value)) if value else None


def to_percent(text: str | None) -> float | None:
    if not text:
        return None
    match = _PERCENT.search(text)
    return float(match.group(1)) if match else None


def to_int(text: str | None) -> int | None:
    if not text:
        return None
    match = re.search(r"-?\d+", text.replace(",", ""))
    return int(match.group()) if match else None


def to_iso_date(text: str | None) -> str | None:
    """PRS writes dates as DD-MM-YYYY."""
    if not text:
        return None
    match = re.match(r"(\d{2})-(\d{2})-(\d{4})", text.strip())
    if not match:
        return None
    day, month, year = match.groups()
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def collect_profile_urls(
    session: PoliteSession, max_pages: int = 200, want: int | None = None
) -> list[str]:
    """Walk the paginated listing until a page adds nothing new.

    `want` stops early once we have enough URLs, so a trial run does not have to
    crawl all ~61 listing pages before it can fetch its first profile.
    """
    urls: list[str] = []
    seen: set[str] = set()

    for page in range(max_pages):
        soup = session.soup(f"{LISTING}?page={page}")
        anchors = soup.select("div.view-content > div.views-row h3 a[href]")
        if not anchors:
            logger.info("page %s: no rows, stopping", page)
            break

        added = 0
        for anchor in anchors:
            href = anchor["href"]
            url = href if href.startswith("http") else BASE + href
            if url not in seen:
                seen.add(url)
                urls.append(url)
                added += 1

        logger.info("page %s: %s rows, %s new (total %s)", page, len(anchors), added, len(urls))

        if want is not None and len(urls) >= want:
            break
        # page=0 and page=1 alias, so one duplicate page is expected; two in a
        # row means we have run off the end of the list.
        if added == 0 and page > 1:
            break

    return urls


def _labelled_fields(header) -> dict[str, str]:
    """Map "State :" -> "West Bengal" from the profile header block."""
    fields: dict[str, str] = {}
    for label_div in header.select("div.field-label"):
        key = clean(label_div.get_text())
        if not key:
            continue
        key = key.rstrip(":").strip().lower()
        parent = label_div.parent
        # The value is everything in the wrapper except the label itself.
        text = clean(parent.get_text(" ", strip=True).replace(label_div.get_text(" ", strip=True), "", 1))
        if text:
            fields[key] = text
    return fields


def _activity(soup) -> dict[str, str | None]:
    """First .field-item in each stat box is this MP's own figure."""
    box = soup.select_one("div.parliamentary-performance-details")
    if box is None:
        raise ParseError("no div.parliamentary-performance-details")

    out: dict[str, str | None] = {}
    for key, selector in [
        ("attendance", "div.mp-attendance"),
        ("debates", "div.mp-debate"),
        ("questions", "div.mp-questions"),
        ("private_member_bills", "div.mp-pmb"),
    ]:
        panel = box.select_one(selector)
        item = panel.select_one(".field-item") if panel else None
        out[key] = clean(item.get_text()) if item else None
    return out


def _sessions(soup) -> list[dict]:
    """First views-table on the page is the session-wise attendance table."""
    table = soup.select_one("table.views-table")
    if table is None:
        return []

    headers = [clean(th.get_text()) or "" for th in table.select("th")]
    if len(headers) < 2 or "session" not in headers[0].lower():
        # Not the attendance table — do not misread the debates table as one.
        return []

    rows = []
    for tr in table.select("tr"):
        cells = [clean(td.get_text()) for td in tr.find_all("td")]
        if len(cells) < 2 or not cells[0]:
            continue
        year_match = _YEAR.search(cells[0])
        rows.append(
            {
                "session_name": cells[0],
                "year": int(year_match.group()) if year_match else None,
                "attendance_percent": to_percent(cells[1]),
            }
        )
    return rows


def parse_data_period(soup) -> str | None:
    """PRS states the window its figures cover. Carry it through so a stale
    attendance number is visibly stale rather than silently presented as current."""
    match = _DATA_PERIOD.search(soup.get_text(" ", strip=True))
    return clean(match.group()) if match else None


def parse_profile(soup, url: str) -> dict:
    header = soup.select_one("div.mp_profile_header_info")
    if header is None:
        raise ParseError(f"no div.mp_profile_header_info at {url}")

    name_node = header.select_one("h1")
    name = clean(name_node.get_text()) if name_node else None
    if not name:
        raise ParseError(f"no name at {url}")

    fields = _labelled_fields(header)
    activity = _activity(soup)

    photo = soup.select_one("div.mp_profile_header_info img")
    photo_url = photo["src"] if photo and photo.get("src") else None
    if photo_url and photo_url.startswith("/"):
        photo_url = BASE + photo_url

    end_of_term = fields.get("end of term")

    # PRS prints "N/A" for attendance on MPs it does not track these metrics for
    # (union ministers, in practice) and shows a literal 0 for their debates and
    # questions next to "NA" averages. That 0 is "not tracked", not a measured
    # zero — publishing it as one would be a false statement about a real
    # person. Flag the record so the UI can say so instead of showing a count.
    raw_attendance = (activity["attendance"] or "").strip().upper()
    metrics_tracked = raw_attendance not in {"N/A", "NA", ""}

    return {
        "name": name,
        "photo_url": photo_url,
        "house": "Lok Sabha",
        "state": strip_more_mps(fields.get("state")),
        "constituency": clean(fields.get("constituency")),
        "party": strip_more_mps(fields.get("party")),
        "nature_of_membership": fields.get("nature of membership"),
        "term_start": to_iso_date(fields.get("start of term")),
        # "In Office" is a status, not a date — leave the date null in that case.
        "term_end": to_iso_date(end_of_term),
        "term_end_raw": end_of_term,
        "term_number": fields.get("no. of term"),
        # PRS publishes age and gender; the netas table has neither column yet,
        # so they are captured here and dropped by the loader. See load_prs.py.
        "age": to_int(fields.get("age")),
        "gender": fields.get("gender"),
        "education": fields.get("education"),
        "metrics_tracked": metrics_tracked,
        "attendance_raw": clean(activity["attendance"]),
        "attendance_percent": to_percent(activity["attendance"]) if metrics_tracked else None,
        "debates_participated": to_int(activity["debates"]) if metrics_tracked else None,
        "questions_asked": to_int(activity["questions"]) if metrics_tracked else None,
        "private_member_bills": to_int(activity["private_member_bills"]) if metrics_tracked else None,
        "sessions": _sessions(soup),
        "source_prs_url": url,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="stop after N MPs (for trial runs)")
    parser.add_argument("--delay", type=float, default=10.0, help="seconds between live requests")
    parser.add_argument("--no-cache", action="store_true", help="ignore the on-disk page cache")
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()

    session = PoliteSession(crawl_delay=args.delay, use_cache=not args.no_cache)

    logger.info("collecting profile URLs…")
    urls = collect_profile_urls(session, want=args.limit)
    logger.info("found %s MP profiles", len(urls))

    if args.limit:
        urls = urls[: args.limit]

    records, failures = [], []
    data_period = None
    for index, url in enumerate(urls, 1):
        try:
            soup = session.soup(url)
            data_period = data_period or parse_data_period(soup)
            records.append(parse_profile(soup, url))
            logger.info("[%s/%s] %s", index, len(urls), records[-1]["name"])
        except Exception as exc:  # noqa: BLE001 - one bad page must not end the run
            logger.error("[%s/%s] FAILED %s — %s", index, len(urls), url, exc)
            failures.append({"url": url, "error": f"{type(exc).__name__}: {exc}"})

    write_json(
        args.out,
        {
            "source": "PRS India MP Track",
            "source_url": LISTING,
            "scraped_at": date.today().isoformat(),
            "data_period": data_period,
            "house": "Lok Sabha (18th)",
            "count": len(records),
            "failures": failures,
            "mps": records,
        },
    )

    logger.info("done: %s parsed, %s failed", len(records), len(failures))
    return 1 if failures and not records else 0


if __name__ == "__main__":
    sys.exit(main())
