"""Owner-consented, write-only admission for a bounded private diagnosis."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.infrastructure.database import get_db
from backend.infrastructure.models import FinnV2Run, User
from backend.services.finn_live_diagnostic_contract import eligible_owner, enabled, series_limit
from backend.services.finn_live_diagnostic_store import (
    append_event, consent_denial_reason, run_binding, session_active, start_lease, stop_lease,
)
from backend.utils.auth_utils import decode_token, get_current_user


router = APIRouter()


class DiagnosticReceipt(BaseModel):
    run_id: str = Field(min_length=8, max_length=128)
    displayed_text: str = Field(max_length=30000)
    feedback_rating: Literal["up", "down"] | None = None
    feedback_reason: Literal["wrong_facts", "too_generic", "unclear", "not_relevant"] | None = None
    displayed_subject: str | None = Field(default=None, max_length=500)


def _consent_denied(status_code: int, reason: str) -> HTTPException:
    return HTTPException(status_code, {"code": "diagnostic_consent_denied", "reason": reason})


def _ordinary_sid(request: Request, owner_id: int, *, consent_reason: bool = False) -> str:
    cookie = request.cookies.get("access_token")
    bearer = request.headers.get("authorization", "")
    token = cookie or (bearer.split(" ", 1)[1].strip()
                       if bearer.lower().startswith("bearer ") else None)
    if not token:
        raise (_consent_denied(403, "SESSION_UNAVAILABLE") if consent_reason
               else HTTPException(403, "Diagnostic session unavailable"))
    try:
        payload = decode_token(token)
    except ValueError:
        raise (_consent_denied(403, "SESSION_UNAVAILABLE") if consent_reason
               else HTTPException(403, "Diagnostic session unavailable")) from None
    sid = payload.get("sid")
    if (payload.get("type") != "access" or payload.get("sub") != str(owner_id)
            or payload.get("role") != "user" or not isinstance(sid, str)
            or not sid or len(sid) > 128
            or "finn_temp_qa" in payload or "capacity_fixture" in payload):
        raise (_consent_denied(403, "SESSION_UNAVAILABLE") if consent_reason
               else HTTPException(403, "Diagnostic session unavailable"))
    return sid


def _csrf(request: Request, supplied: str | None) -> None:
    expected = request.cookies.get("csrf_token")
    if expected and supplied != expected:
        raise HTTPException(403, "Diagnostic request unavailable")


async def _owner(request: Request, current_user: dict, db: AsyncSession,
                 *, consent_reason: bool = False) -> tuple[int, str]:
    owner_id = current_user.get("id")
    if type(owner_id) is not int or owner_id <= 0 or current_user.get("role") != "user":
        raise (_consent_denied(403, "OWNER_CLAIMS_UNAVAILABLE") if consent_reason
               else HTTPException(403, "Diagnostic owner unavailable"))
    sid = _ordinary_sid(request, owner_id, consent_reason=consent_reason)
    if not await session_active(owner_id=owner_id, session_id=sid):
        if consent_reason:
            try:
                reason = await consent_denial_reason(owner_id=owner_id, session_id=sid)
            except Exception:
                reason = "SESSION_UNAVAILABLE"
            raise _consent_denied(403, reason)
        raise HTTPException(403, "Diagnostic session unavailable")
    result = await db.execute(select(User).where(User.id == owner_id))
    user = result.scalar_one_or_none()
    if (user is None or user.email_verification_blocked_at is not None
            or user.deletion_requested_at is not None or not eligible_owner(
                owner_id=owner_id, role=user.role, active=user.is_active,
                verified=user.email_verified_at is not None, email=user.email,
            )):
        raise (_consent_denied(404, "OWNER_NOT_ELIGIBLE") if consent_reason
               else HTTPException(404, "Diagnostic unavailable"))
    return owner_id, sid


@router.post("/assistant/v2/live-diagnostic/consent")
async def consent(request: Request, x_csrf_token: str | None = Header(default=None),
                  current_user: dict = Depends(get_current_user),
                  db: AsyncSession = Depends(get_db)):
    _csrf(request, x_csrf_token)
    owner_id, sid = await _owner(request, current_user, db, consent_reason=True)
    try:
        lease = await start_lease(owner_id=owner_id, session_id=sid)
    except Exception:
        raise HTTPException(503, "Diagnostic unavailable") from None
    if lease is None:
        raise HTTPException(409, "Diagnostic already active")
    # This opaque receipt reference is not an authorization credential and is
    # never attached to an assistant message or model input.
    return {"status": "armed", "max_turns": series_limit(0), "lease_ref": lease}


@router.post("/assistant/v2/live-diagnostic/stop")
async def stop(request: Request, x_csrf_token: str | None = Header(default=None),
               current_user: dict = Depends(get_current_user),
               db: AsyncSession = Depends(get_db)):
    _csrf(request, x_csrf_token)
    owner_id, sid = await _owner(request, current_user, db)
    try:
        stopped = await stop_lease(owner_id=owner_id, session_id=sid)
    except Exception:
        raise HTTPException(503, "Diagnostic unavailable") from None
    if not stopped:
        raise HTTPException(409, "Diagnostic stop unconfirmed")
    return {"status": "stopped"}


@router.post("/assistant/v2/live-diagnostic/receipt")
async def receipt(payload: DiagnosticReceipt, request: Request,
                  x_csrf_token: str | None = Header(default=None),
                  current_user: dict = Depends(get_current_user),
                  db: AsyncSession = Depends(get_db)):
    _csrf(request, x_csrf_token)
    owner_id, sid = await _owner(request, current_user, db)
    result = await db.execute(select(FinnV2Run.id, FinnV2Run.conversation_id)
                              .where(FinnV2Run.id == payload.run_id,
                                     FinnV2Run.user_id == owner_id))
    row = result.one_or_none()
    if row is None:
        raise HTTPException(404, "Diagnostic run unavailable")
    binding = await run_binding_for_session(owner_id, sid, row.conversation_id, row.id)
    if binding is None:
        raise HTTPException(404, "Diagnostic run unavailable")
    event = {"kind": "client_receipt", "displayed_text": payload.displayed_text,
             "displayed_subject": payload.displayed_subject,
             "feedback_rating": payload.feedback_rating,
             "feedback_reason": payload.feedback_reason,
             "source": "untrusted_client_observation"}
    try:
        written = await append_event(event, owner_id=owner_id,
                                     conversation_id=row.conversation_id,
                                     run_id=row.id, lease_id=binding["lease_id"])
    except Exception:
        written = False
    return {"status": "recorded" if written else "incomplete"}


async def run_binding_for_session(owner_id: int, sid: str, conversation_id: str,
                                  run_id: str) -> dict | None:
    # The opaque lease ID is never accepted from a browser or model.
    from backend.services.finn_live_diagnostic_store import lease_for_session
    lease = await lease_for_session(owner_id=owner_id, session_id=sid)
    if lease is None or run_id not in lease.get("run_ids", ()):
        return None
    return await run_binding(owner_id=owner_id, conversation_id=conversation_id,
                             run_id=run_id, lease_id=lease["lease_id"])
