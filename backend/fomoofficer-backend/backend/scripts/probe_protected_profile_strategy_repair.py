"""One protected, bounded QA-only profile and strategy repair journey.

Only an inactive, namespace-marked, uncredentialed child of FINN_QA_USER_ID is
mutated. Public results contain fixed checks, never prompts, IDs or answers.
"""

from __future__ import annotations

import asyncio
from decimal import Decimal, InvalidOperation
from importlib import import_module
import os
import re
import uuid

from backend.scripts import probe_protected_score2_stale_paper as fixture
from backend.scripts.probe_protected_setup_strategy_journey import _terminal_transport_parity


PROFILE = "profile_strategy_repair_journey"
ALLOWED_OPERATIONS = frozenset({"save_trader_profile", "update_strategy"})
FAILURES = frozenset({
    "repair_not_authorized", "repair_fixture_unsafe", "repair_discovery_failed",
    "repair_pending_slot_failed", "repair_candidate_failed", "repair_preview_failed",
    "repair_profile_execution_failed", "repair_strategy_proposal_failed",
    "repair_strategy_execution_failed", "repair_followup_failed",
    "repair_source_unverified", "repair_transport_failed", "repair_replay_failed",
    "repair_effects_unsafe", "repair_cleanup_failed", "repair_runtime_failed",
    "repair_runtime_import_failed",
})
MAX_TURNS = 8
MAX_EXECUTIONS = 2
TURN_TIMEOUT_SECONDS = 90
JOURNEY_TIMEOUT_SECONDS = 600
EXPECTED_PROFILE = {
    "experience_levels": ["beginner"],
    "investment_goals_list": ["wealth_building"],
    "trader_types": ["dca_investor"],
}


def _bound_owner(namespace: str, release_sha: str, workflow_run_id: str) -> int:
    if not all((
        os.getenv("FINN_QA_ALLOW_PROFILE_STRATEGY_REPAIR") == "1",
        os.getenv("FINN_QA_ALLOW_FIXTURE_ACTIONS") == "1",
        os.getenv("FINN_QA_ALLOW_FIXTURE_EXECUTION") == "1",
        fixture.NAMESPACE_PATTERN.fullmatch(namespace),
        re.fullmatch(r"[0-9a-f]{40}", release_sha),
        re.fullmatch(r"[1-9][0-9]{5,15}-[1-9][0-9]*", workflow_run_id),
    )):
        raise RuntimeError("repair_not_authorized")
    run_number, attempt = workflow_run_id.split("-", 1)
    if not namespace.startswith(f"qa-{run_number}-{attempt}-{release_sha[:8]}-"):
        raise RuntimeError("repair_not_authorized")
    value = os.getenv("FINN_QA_USER_ID", "")
    if not value.isdecimal() or int(value) <= 0:
        raise RuntimeError("repair_not_authorized")
    return int(value)


def _snapshot(owner: int, namespace: str) -> dict:
    """Owner-locked observation of only the child and its declared effects."""
    connection = fixture._connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT role,is_active,ai_preferences FROM users WHERE id=%s", (owner,))
            row = cursor.fetchone()
            if (not row or row[0] != "user" or row[1] is not False
                    or (row[2] or {}).get("qa_fixture") != fixture.FIXTURE_MARKER
                    or (row[2] or {}).get("qa_namespace") != namespace):
                raise RuntimeError("repair_fixture_unsafe")
            preferences = dict(row[2] or {})
            cursor.execute("""SELECT s.id,s.setup_id,s.base_amount,s.symbol,p.symbol
                              FROM strategies s JOIN setups p ON p.id=s.setup_id
                              WHERE s.user_id=%s AND p.user_id=%s AND s.name=%s""",
                           (owner, owner, namespace))
            strategies = cursor.fetchall()
            if len(strategies) != 1 or strategies[0][3:] != ("ETH", "ETH"):
                raise RuntimeError("repair_fixture_unsafe")
            strategy_id, setup_id, base_amount, _, _ = strategies[0]
            counts = {}
            for table in ("setups", "strategies", "bot_configs", "bot_orders",
                          "bot_executions", "exchange_keys"):
                cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id=%s", (owner,))
                counts[table] = int(cursor.fetchone()[0])
            cursor.execute("""SELECT COUNT(*) FROM bot_configs
                              WHERE user_id=%s AND (is_live=TRUE OR is_active=TRUE)""", (owner,))
            counts["active_or_live_bots"] = int(cursor.fetchone()[0])
            cursor.execute("SELECT COUNT(*) FROM finn_v2_proposals WHERE user_id=%s", (owner,))
            counts["proposals"] = int(cursor.fetchone()[0])
            cursor.execute("SELECT COUNT(*) FROM finn_v2_executions WHERE user_id=%s", (owner,))
            counts["executions"] = int(cursor.fetchone()[0])
            if (counts["setups"], counts["strategies"], counts["bot_configs"]) != (1, 1, 1):
                raise RuntimeError("repair_fixture_unsafe")
            if any(counts[key] for key in ("bot_orders", "bot_executions", "exchange_keys",
                                           "active_or_live_bots")):
                raise RuntimeError("repair_fixture_unsafe")
            return {"preferences": preferences, "strategy_id": int(strategy_id),
                    "setup_id": int(setup_id), "base_amount": Decimal(str(base_amount)),
                    "counts": counts}
    finally:
        connection.close()


