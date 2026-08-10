"""Curator tools — media links.

Media is the one dataset no scraper can produce: rally footage, TV interviews
and speech recordings live on publishers' own channels and have to be curated
by a person. This is that person's interface.

Rule #3 of the plan is enforced here, not merely documented: NetaTrack links to
media, it never hosts it. Submissions must be an http(s) URL pointing somewhere
else — there is no upload path, and file:// or data: URLs are rejected.
"""

import logging
from datetime import date
from urllib.parse import urlparse
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from models.schemas import MediaLink, MediaType
from routers.netas import Db
from utils.auth import RequireAdmin
from utils.queries import fetch_one

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["admin"])

# Hosts we expect. Anything else is accepted but flagged, because a curator
# adding a link from an unusual domain is worth a second look rather than a
# hard block — the plan names YouTube and news channels, not an exhaustive list.
EXPECTED_HOSTS = {
    "youtube.com", "youtu.be", "sansad.in", "loksabhatv.nic.in",
    "pib.gov.in", "ndtv.com", "abplive.com", "aajtak.in", "indiatoday.in",
}


class MediaLinkIn(BaseModel):
    neta_id: UUID
    type: MediaType
    title: str = Field(min_length=3, max_length=300)
    title_hindi: str | None = Field(None, max_length=300)
    url: str = Field(max_length=1000)
    source_name: str = Field(min_length=2, max_length=120)
    source_channel: str | None = Field(None, max_length=120)
    event_date: date | None = None
    duration_min: int | None = Field(None, ge=0, le=1440)
    language: str = "Hindi"
    thumbnail_url: str | None = Field(None, max_length=1000)

    @field_validator("url", "thumbnail_url")
    @classmethod
    def must_be_external_http(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            # Rule #3: we link out. A non-http scheme is either a mistake or an
            # attempt to embed something we would effectively be hosting.
            raise ValueError("Must be a full http(s) link to the original publisher.")
        return value


class MediaLinkOut(MediaLink):
    pass


@router.get("/whoami")
def whoami(admin: RequireAdmin):
    """Lets the UI show the curator area only to people who can actually use it."""
    return {"email": admin.email, "is_curator": True}


@router.get("/media/{neta_id}", response_model=list[MediaLinkOut])
def list_media(neta_id: UUID, admin: RequireAdmin, db: Db):
    return (
        db.table("media_links")
        .select("*")
        .eq("neta_id", str(neta_id))
        .order("event_date", desc=True)
        .execute()
        .data
        or []
    )


@router.post("/media", response_model=MediaLinkOut, status_code=201)
def add_media(payload: MediaLinkIn, admin: RequireAdmin, db: Db):
    # 404 early if the neta does not exist, rather than leaving an orphan row.
    fetch_one(db, "netas", str(payload.neta_id))

    host = (urlparse(payload.url).hostname or "").lower().removeprefix("www.")
    if not any(host == h or host.endswith("." + h) for h in EXPECTED_HOSTS):
        logger.info("curator %s added media from an unlisted host: %s", admin.email, host)

    row = {**payload.model_dump(mode="json"), "added_by": admin.email or "curator"}
    result = db.table("media_links").insert(row).execute()
    if not result.data:
        raise HTTPException(status_code=500, detail="Could not save the media link.")

    logger.info("media link added by %s for neta %s", admin.email, payload.neta_id)
    return result.data[0]


@router.delete("/media/{link_id}", status_code=204)
def delete_media(link_id: UUID, admin: RequireAdmin, db: Db):
    db.table("media_links").delete().eq("id", str(link_id)).execute()
    logger.info("media link %s removed by %s", link_id, admin.email)
