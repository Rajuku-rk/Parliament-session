"""Pydantic response models — mirror the Supabase schema in db/schema.sql.

Every model that carries a factual claim also carries its source URL:
Rule #1 of the plan is "no unsourced claims, ever".
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Generic, Literal, TypeVar
from uuid import UUID

from pydantic import BaseModel, Field

House = Literal["Lok Sabha", "Rajya Sabha", "MLA", "MLC"]
PromiseStatus = Literal["pending", "fulfilled", "broken", "partial", "unknown"]
MediaType = Literal[
    "rally", "interview", "parliament_speech", "press_conference", "debate", "other"
]


class NetaSummary(BaseModel):
    """Trimmed shape used by search results and list endpoints."""

    id: UUID
    name: str
    name_hindi: str | None = None
    photo_url: str | None = None
    house: House | None = None
    party: str | None = None
    state: str
    constituency: str | None = None
    attendance_percent: Decimal | None = None
    criminal_cases: int | None = 0
    total_assets_cr: Decimal | None = None
    # False when the source does not publish activity metrics for this member
    # (PRS prints "N/A" for union ministers). Their counts are NULL, not 0 —
    # the UI must say "not tracked" rather than render a zero.
    metrics_tracked: bool = True


class Neta(NetaSummary):
    """Full profile row."""

    constituency_type: str | None = None
    dob: date | None = None
    education: str | None = None
    profession: str | None = None
    bio: str | None = None
    bio_hindi: str | None = None
    term_start: date | None = None
    term_end: date | None = None
    is_active: bool = True

    age_years: int | None = None
    gender: str | None = None

    # None (not 0) wherever the source does not publish the figure.
    questions_asked: int | None = None
    questions_answered: int | None = None
    debates_participated: int | None = None
    bills_introduced: int | None = None
    bills_passed: int | None = None

    liabilities_cr: Decimal | None = None

    source_prs_url: str | None = None
    source_myneta_url: str | None = None
    source_eci_url: str | None = None
    last_data_refresh: datetime | None = None
    # The window the source's figures cover, e.g. "Data corresponds to the
    # period from 24-06-2024 to 30-07-2026." Shown so stale data reads as stale.
    data_period_note: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class CriminalCase(BaseModel):
    id: UUID
    neta_id: UUID
    case_type: str | None = None
    section: str | None = None
    court: str | None = None
    status: str | None = None
    year: int | None = None
    source_url: str | None = None
    source_name: str = "ECI Affidavit"


class AssetDeclaration(BaseModel):
    id: UUID
    neta_id: UUID
    election_year: int | None = None
    movable_cr: Decimal | None = None
    immovable_cr: Decimal | None = None
    liabilities_cr: Decimal | None = None
    total_cr: Decimal | None = None
    source_url: str | None = None


class ParliamentSession(BaseModel):
    id: UUID
    neta_id: UUID
    session_name: str | None = None
    year: int | None = None
    total_days: int | None = None
    days_attended: int | None = None
    # PRS publishes a percentage per session, not day counts. When present this
    # is the authoritative figure; day counts stay null for PRS-sourced rows.
    attendance_percent: Decimal | None = None
    questions_asked: int | None = None
    debates: int | None = None
    source_url: str | None = None


class ParliamentActivity(BaseModel):
    """One debate or question, attributed to one member.

    Attribution comes from the official `mp_code`, so unlike the scraped
    sources this is an exact match rather than a name-similarity judgement.
    """

    id: UUID
    neta_id: UUID
    kind: Literal["debate", "question"]
    loksabha: int | None = None
    session_no: int | None = None
    title: str
    activity_type: str | None = None
    ministry: str | None = None
    keywords: list[str] | None = None
    activity_date: date | None = None
    source_url: str


class Promise(BaseModel):
    id: UUID
    neta_id: UUID
    promise_text: str
    promise_hindi: str | None = None
    category: str | None = None
    date_made: date | None = None
    source_url: str | None = None
    source_name: str | None = None
    status: PromiseStatus = "unknown"
    evidence_url: str | None = None


class Mplads(BaseModel):
    id: UUID
    neta_id: UUID
    financial_year: str | None = None
    allocated_cr: Decimal | None = None
    released_cr: Decimal | None = None
    utilized_cr: Decimal | None = None
    projects_sanctioned: int = 0
    projects_completed: int = 0
    source_url: str | None = None


class MediaLink(BaseModel):
    id: UUID
    neta_id: UUID
    type: MediaType | None = None
    title: str
    title_hindi: str | None = None
    url: str
    source_name: str
    source_channel: str | None = None
    event_date: date | None = None
    duration_min: int | None = None
    language: str = "Hindi"
    thumbnail_url: str | None = None


class ElectionResult(BaseModel):
    id: UUID
    neta_id: UUID
    election_year: int | None = None
    election_type: str | None = None
    constituency: str | None = None
    state: str | None = None
    party: str | None = None
    votes_received: int | None = None
    vote_percent: Decimal | None = None
    result: Literal["won", "lost"] | None = None
    margin: int | None = None
    source_url: str | None = None


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Standard list envelope: results plus enough info to paginate."""

    items: list[T]
    total: int = Field(description="Total rows matching the filter, ignoring paging")
    limit: int
    offset: int


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    environment: str
    supabase: str