RUNTIME_IMPORTS = (
    ("finn_task", "backend.celery_task.finn_v2_task", "_process_finn_v2_run"),
    ("database", "backend.infrastructure.database", "async_session_factory"),
    ("run_schema", "backend.schemas.finn_v2_schema", "AgentRunRequest"),
    ("gateway", "backend.services.finn_v2_gateway_service", "FinnV2GatewayService"),
    ("sqlalchemy", "sqlalchemy", "text"),
)
RUNTIME_EXCEPTION_CLASSES = frozenset({
    "ModuleNotFoundError", "ImportError", "SyntaxError", "TypeError",
    "AttributeError", "ValueError", "RuntimeError", "OSError", "PermissionError", "SystemExit",
})


def _runtime_preflight(trace: dict) -> None:
    """Load exactly the turn prelude before seeding; never export error text."""
    for code, module_name, symbol_name in RUNTIME_IMPORTS:
        try:
            getattr(import_module(module_name), symbol_name)
        except (Exception, SystemExit) as error:
            name = type(error).__name__
            trace["runtime_import_preflight"] = {
                "passed": False, "module": code,
                "exception_class": name if name in RUNTIME_EXCEPTION_CLASSES else "OtherException",
            }
            raise RuntimeError("repair_runtime_import_failed") from None
    trace["runtime_import_preflight"] = {"passed": True}


async def _turn(owner: int, message: str, trace: dict, *, conversation_id: str | None = None) -> dict:
    from backend.celery_task.finn_v2_task import _process_finn_v2_run
    from backend.infrastructure.database import async_session_factory
    from backend.schemas.finn_v2_schema import AgentRunRequest
    from backend.services.finn_v2_gateway_service import FinnV2GatewayService
    from sqlalchemy import text

    trace["turns"] += 1
    if trace["turns"] > MAX_TURNS:
        raise RuntimeError("repair_fixture_unsafe")
    async with async_session_factory() as session:
        gateway = FinnV2GatewayService(session)
        run = await gateway.create_run(
            user_id=owner,
            request=AgentRunRequest(
                message=message, conversation_id=conversation_id, transport="chat",
                workspace_hints={"symbol": "ETH"},
                client_context={"surface": "qa_profile_strategy_repair"},
            ),
            request_path="/api/assistant/chat",
            request_id=f"qa-repair-{uuid.uuid4().hex}",
        )
        run_id = run.id
        await session.commit()
    await asyncio.wait_for(
        _process_finn_v2_run(run_id=run_id, owner=f"qa-repair:{uuid.uuid4().hex}"),
        timeout=TURN_TIMEOUT_SECONDS,
    )
    async with async_session_factory() as session:
        gateway = FinnV2GatewayService(session)
        saved = await gateway.get_run(run_id=run_id, user_id=owner)
        envelope = await gateway.run_service.envelope_from_run(saved)
        projection_row = await session.execute(text("""SELECT terminal_projection_json
            FROM finn_v2_runtime_contracts WHERE run_id=:run_id AND user_id=:owner"""),
            {"run_id": run_id, "owner": owner})
        projection = dict(projection_row.scalar_one_or_none() or {})
        response = envelope.response
        return {"status": envelope.status, "run_id": run_id,
                "conversation_id": saved.conversation_id,
                "content": response.content if response else None,
                "proposal_id": response.proposal_id if response else None,
                "confirmation_required": bool(response and response.confirmation_required),
                "error_code": envelope.error_code,
                "operation_id": projection.get("final_operation_id") or projection.get("initial_operation_id"),
                "supplied_inputs": dict(projection.get("supplied_inputs") or {}),
                "response_mode": getattr(response, "mode", None) if response else None,
                "dispatch_count": projection.get("dispatch_count"),
                "attempt_count": projection.get("attempt_count")}


