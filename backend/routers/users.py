"""Private user scorecards.

Rule #4 of the plan: a user's ratings are theirs alone. They are never
published, never aggregated into public figures, and never visible to anyone
else.

Row Level Security on `user_scorecards` enforces that for the anon key, but this
API talks to Supabase with the **service_role** key, which bypasses RLS
entirely. So every query here filters on the caller's own id explicitly. The
database policy is the second line of defence, not the first.
"""

import logging
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from routers.netas import Db
from utils.auth import RequireUser

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/users", tags=["users"])

Score = int | None


class ScorecardIn(BaseModel):
    neta_id: UUID
    score_attendance: Score = Field(None, ge=1, le=5)
    score_parliament: Score = Field(None, ge=1, le=5)
    score_local_dev: Score = Field(None, ge=1, le=5)
    score_promises: Score = Field(None, ge=1, le=5)
    score_background: Score = Field(None, ge=1, le=5)
    personal_notes: str | None = Field(None, max_length=2000)


class ScorecardOut(ScorecardIn):
    updated_at: datetime | None = None


def _ensure_user_row(db, user_id: str, email: str | None) -> None:
    """user_scorecards references users(id), so that row must exist first."""
    existing = db.table("users").select("id").eq("id", user_id).limit(1).execute().data
    if not existing:
        db.table("users").insert({"id": user_id, "email": email}).execute()


@router.get("/scorecard/{neta_id}", response_model=ScorecardOut | None)
def get_scorecard(neta_id: UUID, user: RequireUser, db: Db):
    """The caller's own scorecard for one neta, or null if they have not rated it."""
    rows = (
        db.table("user_scorecards")
        .select("*")
        .eq("user_id", user.id)  # never widen this: see module docstring
        .eq("neta_id", str(neta_id))
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


@router.put("/scorecard", response_model=ScorecardOut)
def save_scorecard(payload: ScorecardIn, user: RequireUser, db: Db):
    """Create or replace the caller's scorecard for one neta."""
    _ensure_user_row(db, user.id, user.email)

    row = {
        **payload.model_dump(mode="json"),
        "user_id": user.id,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    existing = (
        db.table("user_scorecards")
        .select("id")
        .eq("user_id", user.id)
        .eq("neta_id", str(payload.neta_id))
        .limit(1)
        .execute()
        .data
    )

    if existing:
        result = (
            db.table("user_scorecards")
            .update(row)
            .eq("id", existing[0]["id"])
            .eq("user_id", user.id)  # belt and braces: never update another user's row
            .execute()
        )
    else:
        result = db.table("user_scorecards").insert(row).execute()

    if not result.data:
        raise HTTPException(status_code=500, detail="Could not save your scorecard.")
    return result.data[0]


@router.delete("/scorecard/{neta_id}", status_code=204)
def delete_scorecard(neta_id: UUID, user: RequireUser, db: Db):
    db.table("user_scorecards").delete().eq("user_id", user.id).eq(
        "neta_id", str(neta_id)
    ).execute()
