"""Aggregate / lookup endpoints used to populate filters and the home page."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from supabase import Client

from utils.supabase_client import get_supabase

router = APIRouter(prefix="/api/stats", tags=["stats"])

Db = Annotated[Client, Depends(get_supabase)]


class Counts(BaseModel):
    lok_sabha: int
    rajya_sabha: int
    mla: int
    mlc: int
    states: int
    total: int


def _distinct(db: Client, column: str) -> list[str]:
    """PostgREST has no DISTINCT, so pull the column and dedupe here.

    Fine at NetaTrack's scale (a few thousand rows, one text column). If the
    table grows past that, move this to a Postgres view or an RPC.
    """
    rows = db.table("netas").select(column).execute().data or []
    values = {row[column] for row in rows if row.get(column)}
    return sorted(values)


@router.get("/states", response_model=list[str])
def list_states(db: Db):
    return _distinct(db, "state")


@router.get("/parties", response_model=list[str])
def list_parties(db: Db):
    return _distinct(db, "party")


@router.get("/counts", response_model=Counts)
def get_counts(db: Db):
    """Numbers behind the home-page stats bar."""
    rows = db.table("netas").select("house,state").eq("is_active", True).execute().data or []

    by_house: dict[str, int] = {}
    for row in rows:
        house = row.get("house")
        if house:
            by_house[house] = by_house.get(house, 0) + 1

    return Counts(
        lok_sabha=by_house.get("Lok Sabha", 0),
        rajya_sabha=by_house.get("Rajya Sabha", 0),
        mla=by_house.get("MLA", 0),
        mlc=by_house.get("MLC", 0),
        states=len({row["state"] for row in rows if row.get("state")}),
        total=len(rows),
    )
