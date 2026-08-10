"""Shared plumbing for the NetaTrack scrapers.

Two things matter here and both are about being a good citizen of somebody
else's server:

* **Crawl delay.** prsindia.org/robots.txt asks for `Crawl-delay: 10`. We honour
  it. A full backfill is therefore slow by design — that is the correct trade.
* **On-disk cache.** Every fetched page is written to data/scraped/cache/. Re-runs
  and parser iteration hit the cache, so we never pull the same page twice while
  developing.
"""

import hashlib
import json
import logging
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "scraped"
CACHE_DIR = DATA_DIR / "cache"

USER_AGENT = (
    "NetaTrackBot/0.1 (+https://netatrack.in; civic data aggregation; "
    "contact: grievance@netatrack.in)"
)


class TransientFetchError(RuntimeError):
    """Network failure after retries — distinct from a page that does not exist.

    Callers walking an id range must not treat this as "past the end", or one
    dropped connection silently truncates the crawl.
    """


class PoliteSession:
    """A requests session that waits between hits and caches what it fetches."""

    def __init__(self, crawl_delay: float = 10.0, use_cache: bool = True, timeout: int = 30):
        self.crawl_delay = crawl_delay
        self.use_cache = use_cache
        self.timeout = timeout
        self._last_request = 0.0
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": USER_AGENT})
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def _cache_path(self, url: str) -> Path:
        digest = hashlib.sha256(url.encode()).hexdigest()[:20]
        return CACHE_DIR / f"{digest}.html"

    def wait(self) -> None:
        """Block until the crawl delay has elapsed, then mark a request as sent.

        Public so callers that issue their own requests through `session` —
        POST-driven forms, which this cache cannot key — still pace themselves.
        """
        elapsed = time.monotonic() - self._last_request
        if elapsed < self.crawl_delay:
            time.sleep(self.crawl_delay - elapsed)
        self._last_request = time.monotonic()

    @property
    def session(self) -> requests.Session:
        """The underlying session, for requests this class does not wrap."""
        return self._session

    def get(self, url: str, retries: int = 3) -> str:
        cache_file = self._cache_path(url)
        if self.use_cache and cache_file.exists():
            logger.debug("cache hit %s", url)
            return cache_file.read_text(encoding="utf-8")

        last_error: Exception | None = None
        for attempt in range(retries):
            # Space out live requests by the crawl delay.
            elapsed = time.monotonic() - self._last_request
            if elapsed < self.crawl_delay:
                time.sleep(self.crawl_delay - elapsed)

            logger.info("GET %s%s", url, f" (retry {attempt})" if attempt else "")
            try:
                response = self._session.get(url, timeout=self.timeout)
                self._last_request = time.monotonic()
                response.raise_for_status()
            except requests.RequestException as exc:
                # A dropped connection or DNS blip is transient — back off and
                # retry rather than let it look like a missing page.
                self._last_request = time.monotonic()
                last_error = exc
                if attempt < retries - 1:
                    backoff = self.crawl_delay * (2**attempt)
                    logger.warning("%s — retrying in %.0fs", type(exc).__name__, backoff)
                    time.sleep(backoff)
                continue

            response.encoding = response.encoding or "utf-8"
            cache_file.write_text(response.text, encoding="utf-8")
            return response.text

        raise TransientFetchError(f"{url}: {last_error}") from last_error

    def soup(self, url: str) -> BeautifulSoup:
        return BeautifulSoup(self.get(url), "html.parser")


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    logger.info("wrote %s", path)


def clean(text: str | None) -> str | None:
    """Collapse whitespace; return None for empties."""
    if text is None:
        return None
    value = " ".join(text.split())
    return value or None
