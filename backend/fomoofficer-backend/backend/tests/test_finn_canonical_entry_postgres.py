"""Opt-in real PostgreSQL races for the canonical Main state boundary.

Run only against a fresh disposable local finn_local/finn_parity database with
FINN_V2_PG_INTEGRATION=1. This test creates and owns every row it touches.
"""

from __future__ import annotations

import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.infrastructure.database import engine as application_engine
from backend.infrastructure.models import (
    User, FinnV2Conversation, FinnV2Run, FinnV2RuntimeContract,
    FinnV2OrchestratorResult, FinnV2PolicyDecision, FinnV2Proposal,
)
from backend.services.finn_v2_canonical_entry_state import canonical_entry_state


pytestmark = pytest.mark.skipif(
    os.getenv("FINN_V2_PG_INTEGRATION") != "1",
    reason="requires an isolated local PostgreSQL schema",
)


def test_fresh_open_card_and_parent_contract_fail_closed_without_lock_inversion():
    asyncio.run(_race())


async def _race() -> None:
    assert application_engine.url.host in {"127.0.0.1", "localhost", "::1"}
    assert application_engine.url.database in {"finn_local", "finn_parity"}
    engine = create_async_engine(application_engine.url)
    sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    token = uuid.uuid4().hex
    conversation_id = f"canonical-{token}"
    parent_run = f"canonical-parent-{token}"
    child_run = f"canonical-child-{token}"
    proposal_id = f"canonical-proposal-{token}"
    try:
        async with sessions() as setup:
            user = User(email=f"canonical-{token}@example.invalid", password_hash="local-only")
            setup.add(user)
            await setup.flush()
            owner_id = user.id
            setup.add(FinnV2Conversation(
                id=conversation_id, user_id=owner_id, status="active",
                context_json={}, last_run_id=child_run,
            ))
            for run_id in (parent_run, child_run):
                setup.add(FinnV2Run(
                    id=run_id, conversation_id=conversation_id, user_id=owner_id,
                    request_id=f"request-{run_id}", trace_id=f"trace-{run_id}",
                    idempotency_key=f"idem-{run_id}", transport="chat",
                    visibility="visible", feature_mode="visible", status="planned",
                    message="Continue the owner draft.",
                ))
            await setup.flush()
            setup.add(FinnV2RuntimeContract(
                contract_id=f"contract-{parent_run}", run_id=parent_run,
                conversation_id=conversation_id, user_id=owner_id,
                trace_id=f"trace-{parent_run}", contract_version="test.v1",
                revision=1, state_json={"guided_state": {
                    "operation_id": "create_setup", "status": "collecting",
                    "collected_inputs": {"name": "Owner draft"},
                }},
            ))
            setup.add(FinnV2OrchestratorResult(
                id=f"orchestrator-{token}", run_id=parent_run, user_id=owner_id,
                orchestrator_version="test.v1", analysis_version="test.v1",
                planning_version="test.v1", interaction_mode="ACTION_PROPOSAL",
                tool_plan_json={}, outcome="completed",
            ))
            await setup.flush()
            setup.add(FinnV2PolicyDecision(
                id=f"policy-{token}", run_id=parent_run, user_id=owner_id,
                orchestrator_result_id=f"orchestrator-{token}", policy_class="paper_action",
                operation_type="create_setup", allowed=True, proposal_allowed=True,
                confirmation_required=True, step_up_required=False,
                execution_allowed=False, shadow_safe=True, decision_json={},
                policy_version="test.v1",
            ))
            await setup.flush()
            setup.add(FinnV2Proposal(
                id=proposal_id, run_id=parent_run, user_id=owner_id,
                policy_decision_id=f"policy-{token}", status="draft",
                operation_type="create_setup", target_type="setup", target_id=None,
                payload_json={}, payload_hash=f"payload-{token}",
                evidence_set_hash=f"evidence-{token}", idempotency_key=f"idem-proposal-{token}",
                requires_step_up_auth=False,
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            ))
            await setup.commit()

        async with sessions() as cached:
            baseline = await canonical_entry_state(
                cached, user_id=owner_id, conversation_id=conversation_id, run_id=child_run,
            )
            assert len(baseline["open_proposals"]) == 1
            cached_proposal = (await cached.execute(select(FinnV2Proposal).where(
                FinnV2Proposal.id == proposal_id,
            ))).scalar_one()
            assert cached_proposal.status == "draft"

            # Confirmation/cancel paths lock proposal first. A canonical
            # publisher holds conversation first, then must fail NOWAIT rather
            # than deadlock or persist a selection on stale proposal state.
            async with sessions() as confirming:
                proposal = (await confirming.execute(select(FinnV2Proposal).where(
                    FinnV2Proposal.id == proposal_id,
                ).with_for_update())).scalar_one()
                proposal.status = "pending_confirmation"
                await confirming.flush()
                async with sessions() as publishing:
                    await publishing.execute(select(FinnV2Conversation).where(
                        FinnV2Conversation.id == conversation_id,
                        FinnV2Conversation.user_id == owner_id,
                    ).with_for_update())
                    with pytest.raises(DBAPIError) as failure:
                        await asyncio.wait_for(canonical_entry_state(
                            publishing, user_id=owner_id,
                            conversation_id=conversation_id, run_id=child_run,
                            lock=True,
                        ), timeout=2)
                    assert getattr(failure.value.orig, "sqlstate", None) == "55P03"
                    await publishing.rollback()
                await confirming.commit()

            fresh = await canonical_entry_state(
                cached, user_id=owner_id, conversation_id=conversation_id,
                run_id=child_run, lock=True,
            )
            assert fresh != baseline
            assert fresh["open_proposals"][0]["status"] == "pending_confirmation"
            assert cached_proposal.status == "pending_confirmation"  # populate_existing
            await cached.rollback()

        async with sessions() as changed:
            contract = (await changed.execute(select(FinnV2RuntimeContract).where(
                FinnV2RuntimeContract.run_id == parent_run,
            ).with_for_update())).scalar_one()
            contract.state_json = {"guided_state": {"status": "cancelled"}}
            await changed.commit()
        async with sessions() as checked:
            assert await canonical_entry_state(
                checked, user_id=owner_id, conversation_id=conversation_id,
                run_id=child_run,
            ) != fresh
            proposal = (await checked.execute(select(FinnV2Proposal).where(
                FinnV2Proposal.id == proposal_id,
            ))).scalar_one()
            assert proposal.status == "pending_confirmation"
    finally:
        await engine.dispose()
