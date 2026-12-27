"""Server-owned state fingerprint for an ordinary Main turn.

The provider never receives this object. A later owner-conversation lock checks
it before publishing a READ or persisting an existing proposal choice.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.infrastructure.models import FinnV2Proposal, FinnV2RuntimeContract


async def canonical_entry_state(
    session: AsyncSession, *, user_id: int, conversation_id: str,
    run_id: str, lock: bool = False,
) -> dict:
    previous_query = (select(FinnV2RuntimeContract).where(
        FinnV2RuntimeContract.user_id == user_id,
        FinnV2RuntimeContract.conversation_id == conversation_id,
        FinnV2RuntimeContract.run_id != run_id,
    ).order_by(desc(FinnV2RuntimeContract.updated_at)).limit(1)
      .execution_options(populate_existing=True))
    if lock:
        # Confirmation paths may lock a proposal/contract before conversation.
        # Never wait while holding the conversation row in the reverse order.
        previous_query = previous_query.with_for_update(of=FinnV2RuntimeContract, nowait=True)
    previous = (await session.execute(previous_query)).scalars().first()

    proposals_query = (select(FinnV2Proposal).join(
        FinnV2RuntimeContract, FinnV2RuntimeContract.run_id == FinnV2Proposal.run_id,
    ).where(
        FinnV2Proposal.user_id == user_id,
        FinnV2RuntimeContract.user_id == user_id,
        FinnV2RuntimeContract.conversation_id == conversation_id,
        FinnV2Proposal.status.in_(("draft", "pending_confirmation")),
        FinnV2Proposal.expires_at > datetime.now(timezone.utc),
    ).order_by(FinnV2Proposal.id).execution_options(populate_existing=True))
    if lock:
        proposals_query = proposals_query.with_for_update(of=FinnV2Proposal, nowait=True)
    proposals = (await session.execute(proposals_query)).scalars().all()
    return {
        "previous_contract": (
            {"run_id": previous.run_id, "state": deepcopy(dict(previous.state_json or {}))}
            if previous is not None else None
        ),
        "open_proposals": [
            {"id": row.id, "run_id": row.run_id, "status": row.status,
             "operation_type": row.operation_type, "target_type": row.target_type,
             "target_id": row.target_id, "payload_hash": row.payload_hash,
             "expires_at": row.expires_at.isoformat() if row.expires_at else None,
             "updated_at": row.updated_at.isoformat() if row.updated_at else None}
            for row in proposals
        ],
    }