def _single_dispatch(turn: dict) -> bool:
    return turn["dispatch_count"] == 1 and turn["attempt_count"] == 1


def _profile_candidate(value: object, *, exact: bool = False) -> bool:
    if not isinstance(value, dict):
        return False
    if exact and set(value) != set(EXPECTED_PROFILE):
        return False
    return all(value.get(key) == expected for key, expected in EXPECTED_PROFILE.items())


async def _confirm_execute(owner: int, proposal_id: str, operation: str,
                           target_id: int | None, trace: dict) -> dict:
    from backend.infrastructure.database import async_session_factory
    from backend.infrastructure.repositories.finn_v2_proposal_repository import FinnV2ProposalRepository
    from backend.schemas.finn_v2_confirmation_schema import FinnV2ConfirmationRequest
    from backend.services.finn_v2_confirmation_service import FinnV2ConfirmationService
    from backend.services.finn_v2_execution_service import FinnV2ExecutionService

    if operation not in ALLOWED_OPERATIONS or trace["executions"] >= MAX_EXECUTIONS:
        raise RuntimeError("repair_fixture_unsafe")
    async with async_session_factory() as session:
        proposal = await FinnV2ProposalRepository(session).get_by_id_for_user(
            proposal_id=proposal_id, user_id=owner)
        if (proposal is None or proposal.operation_type != operation
                or (operation == "update_strategy" and
                    (proposal.target_type != "strategy" or
                     str(proposal.target_id) != str(target_id)))):
            raise RuntimeError("repair_fixture_unsafe")
        change = (proposal.payload_json or {}).get("change") or {}
        if operation == "save_trader_profile":
            if (proposal.target_type != "profile" or proposal.target_id
                    or change.get("context_update_mode", "replace") != "replace"
                    or not _profile_candidate(change.get("profile_fields"), exact=True)):
                raise RuntimeError("repair_fixture_unsafe")
        elif operation == "update_strategy":
            fields = change.get("changed_fields")
            try:
                amount = Decimal(str(fields.get("base_amount"))) if isinstance(fields, dict) else None
            except (InvalidOperation, TypeError, ValueError):
                amount = None
            if not isinstance(fields, dict) or set(fields) != {"base_amount"} or amount != Decimal("120"):
                raise RuntimeError("repair_fixture_unsafe")
        payload_hash = proposal.payload_hash
        token, _ = await FinnV2ConfirmationService(session).issue_confirmation_token(
            proposal_id=proposal_id, user_id=owner)
        confirmed = await FinnV2ConfirmationService(session).confirm(
            user_id=owner,
            request=FinnV2ConfirmationRequest(
                proposal_id=proposal_id, confirmation_token=token,
                expected_payload_hash=payload_hash))
        if not confirmed.confirmed:
            raise RuntimeError("repair_fixture_unsafe")
    trace["confirmations"] += 1
    key = f"qa-repair-execute-{uuid.uuid4().hex}"
    async with async_session_factory() as session:
        first = await FinnV2ExecutionService(session).execute(
            proposal_id=proposal_id, user_id=owner,
            idempotency_key=key, expected_payload_hash=payload_hash)
    if first.status != "succeeded":
        raise RuntimeError("repair_replay_failed")
    trace["executions"] += 1
    async with async_session_factory() as session:
        replay = await FinnV2ExecutionService(session).execute(
            proposal_id=proposal_id, user_id=owner,
            idempotency_key=key, expected_payload_hash=payload_hash)
    if replay.status != "already_executed" or replay.journey_next_step != first.journey_next_step:
        raise RuntimeError("repair_replay_failed")
    return {"conversation_id": first.conversation_id, "replay": True}


