"""Neta search, profile and per-neta data endpoints."""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from postgrest.exceptions import APIError
from supabase import Client

from models.schemas import (
    AssetDeclaration,
    CriminalCase,
    ElectionResult,
    MediaLink,
    Mplads,
    ParliamentActivity,
    Neta,
    NetaSummary,
    Page,
    ParliamentSession,
    Promise,
)
from utils.queries import fetch_children, fetch_one, sanitize_search_term
from utils.supabase_client import get_supabase

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/netas", tags=["netas"])

Db = Annotated[Client, Depends(get_supabase)]

SUMMARY_COLUMNS = (
    "id,name,name_hindi,photo_url,house,party,state,constituency,"
    "attendance_percent,criminal_cases,total_assets_cr,metrics_tracked"
)


@router.get("/search", response_model=Page[NetaSummary])
def search_netas(
    db: Db,
    q: str | None = Query(None, description="Name or constituency, partial match"),
    state: str | None = None,
    party: str | None = None,
    house: str | None = Query(None, description="Lok Sabha | Rajya Sabha | MLA | MLC"),
    active_only: bool = True,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """Search netas with optional filters. Results are summaries, not full profiles."""
    query = db.table("netas").select(SUMMARY_COLUMNS, count="exact")

    if q:
        term = sanitize_search_term(q)
        if term:
            query = query.or_(
                f"name.ilike.%{term}%,"
                f"name_hindi.ilike.%{term}%,"
                f"constituency.ilike.%{term}%"
            )
    if state:
        query = query.eq("state", state)
    if party:
        query = query.eq("party", party)
    if house:
        query = query.eq("house", house)
    if active_only:
        query = query.eq("is_active", True)

    result = query.order("name").range(offset, offset + limit - 1).execute()

    return Page[NetaSummary](
        items=result.data or [],
        total=result.count or 0,
        limit=limit,
        offset=offset,
    )


@router.get("/{neta_id}", response_model=Neta)
def get_neta(neta_id: UUID, db: Db):
    """Full profile for one neta."""
    return fetch_one(db, "netas", str(neta_id))


@router.get("/{neta_id}/attendance", response_model=list[ParliamentSession])
def get_attendance(neta_id: UUID, db: Db):
    """Session-wise attendance. Source: PRS India."""
    return fetch_children(db, "parliament_sessions", str(neta_id), order_by="year")


@router.get("/{neta_id}/criminal", response_model=list[CriminalCase])
def get_criminal_cases(neta_id: UUID, db: Db):
    """Cases *as self-declared in the ECI election affidavit* — not convictions."""
    return fetch_children(db, "criminal_cases", str(neta_id), order_by="year")


@router.get("/{neta_id}/assets", response_model=list[AssetDeclaration])
def get_assets(neta_id: UUID, db: Db):
    """Asset declarations per election. Source: ECI affidavit."""
    return fetch_children(db, "assets", str(neta_id), order_by="election_year")


@router.get("/{neta_id}/mplads", response_model=list[Mplads])
def get_mplads(neta_id: UUID, db: Db):
    """MPLADS fund allocation and utilisation. Source: mplads.gov.in."""
    return fetch_children(db, "mplads", str(neta_id), order_by="financial_year")


@router.get("/{neta_id}/promises", response_model=list[Promise])
def get_promises(neta_id: UUID, db: Db):
    """Public promises with tracked status. Each carries its own source."""
    return fetch_children(db, "promises", str(neta_id), order_by="date_made")


@router.get("/{neta_id}/media", response_model=list[MediaLink])
def get_media(neta_id: UUID, db: Db):
    """Rally / interview / speech links. NetaTrack links only — never re-hosts."""
    return fetch_children(db, "media_links", str(neta_id), order_by="event_date")


@router.get("/{neta_id}/activity", response_model=Page[ParliamentActivity])
def get_activity(
    neta_id: UUID,
    db: Db,
    kind: str = Query("debate", description="debate | question"),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """Debate and question records, newest first.

    Paged rather than returned whole: an active member has hundreds of rows and
    the profile page only shows the most recent.
    """
    try:
        result = (
            db.table("parliament_activity")
            .select("*", count="exact")
            .eq("neta_id", str(neta_id))
            .eq("kind", kind)
            .order("activity_date", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
    except APIError as exc:
        # Migration 003 not applied yet. Degrade to an empty list rather than
        # 500 the whole Parliament tab — attendance still renders. The log line
        # is the signal for whoever deploys; users just see nothing here.
        if getattr(exc, "code", None) == "PGRST205" or "parliament_activity" in str(exc):
            logger.warning("parliament_activity table missing — run db/migrations/003")
            return Page[ParliamentActivity](items=[], total=0, limit=limit, offset=offset)
        raise

    return Page[ParliamentActivity](
        items=result.data or [], total=result.count or 0, limit=limit, offset=offset
    )


@router.get("/{neta_id}/elections", response_model=list[ElectionResult])
def get_election_history(neta_id: UUID, db: Db):
    """Contest history. Source: ECI."""
    return fetch_children(db, "election_history", str(neta_id), order_by="election_year")
