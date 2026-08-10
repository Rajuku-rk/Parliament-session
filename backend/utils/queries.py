"""Small helpers shared by the routers."""

import re

from fastapi import HTTPException
from supabase import Client

# PostgREST's `or=` filter is comma/parenthesis delimited, so those characters
# in user input would change the meaning of the query. Strip them.
_UNSAFE_FILTER_CHARS = re.compile(r"[,()\\%]")


def sanitize_search_term(term: str) -> str:
    return _UNSAFE_FILTER_CHARS.sub(" ", term).strip()


def fetch_children(
    db: Client,
    table: str,
    neta_id: str,
    order_by: str | None = None,
    descending: bool = True,
) -> list[dict]:
    """Fetch all rows of `table` belonging to one neta."""
    query = db.table(table).select("*").eq("neta_id", neta_id)
    if order_by:
        query = query.order(order_by, desc=descending)
    return query.execute().data or []


def fetch_one(db: Client, table: str, row_id: str) -> dict:
    """Fetch a single row by id, or raise 404."""
    result = db.table(table).select("*").eq("id", row_id).limit(1).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail=f"No {table} record with id {row_id}")
    return result.data[0]
