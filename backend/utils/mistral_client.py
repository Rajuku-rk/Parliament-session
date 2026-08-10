"""Mistral chat wrapper.

Kept deliberately thin: build a context block from data we already hold, call
the model, and hand the raw text back. Policy enforcement lives in
`ai_policy.py` and runs on the result — never inside this module, so there is
exactly one place where a response can be cleared for publication.
"""

import logging
from functools import lru_cache

from fastapi import HTTPException

from config import get_settings
from utils.ai_policy import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

MODEL = "mistral-small-latest"
MAX_TOKENS = 700
TEMPERATURE = 0.2  # Low: this is a reporting task, not a creative one.


@lru_cache
def _client():
    settings = get_settings()
    if not settings.mistral_api_key:
        raise HTTPException(
            status_code=503,
            detail="The AI assistant is not configured yet. Set MISTRAL_API_KEY in backend/.env",
        )
    from mistralai import Mistral

    return Mistral(api_key=settings.mistral_api_key)


def _fmt(value, suffix: str = "") -> str:
    """Render a figure, distinguishing 'not published' from zero."""
    if value is None:
        return "not published by the source"
    return f"{value}{suffix}"


def build_context(neta: dict, cases: list[dict], assets: list[dict], sessions: list[dict]) -> str:
    """Assemble the only facts the model is allowed to use.

    Anything absent is stated as absent rather than omitted, so the model is
    told what it does not know instead of inferring it.
    """
    lines = [
        f"NAME: {neta.get('name')}",
        f"HOUSE: {neta.get('house')}",
        f"PARTY: {neta.get('party')}",
        f"CONSTITUENCY: {neta.get('constituency')}, {neta.get('state')}",
        f"TERM BEGAN: {neta.get('term_start')}",
    ]

    if neta.get("metrics_tracked") is False:
        lines.append(
            "PARLIAMENT ACTIVITY: not published for this member. PRS India withholds "
            "attendance and activity counts for union ministers, the Speaker and the "
            "Leader of the Opposition. This is NOT a score of zero and must never be "
            "reported as inactivity."
        )
    else:
        lines += [
            f"ATTENDANCE: {_fmt(neta.get('attendance_percent'), '%')} (Source: PRS India)",
            f"QUESTIONS ASKED: {_fmt(neta.get('questions_asked'))} (Source: PRS India)",
            f"DEBATES PARTICIPATED: {_fmt(neta.get('debates_participated'))} (Source: PRS India)",
        ]

    lines += [
        f"DECLARED ASSETS: Rs {_fmt(neta.get('total_assets_cr'))} crore (Source: ECI affidavit)",
        f"DECLARED LIABILITIES: Rs {_fmt(neta.get('liabilities_cr'))} crore (Source: ECI affidavit)",
        f"CASES DECLARED IN AFFIDAVIT: {_fmt(neta.get('criminal_cases'))}",
    ]

    if cases:
        lines.append("\nCASE DETAILS (self-declared in the ECI election affidavit, NOT convictions):")
        for case in cases[:15]:
            parts = [
                f"  - Year {case.get('year') or 'not stated'}",
                f"sections: {case.get('section') or 'not stated'}",
                f"court: {case.get('court') or 'not stated'}",
                f"status on record: {case.get('status') or 'not stated'}",
            ]
            lines.append("; ".join(parts))
        if len(cases) > 15:
            lines.append(f"  (+{len(cases) - 15} further declared cases)")
    else:
        lines.append("CASE DETAILS: no cases declared in the affidavits on record.")

    if assets:
        lines.append("\nASSET DECLARATIONS BY ELECTION:")
        for row in assets:
            lines.append(
                f"  - {row.get('election_year')}: total Rs {row.get('total_cr')} crore, "
                f"liabilities Rs {row.get('liabilities_cr')} crore"
            )

    if sessions:
        lines.append("\nSESSION-WISE ATTENDANCE (Source: PRS India):")
        for row in sessions[:12]:
            lines.append(f"  - {row.get('session_name')}: {row.get('attendance_percent')}%")

    if neta.get("data_period_note"):
        lines.append(f"\nDATA PERIOD: {neta['data_period_note']}")

    lines.append(
        "\nNOT AVAILABLE: MPLADS constituency funds, election history, promises and "
        "media links are not loaded for this member. Say so if asked about them."
    )
    return "\n".join(lines)


def ask(context: str, question: str) -> str:
    """Send one question with its context. Returns the raw model text."""
    try:
        response = _client().chat.complete(
            model=MODEL,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"DATA:\n{context}\n\nQUESTION: {question}"},
            ],
        )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.error("Mistral call failed: %s: %s", type(exc).__name__, exc)
        raise HTTPException(
            status_code=502, detail="The AI assistant is unavailable right now."
        ) from exc

    choices = getattr(response, "choices", None)
    if not choices:
        raise HTTPException(status_code=502, detail="The AI assistant returned nothing.")
    return (choices[0].message.content or "").strip()
