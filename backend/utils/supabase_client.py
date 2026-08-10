"""Supabase connection.

The client is created lazily so the API can still boot (and serve /health)
when credentials are missing — you get a clear 503 instead of a crash on import.
"""

import logging

from fastapi import HTTPException
from supabase import Client, create_client

from config import get_settings

logger = logging.getLogger(__name__)

_client: Client | None = None


def get_supabase() -> Client:
    """FastAPI dependency returning a cached Supabase client."""
    global _client

    if _client is not None:
        return _client

    settings = get_settings()
    if not settings.supabase_configured:
        raise HTTPException(
            status_code=503,
            detail=(
                "Supabase is not configured. Set SUPABASE_URL and "
                "SUPABASE_SERVICE_KEY in backend/.env"
            ),
        )

    _client = create_client(settings.supabase_url, settings.supabase_service_key)
    logger.info("Supabase client initialised for %s", settings.supabase_url)
    return _client


def ping() -> tuple[bool, str]:
    """Cheap connectivity check used by /health. Never raises."""
    settings = get_settings()
    if not settings.supabase_configured:
        return False, "not configured"

    try:
        client = create_client(settings.supabase_url, settings.supabase_service_key)
        client.table("netas").select("id", count="exact").limit(1).execute()
        return True, "connected"
    except Exception as exc:  # noqa: BLE001 - health check must not raise
        return False, f"{type(exc).__name__}: {exc}"
