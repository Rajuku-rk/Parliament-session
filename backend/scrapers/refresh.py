"""Refresh jobs — scrape a source, then load it.

    python -m scrapers.refresh --job attendance      # daily
    python -m scrapers.refresh --job affidavits      # monthly
    python -m scrapers.refresh --list

Each job is a scrape followed by its loader, run in one process so a partial
scrape never reaches the database: if the scrape step fails, the load never
runs and the previous data stays as it was.

Designed to be driven by an external scheduler — Render Cron Jobs, GitHub
Actions, Windows Task Scheduler — rather than a long-lived worker, so nothing
has to stay running between refreshes. `scheduler.py` provides the long-running
alternative where that is preferred.

Cadence follows the plan:
  attendance  daily    — PRS updates while Parliament sits
  affidavits  monthly  — assets and declared cases change only at an election
  ids         monthly  — the official roster changes on by-elections
"""

import argparse
import logging
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)


@dataclass
class Job:
    name: str
    cadence: str
    description: str
    steps: list[list[str]] = field(default_factory=list)


JOBS = {
    "attendance": Job(
        name="attendance",
        cadence="daily",
        description="PRS attendance, questions and debates",
        steps=[
            ["-m", "scrapers.prs_scraper", "--no-cache"],
            ["-m", "scrapers.load_prs"],
        ],
    ),
    "affidavits": Job(
        name="affidavits",
        cadence="monthly",
        description="MyNeta assets and declared cases, then ECI affidavit links",
        steps=[
            ["-m", "scrapers.myneta_scraper", "--no-cache"],
            ["-m", "scrapers.load_myneta"],
            ["-m", "scrapers.eci_scraper"],
            ["-m", "scrapers.load_eci"],
        ],
    ),
    "debates": Job(
        name="debates",
        cadence="weekly",
        description="Debate records from the official sansad.in API",
        steps=[["-m", "scrapers.sansad_activity", "--kind", "debate", "--load"]],
    ),
    "ids": Job(
        name="ids",
        cadence="monthly",
        description="Official Lok Sabha member ids from sansad.in",
        steps=[["-m", "scrapers.sansad_ids"]],
    ),
}


def run_job(name: str, dry_run: bool = False) -> bool:
    job = JOBS.get(name)
    if job is None:
        logger.error("unknown job %r — try --list", name)
        return False

    logger.info("=== %s (%s): %s ===", job.name, job.cadence, job.description)
    started = time.monotonic()

    for step in job.steps:
        command = [sys.executable, *step]
        logger.info("run: %s", " ".join(step))
        if dry_run:
            continue

        # Run from backend/ — the scraper modules import `config` and `utils`
        # as top-level packages, which only resolve from there.
        result = subprocess.run(command, cwd=BACKEND_DIR)
        if result.returncode != 0:
            # Stop the chain: a failed scrape must not be followed by a load
            # that would write a truncated file over good data.
            logger.error("step failed (exit %s) — aborting %s", result.returncode, job.name)
            return False

    logger.info("=== %s finished in %.0fs ===", job.name, time.monotonic() - started)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", help="job name, or 'all'")
    parser.add_argument("--list", action="store_true", help="show available jobs")
    parser.add_argument("--dry-run", action="store_true", help="print the steps only")
    args = parser.parse_args()

    if args.list or not args.job:
        print("Available jobs:\n")
        for job in JOBS.values():
            print(f"  {job.name:12} {job.cadence:8} {job.description}")
            for step in job.steps:
                print(f"               └─ {' '.join(step)}")
        print("\nRun one with:  python -m scrapers.refresh --job <name>")
        return 0

    names = list(JOBS) if args.job == "all" else [args.job]
    logger.info("refresh started %s", datetime.now(timezone.utc).isoformat(timespec="seconds"))

    failed = [name for name in names if not run_job(name, args.dry_run)]
    if failed:
        logger.error("failed: %s", ", ".join(failed))
        return 1

    logger.info("all jobs completed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
