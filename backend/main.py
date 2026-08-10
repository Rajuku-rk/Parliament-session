"""NetaTrack API — India's political accountability platform.

Run locally:  uvicorn main:app --reload
Docs:         http://localhost:8000/docs
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from models.schemas import HealthResponse
from routers import admin, ai_chat, netas, stats, users
from utils import supabase_client

logging.basicConfig(level=logging.INFO)

settings = get_settings()

DISCLAIMER = (
    "All data is sourced from official public records. Criminal case data is "
    "as self-declared in ECI election affidavits and does not imply conviction. "
    "NetaTrack expresses no opinion on any individual."
)

app = FastAPI(
    title="NetaTrack API",
    description=(
        "Public civic data on India's elected representatives, sourced from "
        "official government portals. Every data point carries its source URL."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(netas.router)
app.include_router(stats.router)
app.include_router(ai_chat.router)
app.include_router(users.router)
app.include_router(admin.router)


@app.get("/", tags=["meta"])
def root():
    return {
        "name": "NetaTrack API",
        "version": app.version,
        "docs": "/docs",
        "disclaimer": DISCLAIMER,
    }


@app.get("/health", response_model=HealthResponse, tags=["meta"])
def health():
    """Liveness plus a real round-trip to Supabase."""
    connected, detail = supabase_client.ping()
    return HealthResponse(
        status="ok" if connected else "degraded",
        environment=settings.environment,
        supabase=detail,
    )