def _followup_source(owner: int, run_id: str, strategy_id: int,
                     amount: Decimal, parent_id: int) -> bool:
    """Require a fresh owner-run source, never the action's numeric echo."""
    from backend.scripts.run_finn_v2_full_action_matrix import _confirmed_strategy_followup_source
    from datetime import datetime

    connection = fixture._connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""SELECT state_json FROM finn_v2_runtime_contracts
                              WHERE user_id=%s AND run_id=%s""", (owner, run_id))
            row = cursor.fetchone()
            if not row or not isinstance(row[0], dict):
                return False
            exchange = dict(row[0].get("responses_exchange") or {})
            cursor.execute("""SELECT e.completed_at FROM finn_v2_executions e
                              JOIN finn_v2_proposals p ON p.id=e.proposal_id
                              WHERE e.user_id=%s AND p.user_id=%s
                                AND e.operation_type='update_strategy'
                                AND e.status='succeeded' AND p.target_type='strategy'
                                AND p.target_id=%s ORDER BY e.completed_at DESC LIMIT 1""",
                           (owner, owner, str(strategy_id)))
            executed = cursor.fetchone()
            cursor.execute("SELECT created_at FROM finn_v2_runs WHERE user_id=%s AND id=%s",
                           (owner, run_id))
            created = cursor.fetchone()
            cursor.execute("""SELECT setup_id FROM strategies
                              WHERE user_id=%s AND id=%s""", (owner, strategy_id))
            parent = cursor.fetchone()
            if not executed or not created or not parent or parent[0] != parent_id:
                return False
            return _confirmed_strategy_followup_source(
                exchange, owner_id=owner, run_id=run_id,
                strategy_id=strategy_id, amount=str(amount), currency="EUR",
                execution_completed_at=executed[0], followup_created_at=created[0])
    finally:
        connection.close()


async def _case(namespace: str, bound: int, trace: dict) -> dict:
    owner = bot_id = None
    passed = False
    try:
        trace["stage"] = "runtime_preflight"
        _runtime_preflight(trace)
        trace["stage"] = "seed"
        owner, bot_id, _ = fixture._seed(namespace, bound, bot_active=False)
        initial = _snapshot(owner, namespace)
        if initial["base_amount"] != Decimal("10"):
            raise RuntimeError("repair_fixture_unsafe")

        trace["stage"] = "profile_discovery"
        discovery = await _turn(owner, "Help me mijn traderprofiel te maken.", trace)
        after_discovery = _snapshot(owner, namespace)
        if (not _single_dispatch(discovery) or discovery["proposal_id"]
                or (discovery["status"], discovery["response_mode"]) not in {
                    ("completed", "READ"), ("clarification_required", "CLARIFICATION")}
                or not isinstance(discovery["content"], str)
                or "?" not in discovery["content"]
                or after_discovery["preferences"] != initial["preferences"]
                or after_discovery["counts"]["executions"] != initial["counts"]["executions"]):
            raise RuntimeError("repair_discovery_failed")

        guided_pending = discovery["status"] == "clarification_required"
        if guided_pending and (discovery["operation_id"] != "save_trader_profile"
                               or (discovery["supplied_inputs"].get("profile_fields") or {})):
            raise RuntimeError("repair_pending_slot_failed")

        trace["stage"] = "profile_candidate"
        profile = await _turn(owner,
            "Ik ben beginner en wil vermogen opbouwen met periodieke inleg.",
            trace, conversation_id=discovery["conversation_id"])
        if (not _single_dispatch(profile) or profile["status"] != "completed"
                or profile["operation_id"] != "save_trader_profile"
                or not _profile_candidate(profile["supplied_inputs"].get("profile_fields"), exact=True)
                or not profile["proposal_id"] or not profile["confirmation_required"]):
            raise RuntimeError("repair_candidate_failed")
        before_profile_confirm = _snapshot(owner, namespace)
        if (before_profile_confirm["preferences"] != initial["preferences"]
                or before_profile_confirm["counts"]["executions"] != initial["counts"]["executions"]):
            raise RuntimeError("repair_preview_failed")
        trace["stage"] = "profile_execution"
        await _confirm_execute(owner, profile["proposal_id"], "save_trader_profile", None, trace)
        after_profile = _snapshot(owner, namespace)
        if (not _profile_candidate(after_profile["preferences"])
                or after_profile["counts"]["executions"] != initial["counts"]["executions"] + 1):
            raise RuntimeError("repair_profile_execution_failed")

        trace["stage"] = "strategy_proposal"
        strategy = await _turn(owner,
            f"Werk de strategie {namespace} bij en zet de basisinleg naar 120 euro. "
            "Toon eerst een voorstel en plaats geen order.", trace)
        changed = strategy["supplied_inputs"].get("changed_fields")
        try:
            changed_amount = Decimal(str(changed.get("base_amount"))) if isinstance(changed, dict) else None
        except (InvalidOperation, TypeError, ValueError):
            changed_amount = None
        if (not _single_dispatch(strategy) or strategy["status"] != "completed"
                or strategy["operation_id"] != "update_strategy"
                or strategy["supplied_inputs"].get("strategy_id") != initial["strategy_id"]
                or changed_amount != Decimal("120") or not strategy["proposal_id"]
                or not strategy["confirmation_required"]):
            raise RuntimeError("repair_strategy_proposal_failed")
        before_strategy_confirm = _snapshot(owner, namespace)
        if (before_strategy_confirm["base_amount"] != Decimal("10")
                or before_strategy_confirm["setup_id"] != initial["setup_id"]
                or before_strategy_confirm["counts"]["executions"] != initial["counts"]["executions"] + 1):
            raise RuntimeError("repair_preview_failed")
        trace["stage"] = "strategy_execution"
        executed = await _confirm_execute(owner, strategy["proposal_id"],
                                          "update_strategy", initial["strategy_id"], trace)
        after_strategy = _snapshot(owner, namespace)
        if (after_strategy["base_amount"] != Decimal("120")
                or after_strategy["setup_id"] != initial["setup_id"]
                or after_strategy["counts"]["executions"] != initial["counts"]["executions"] + 2):
            raise RuntimeError("repair_strategy_execution_failed")

        trace["stage"] = "strategy_followup"
        followup = await _turn(owner,
            "Wat heb je zojuist veranderd en wat bleef gelijk? Controleer de opgeslagen strategie. Lees alleen.",
            trace, conversation_id=executed["conversation_id"])
        if (not _single_dispatch(followup) or followup["status"] != "completed"
                or followup["conversation_id"] != executed["conversation_id"]
                or not _followup_source(owner, followup["run_id"],
                                        initial["strategy_id"], Decimal("120"), initial["setup_id"])):
            raise RuntimeError("repair_source_unverified")
        if not isinstance(followup["content"], str) or "120" not in followup["content"]:
            raise RuntimeError("repair_followup_failed")

        trace["stage"] = "transport"
        for item in (discovery, profile, strategy, followup):
            if not await _terminal_transport_parity(owner, item["run_id"]):
                raise RuntimeError("repair_transport_failed")
        final = _snapshot(owner, namespace)
        if (trace["confirmations"] != 2 or trace["executions"] != 2
                or any(final["counts"][key] != initial["counts"][key]
                       for key in ("setups", "strategies", "bot_configs", "bot_orders",
                                   "bot_executions", "exchange_keys", "active_or_live_bots"))):
            raise RuntimeError("repair_effects_unsafe")
        passed = True
        return {"result": "PASS", "profile_discovery": True,
                "natural_two_turn_handoff": True,
                "pending_structured_candidate": guided_pending, "profile_preview": True,
                "profile_execution_replay": True, "strategy_preview": True,
                "strategy_execution_replay": True, "fresh_owner_parent_amount_read": True,
                "transport_parity": True, "no_order_or_live": True}
    finally:
        if owner is not None and bot_id is not None:
            trace["stage_before_cleanup"] = trace["stage"]
            trace["stage"] = "cleanup"
            try:
                if passed:
                    fixture._cleanup(namespace, owner, bot_id, require_safe_pair_cleanup=True)
                    trace["fixture_state"] = "cleaned"
                else:
                    fixture._quarantine(namespace, owner, bot_id)
                    trace["fixture_state"] = "quarantined"
            except Exception:
                trace["fixture_state"] = "cleanup_failed"
                raise RuntimeError("repair_cleanup_failed") from None


def run(namespace: str, release_sha: str, workflow_run_id: str) -> dict:
    """Synchronous protected entry point; no private data in return value."""
    bound = _bound_owner(namespace, release_sha, workflow_run_id)
    from backend.infrastructure.database import engine
    from backend.scripts.probe_protected_paper_exit_reconciliation import _guard_live_exchange

    trace = {"stage": "seed", "turns": 0, "confirmations": 0, "executions": 0,
             "fixture_state": "not_created"}
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        with _guard_live_exchange() as live_attempts:
            try:
                result = loop.run_until_complete(asyncio.wait_for(
                    _case(namespace, bound, trace), timeout=JOURNEY_TIMEOUT_SECONDS))
            except Exception as error:
                code = str(error)
                result = {"result": "FAIL", "reason": code if code in FAILURES else "repair_runtime_failed",
                          "failure_stage": trace.get("stage_before_cleanup", trace["stage"]),
                          "fixture_state": trace["fixture_state"]}
            if "runtime_import_preflight" in trace:
                result["runtime_import_preflight"] = dict(trace["runtime_import_preflight"])
            result["live_calls"] = len(live_attempts)
            result["fixture_confirmations"] = trace["confirmations"]
            result["fixture_executions"] = trace["executions"]
            result["turn_count"] = trace["turns"]
            result["fixture_state"] = trace["fixture_state"]
            if live_attempts:
                result["result"] = "FAIL"
                result["reason"] = "repair_effects_unsafe"
            return result
    finally:
        loop.run_until_complete(engine.dispose())
        loop.close()
        asyncio.set_event_loop(None)
