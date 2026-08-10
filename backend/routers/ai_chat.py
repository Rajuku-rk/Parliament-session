"""AI chat — answers questions about one neta from that neta's own data.

Two things this endpoint refuses to do:

* Answer without a neta. Every question is scoped to one profile, so the model
  always has a bounded set of facts and cannot free-associate about Indian
  politics.
* Publish a response that breaks the policy. `ai_policy.find_violations` runs on
  the generated text; a breach is replaced with a neutral refusal and logged,
  never shown.
"""

import logging
from datetime import date
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from supabase import Client

from config import get_settings
from models.schemas import Neta
from routers.netas import Db
from utils import ai_policy, mistral_client
from utils.auth import RequireUser
from utils.queries import fetch_children, fetch_one

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ai", tags=["ai"])


class ChatRequest(BaseModel):
    neta_id: UUID
    question: str = Field(min_length=3, max_length=500)


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict]
    disclaimer: str
    queries_used: int
    queries_limit: int


class QuotaResponse(BaseModel):
    queries_used: int
    queries_limit: int
    resets_on: date


def _quota_row(db: Client, user_id: str, email: str | None) -> dict:
    """Fetch the caller's usage row, creating or resetting it as needed.

    The counter lives in Postgres, not in process memory: the API runs on a free
    tier that sleeps and may run more than one instance, so an in-memory counter
    would reset on every wake and be bypassable by hitting a second instance.
    """
    today = date.today().isoformat()

    existing = db.table("users").select("*").eq("id", user_id).limit(1).execute().data
    if not existing:
        row = {"id": user_id, "email": email, "ai_queries_used": 0, "ai_queries_date": today}
        db.table("users").insert(row).execute()
        return row

    row = existing[0]
    if str(row.get("ai_queries_date")) != today:
        db.table("users").update({"ai_queries_used": 0, "ai_queries_date": today}).eq(
            "id", user_id
        ).execute()
        row["ai_queries_used"] = 0
        row["ai_queries_date"] = today
    return row


@router.get("/quota", response_model=QuotaResponse)
def get_quota(user: RequireUser, db: Db):
    limit = get_settings().ai_free_queries_per_day
    row = _quota_row(db, user.id, user.email)
    return QuotaResponse(
        queries_used=row.get("ai_queries_used") or 0,
        queries_limit=limit,
        resets_on=date.today(),
    )


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, user: RequireUser, db: Db):
    settings = get_settings()
    limit = settings.ai_free_queries_per_day

    row = _quota_row(db, user.id, user.email)
    used = row.get("ai_queries_used") or 0
    if used >= limit:
        raise HTTPException(
            status_code=429,
            detail=f"You have used all {limit} free AI questions for today. "
                   "The full profile data stays available without limit.",
        )

    neta_id = str(payload.neta_id)
    neta = fetch_one(db, "netas", neta_id)
    cases = fetch_children(db, "criminal_cases", neta_id, order_by="year")
    assets = fetch_children(db, "assets", neta_id, order_by="election_year")
    sessions = fetch_children(db, "parliament_sessions", neta_id, order_by="year")

    context = mistral_client.build_context(neta, cases, assets, sessions)
    answer = mistral_client.ask(context, payload.question)

    # Count the query whether or not the answer survives review — the model call
    # was made, and not counting failures would let quota be farmed by asking
    # things designed to trip the filter.
    db.table("users").update({"ai_queries_used": used + 1, "ai_queries_date": date.today().isoformat()}).eq(
        "id", user.id
    ).execute()

    violations = ai_policy.find_violations(answer)
    if violations:
        logger.warning(
            "AI policy breach for neta %s, question %r: %s",
            neta_id, payload.question[:80], "; ".join(violations),
        )
        answer = ai_policy.REFUSAL

    sources = [
        {"name": name, "url": url}
        for name, url in [
            ("PRS India", neta.get("source_prs_url")),
            ("ECI affidavit", neta.get("source_eci_url")),
            ("MyNeta / ADR", neta.get("source_myneta_url")),
        ]
        if url
    ]

    return ChatResponse(
        answer=answer,
        sources=sources,
        disclaimer=ai_policy.disclaimer_for(payload.question),
        queries_used=used + 1,
        queries_limit=limit,
    )
