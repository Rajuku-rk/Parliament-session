"""Supabase Auth — identify the caller from their bearer token.

Tokens are validated by asking Supabase, not by decoding locally. That costs a
round trip but means we never hold the JWT signing secret, and a revoked or
expired session stops working immediately rather than at token expiry.
"""

import logging
from typing import Annotated

from fastapi import Depends, Header, HTTPException
from pydantic import BaseModel
from supabase import create_client

from config import get_settings

logger = logging.getLogger(__name__)


class CurrentUser(BaseModel):
    id: str
    email: str | None = None


def _token_from_header(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser:
    """Require a signed-in user. Raises 401 otherwise."""
    settings = get_settings()
    token = _token_from_header(authorization)
    if not token:
        raise HTTPException(status_code=401, detail="Sign in to use this feature.")

    if not settings.supabase_configured:
        raise HTTPException(status_code=503, detail="Auth is not configured.")

    try:
        client = create_client(settings.supabase_url, settings.supabase_service_key)
        response = client.auth.get_user(token)
    except Exception as exc:  # noqa: BLE001
        logger.warning("token validation failed: %s", type(exc).__name__)
        raise HTTPException(status_code=401, detail="Your session has expired.") from exc

    user = getattr(response, "user", None)
    if user is None or not getattr(user, "id", None):
        raise HTTPException(status_code=401, detail="Your session has expired.")

    return CurrentUser(id=user.id, email=getattr(user, "email", None))


def get_optional_user(
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser | None:
    """Identify the caller if they are signed in, without requiring it."""
    if not _token_from_header(authorization):
        return None
    try:
        return get_current_user(authorization)
    except HTTPException:
        return None


RequireUser = Annotated[CurrentUser, Depends(get_current_user)]
OptionalUser = Annotated[CurrentUser | None, Depends(get_optional_user)]
