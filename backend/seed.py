"""Load data/seed/sample_netas.json into Supabase.

    python seed.py            # insert / refresh the sample rows
    python seed.py --clear    # remove them again

The fixture is FICTIONAL. It exists so the API and UI can be built before the
Phase 3 scrapers land. The script refuses to run unless ENVIRONMENT=development
so invented data can never reach a public database by accident.
"""

import argparse
import json
import sys
from pathlib import Path

from supabase import create_client

from config import get_settings

SEED_FILE = Path(__file__).resolve().parents[1] / "data" / "seed" / "sample_netas.json"

# Child tables, in the order they appear in the fixture.
CHILD_TABLES = [
    "criminal_cases",
    "assets",
    "parliament_sessions",
    "mplads",
    "promises",
    "media_links",
    "election_history",
]


def load_fixture() -> dict:
    with SEED_FILE.open(encoding="utf-8") as fh:
        return json.load(fh)


def clear(db, names: list[str]) -> None:
    """Delete the sample netas. Child rows go with them via ON DELETE CASCADE."""
    db.table("netas").delete().in_("name", names).execute()
    print(f"Cleared {len(names)} sample netas (and their child rows).")


def seed(db, fixture: dict) -> None:
    netas = fixture["netas"]
    names = [n["name"] for n in netas]

    clear(db, names)

    inserted = db.table("netas").insert(netas).execute().data
    id_by_name = {row["name"]: row["id"] for row in inserted}
    print(f"Inserted {len(inserted)} netas.")

    for table in CHILD_TABLES:
        rows = []
        for row in fixture.get(table, []):
            row = dict(row)
            neta_name = row.pop("neta")
            neta_id = id_by_name.get(neta_name)
            if neta_id is None:
                print(f"  ! {table}: no neta named {neta_name!r}, skipping row")
                continue
            row["neta_id"] = neta_id
            rows.append(row)

        if rows:
            db.table(table).insert(rows).execute()
        print(f"  {table}: {len(rows)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clear", action="store_true", help="remove sample rows and exit")
    parser.add_argument(
        "--force",
        action="store_true",
        help="allow running outside ENVIRONMENT=development",
    )
    args = parser.parse_args()

    settings = get_settings()
    if not settings.supabase_configured:
        print("SUPABASE_URL / SUPABASE_SERVICE_KEY missing — fill in backend/.env")
        return 1

    if settings.environment != "development" and not args.force:
        print(
            f"Refusing to load fictional sample data into ENVIRONMENT="
            f"{settings.environment!r}. Pass --force if you really mean it."
        )
        return 1

    db = create_client(settings.supabase_url, settings.supabase_service_key)
    fixture = load_fixture()

    if args.clear:
        clear(db, [n["name"] for n in fixture["netas"]])
    else:
        seed(db, fixture)
        print("\nDone. Try: http://localhost:8000/api/netas/search?q=sample")

    return 0


if __name__ == "__main__":
    sys.exit(main())
