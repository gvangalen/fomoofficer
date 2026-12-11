"""QA-only portfolio-goal journey on one permanently inactive child account.

This probe never touches a real trader's preferences or invokes a broker.
Unexpected child state is left inactive for inspection rather than deleted.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import secrets
import uuid

from backend.scripts import probe_protected_score2_stale_paper as fixture
from backend.scripts.probe_protected_finn_learning_memory import SIDE_TABLES, ZERO_TABLES


MARKER = "portfolio_goal_qa_v1"
NAMESPACE = re.compile(r"qa-[1-9][0-9]{5,15}-[1-9][0-9]*-[0-9a-f]{8}-[0-9a-f]{8}\Z")
INTRO = "Werk mijn traderprofiel bij. Ik heb de onboarding afgerond. Vraag mij naar mijn portefeuille."
GOAL = "Ik wil 70% ETF's, 20% BTC en 10% cash, voor de lange termijn en met beperkt risico."
EDITED = "Ik wil 60% ETF's, 20% BTC en 20% cash."
OLD_CONTEXT = "Ik werk alleen met Paper en toets mijn plan voor ik handel."
ALERTS = {"paper_cash_alert_below_pct": 15, "live_cash_alert_below_pct": 25}
FAILURES = frozenset({
    "portfolio_goal_not_authorized", "portfolio_goal_fixture_unsafe",
    "portfolio_goal_intro_missing", "portfolio_goal_proposal_missing",
    "portfolio_goal_preconfirm_write", "portfolio_goal_confirm_failed",
    "portfolio_goal_replay_failed", "portfolio_goal_persist_failed",
    "portfolio_goal_edit_failed", "portfolio_goal_cleanup_failed",
})


def _bound(namespace: str, release_sha: str) -> int:
    value = os.getenv("FINN_QA_USER_ID", "")
    if (os.getenv("FINN_QA_ALLOW_PORTFOLIO_GOAL") != "1"
            or os.getenv("FINN_QA_ALLOW_FIXTURE_ACTIONS") != "1"
            or os.getenv("FINN_QA_ALLOW_FIXTURE_EXECUTION") == "1"
            or not value.isdecimal() or int(value) <= 0
            or not NAMESPACE.fullmatch(namespace)
            or not re.fullmatch(r"[0-9a-f]{40}", release_sha)
            or namespace.split("-")[3] != release_sha[:8]):
        raise RuntimeError("portfolio_goal_not_authorized")
    return int(value)


def _recovery_bound(namespace: str, release_sha: str, *, cleanup: bool) -> int:
    value = os.getenv("FINN_QA_USER_ID", "")
    if (os.getenv("FINN_QA_ALLOW_PORTFOLIO_GOAL_RECOVERY") != "1"
            or os.getenv("FINN_QA_ALLOW_FIXTURE_ACTIONS") != ("1" if cleanup else "0")
            or os.getenv("FINN_QA_ALLOW_FIXTURE_EXECUTION") == "1"
            or not value.isdecimal() or int(value) <= 0
            or not NAMESPACE.fullmatch(namespace)
            or not re.fullmatch(r"[0-9a-f]{40}", release_sha)):
        raise RuntimeError("portfolio_goal_not_authorized")
    return int(value)


def _origin_sha(namespace: str, owner: int) -> str | None:
    conn = fixture._connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""SELECT email,role,is_active,ai_preferences FROM users
                           WHERE ai_preferences->>'qa_namespace'=%s OR email=%s""",
                        (namespace, f"portfolio-goal-{namespace}@tradamind.example"))
            rows = cur.fetchall()
            if not rows:
                return None
            if len(rows) != 1:
                raise RuntimeError("portfolio_goal_fixture_unsafe")
            email, role, active, prefs = rows[0]
            origin = (prefs or {}).get("qa_release_sha")
            if (email != f"portfolio-goal-{namespace}@tradamind.example"
                    or role != "user" or active is not False
                    or (prefs or {}).get("qa_fixture") != MARKER
                    or (prefs or {}).get("qa_namespace") != namespace
                    or (prefs or {}).get("qa_bound_owner") != owner
                    or not isinstance(origin, str)
                    or not re.fullmatch(r"[0-9a-f]{40}", origin)
                    or origin[:8] != namespace.split("-")[3]):
                raise RuntimeError("portfolio_goal_fixture_unsafe")
            return origin
    finally:
        conn.rollback()
        conn.close()


def _seed(namespace: str, release_sha: str, owner: int) -> int:
    from backend.utils.auth_utils import hash_password

    conn = fixture._connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT role,is_active,ai_preferences FROM users WHERE id=%s FOR SHARE", (owner,))
            row = cur.fetchone()
            if (not row or row[0] != "user" or row[1] is not True
                    or (row[2] or {}).get("qa_fixture") != fixture.QA_OWNER_MARKER):
                raise RuntimeError("portfolio_goal_fixture_unsafe")
            cur.execute("SELECT COUNT(*) FROM exchange_keys WHERE user_id=%s", (owner,))
            if cur.fetchone()[0]:
                raise RuntimeError("portfolio_goal_fixture_unsafe")
            prefs = {
                "qa_fixture": MARKER, "qa_namespace": namespace,
                "qa_bound_owner": owner, "qa_release_sha": release_sha,
                "trader_context": OLD_CONTEXT, **ALERTS,
            }
            cur.execute("""INSERT INTO users (email,password_hash,role,is_active,ai_preferences)
                           VALUES (%s,%s,'user',FALSE,%s::jsonb) RETURNING id""",
                        (f"portfolio-goal-{namespace}@tradamind.example",
                         hash_password(secrets.token_urlsafe(48)), json.dumps(prefs)))
            child = int(cur.fetchone()[0])
        conn.commit()
        return child
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _state(namespace: str, release_sha: str, owner: int, *, conn=None) -> dict:
    own = conn is None
    if own:
        conn = fixture._connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""SELECT id,email,role,is_active,ai_preferences FROM users
                           WHERE ai_preferences->>'qa_namespace'=%s FOR UPDATE""", (namespace,))
            rows = cur.fetchall()
            if len(rows) != 1:
                raise RuntimeError("portfolio_goal_fixture_unsafe")
            child, email, role, active, prefs = rows[0]
            if (email != f"portfolio-goal-{namespace}@tradamind.example"
                    or role != "user" or active is not False
                    or (prefs or {}).get("qa_fixture") != MARKER
                    or (prefs or {}).get("qa_bound_owner") != owner
                    or (prefs or {}).get("qa_release_sha") != release_sha):
                raise RuntimeError("portfolio_goal_fixture_unsafe")
            if any((prefs or {}).get(key) != value for key, value in ALERTS.items()):
                raise RuntimeError("portfolio_goal_fixture_unsafe")
            if (prefs or {}).get("trader_context") != OLD_CONTEXT:
                raise RuntimeError("portfolio_goal_fixture_unsafe")
            counts = {}
            for table in ZERO_TABLES + SIDE_TABLES:
                cur.execute("SELECT to_regclass(%s)", (f"public.{table}",))
                if cur.fetchone()[0] is not None:
                    cur.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id=%s", (child,))
                    counts[table] = int(cur.fetchone()[0])
            for table in ("finn_memory_items", "finn_memory_candidates"):
                cur.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id=%s", (child,))
                counts[table] = int(cur.fetchone()[0])
            cur.execute("SELECT status,client_context_json->>'surface' FROM finn_v2_runs WHERE user_id=%s", (child,))
            runs = cur.fetchall()
            cur.execute("SELECT operation_type FROM finn_v2_proposals WHERE user_id=%s", (child,))
            operations = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT COUNT(*) FROM finn_coach_feed_items WHERE user_id=%s", (child,))
            feed = int(cur.fetchone()[0])
            from backend.scripts.finn_v2_matrix_transport import TERMINAL_STATUSES
            safety_checks = {
                "no_financial_or_side_rows": not any(counts.values()),
                "bounded_runs": len(runs) <= 3,
                "owner_scoped_terminal_runs": all(
                    status in TERMINAL_STATUSES and surface == "qa_portfolio_goal"
                    for status, surface in runs),
                "bounded_profile_proposals": len(operations) <= 1 and all(
                    op == "save_trader_profile" for op in operations),
                "bounded_feed": feed <= 1,
            }
            safe = all(safety_checks.values())
            return {"child": child, "safe": safe, "goal": (prefs or {}).get("portfolio_goal"),
                    "proposals": len(operations), "runs": len(runs), "feed": feed,
                    "safety_checks": safety_checks}
    finally:
        if own:
            conn.rollback()
            conn.close()


def _cleanup(namespace: str, release_sha: str, owner: int) -> None:
    conn = fixture._connection()
    try:
        state = _state(namespace, release_sha, owner, conn=conn)
        if not state["safe"]:
            raise RuntimeError("portfolio_goal_fixture_unsafe")
        child = state["child"]
        with conn.cursor() as cur:
            cur.execute("""SELECT id FROM users WHERE id=%s AND role='user' AND is_active=FALSE
                           AND ai_preferences->>'qa_fixture'=%s
                           AND ai_preferences->>'qa_namespace'=%s
                           AND ai_preferences->>'qa_release_sha'=%s
                           AND ai_preferences->>'qa_bound_owner'=%s FOR UPDATE""",
                        (child, MARKER, namespace, release_sha, str(owner)))
            if cur.fetchone() != (child,):
                raise RuntimeError("portfolio_goal_fixture_unsafe")
            cur.execute("DELETE FROM finn_coach_feed_items WHERE user_id=%s", (child,))
            cur.execute("DELETE FROM users WHERE id=%s AND is_active=FALSE", (child,))
            if cur.rowcount != 1:
                raise RuntimeError("portfolio_goal_fixture_unsafe")
        conn.commit()
    except Exception:
        conn.rollback()
        raise RuntimeError("portfolio_goal_cleanup_failed") from None
    finally:
        conn.close()
    check = fixture._connection()
    try:
        with check.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM users WHERE ai_preferences->>'qa_namespace'=%s",
                        (namespace,))
            if cur.fetchone()[0]:
                raise RuntimeError("portfolio_goal_cleanup_failed")
    finally:
        check.rollback()
        check.close()


async def _turn(child: int, message: str, *, conversation_id: str | None = None) -> dict:
    from sqlalchemy import text
    from backend.celery_task.finn_v2_task import _process_finn_v2_run
    from backend.infrastructure.database import async_session_factory
    from backend.schemas.finn_v2_schema import AgentRunRequest
    from backend.services.finn_v2_gateway_service import FinnV2GatewayService

    async with async_session_factory() as session:
        run = await FinnV2GatewayService(session).create_run(
            user_id=child, request=AgentRunRequest(
                message=message, conversation_id=conversation_id, transport="chat",
                client_context={"surface": "qa_portfolio_goal"}),
            request_path="/api/assistant/chat", request_id=f"qa-portfolio-goal-{uuid.uuid4().hex}")
        run_id = run.id
        await session.commit()
    await asyncio.wait_for(_process_finn_v2_run(
        run_id=run_id, owner=f"qa-portfolio-goal:{uuid.uuid4().hex}"), timeout=90)
    async with async_session_factory() as session:
        row = (await session.execute(text("""SELECT status,conversation_id,response_json
            FROM finn_v2_runs WHERE id=:id AND user_id=:owner"""),
            {"id": run_id, "owner": child})).mappings().one()
        response = dict(row["response_json"] or {})
        return {"status": row["status"], "conversation_id": row["conversation_id"],
                "content": response.get("content"), "proposal_id": response.get("proposal_id")}


async def _confirm(child: int, proposal_id: str) -> tuple[str, str]:
    from backend.infrastructure.database import async_session_factory
    from backend.infrastructure.repositories.finn_v2_proposal_repository import FinnV2ProposalRepository
    from backend.schemas.finn_v2_confirmation_schema import FinnV2ConfirmationRequest
    from backend.services.finn_v2_confirmation_service import FinnV2ConfirmationService
    from backend.services.finn_v2_execution_service import FinnV2ExecutionService

    async with async_session_factory() as session:
        proposal = await FinnV2ProposalRepository(session).get_by_id_for_user(
            proposal_id=proposal_id, user_id=child)
        if not _safe_goal_proposal(proposal):
            raise RuntimeError("portfolio_goal_fixture_unsafe")
        token, _ = await FinnV2ConfirmationService(session).issue_confirmation_token(
            proposal_id=proposal_id, user_id=child)
        confirmed = await FinnV2ConfirmationService(session).confirm(
            user_id=child, request=FinnV2ConfirmationRequest(
                proposal_id=proposal_id, confirmation_token=token,
                expected_payload_hash=proposal.payload_hash))
        if not confirmed.confirmed:
            raise RuntimeError("portfolio_goal_confirm_failed")
        digest = proposal.payload_hash
    key = f"qa-portfolio-goal-exec-{uuid.uuid4().hex}"
    async with async_session_factory() as session:
        first = await FinnV2ExecutionService(session).execute(
            proposal_id=proposal_id, user_id=child,
            idempotency_key=key, expected_payload_hash=digest)
    async with async_session_factory() as session:
        replay = await FinnV2ExecutionService(session).execute(
            proposal_id=proposal_id, user_id=child,
            idempotency_key=key, expected_payload_hash=digest)
    return first.status, replay.status


def _safe_goal_proposal(proposal) -> bool:
    if proposal is None or proposal.operation_type != "save_trader_profile":
        return False
    payload = proposal.payload_json or {}
    change = payload.get("change") if isinstance(payload, dict) else None
    return (isinstance(change, dict)
            and change.get("profile_fields") == {"portfolio_goal": GOAL}
            and change.get("context_update_mode") == "replace")


def _valid_intro(turn: dict) -> bool:
    content = str(turn.get("content") or "")
    return (turn.get("status") == "clarification_required"
            and not turn.get("proposal_id")
            and "portefeuille" in content.casefold()
            and "?" in content)


async def _case(namespace: str, release_sha: str, owner: int) -> dict:
    from backend.infrastructure.database import async_session_factory
    from backend.infrastructure.repositories.user_repository import UserRepository
    from backend.services.finn_v2_tool_adapters.profile_tool_adapter import ProfileToolAdapter

    child = _seed(namespace, release_sha, owner)
    stage = "intro"
    try:
        intro = await _turn(child, INTRO)
        # A question that collects a required profile field is a terminal
        # clarification, not a completed read answer.
        if not _valid_intro(intro):
            raise RuntimeError("portfolio_goal_intro_missing")
        stage = "proposal"
        proposed = await _turn(child, GOAL, conversation_id=intro["conversation_id"])
        if (proposed["status"] != "completed" or not proposed["proposal_id"]
                or proposed["conversation_id"] != intro["conversation_id"]):
            raise RuntimeError("portfolio_goal_proposal_missing")
        before = _state(namespace, release_sha, owner)
        if before["goal"] or before["proposals"] != 1 or not before["safe"]:
            raise RuntimeError("portfolio_goal_preconfirm_write")
        stage = "confirmation"
        statuses = await _confirm(child, proposed["proposal_id"])
        if statuses != ("succeeded", "already_executed"):
            raise RuntimeError("portfolio_goal_replay_failed")
        saved = _state(namespace, release_sha, owner)
        if saved["goal"] != GOAL or not saved["safe"]:
            raise RuntimeError("portfolio_goal_persist_failed")
        stage = "readback"
        async with async_session_factory() as session:
            profile = (await ProfileToolAdapter(session).execute(user_id=child))["data"]
            if (profile.portfolio_goal != GOAL or profile.trader_context != OLD_CONTEXT
                    or profile.paper_cash_alert_below_pct != ALERTS["paper_cash_alert_below_pct"]
                    or profile.live_cash_alert_below_pct != ALERTS["live_cash_alert_below_pct"]):
                raise RuntimeError("portfolio_goal_persist_failed")
        stage = "edit_clear"
        async with async_session_factory() as session:
            await UserRepository(session).update_ai_preferences(child, {"portfolio_goal": EDITED})
        if _state(namespace, release_sha, owner)["goal"] != EDITED:
            raise RuntimeError("portfolio_goal_edit_failed")
        async with async_session_factory() as session:
            await UserRepository(session).update_ai_preferences(child, {"portfolio_goal": ""})
        if _state(namespace, release_sha, owner)["goal"] != "":
            raise RuntimeError("portfolio_goal_edit_failed")
        return {"result": "PASS", "intro": True, "exact_proposal": True,
                "preconfirm_unchanged": True, "confirmation": True,
                "replay": True, "readback": True, "edit_clear": True,
                "alerts_and_context_preserved": True,
                "confirmations": 1, "executions": 1}
    except Exception as error:
        code = str(error)
        result = {"result": "FAIL", "reason": code if code in FAILURES else "portfolio_goal_runtime_failed",
                  "failure_stage": stage, "confirmations": None, "executions": None}
        if stage == "intro" and "intro" in locals():
            content = str(intro.get("content") or "")
            result["intro_checks"] = {
                "clarification_status": intro.get("status") == "clarification_required",
                "no_proposal": not intro.get("proposal_id"),
                "portfolio_question": "portefeuille" in content.casefold() and "?" in content,
            }
        return result


def run(namespace: str, release_sha: str) -> dict:
    owner = _bound(namespace, release_sha)
    from backend.infrastructure.database import engine
    from backend.scripts.probe_protected_paper_exit_reconciliation import _guard_live_exchange

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        with _guard_live_exchange() as live_attempts:
            result = loop.run_until_complete(_case(namespace, release_sha, owner))
            if live_attempts:
                result = {"result": "FAIL", "reason": "portfolio_goal_fixture_unsafe"}
            if result["result"] == "PASS":
                _cleanup(namespace, release_sha, owner)
            result["live_calls"] = len(live_attempts)
            result["fixture_state"] = ("cleaned" if result["result"] == "PASS"
                                       else "quarantined_inactive")
            return result
    finally:
        loop.run_until_complete(engine.dispose())
        loop.close()
        asyncio.set_event_loop(None)


def audit(namespace: str, release_sha: str) -> dict:
    owner = _recovery_bound(namespace, release_sha, cleanup=False)
    try:
        origin = _origin_sha(namespace, owner)
        if origin is None:
            return {"result": "PASS", "state": "NO_RETAINED_FIXTURE",
                    "safe_to_cleanup": False}
        state = _state(namespace, origin, owner)
        return {"result": "PASS" if state["safe"] else "FAIL",
                "state": "QUARANTINED_INACTIVE", "safe_to_cleanup": state["safe"],
                "bounded_runs": state["runs"], "bounded_proposals": state["proposals"],
                "safety_checks": state["safety_checks"]}
    except Exception:
        return {"result": "FAIL", "state": "UNSAFE_FIXTURE", "safe_to_cleanup": False}


def cleanup(namespace: str, release_sha: str) -> dict:
    owner = _recovery_bound(namespace, release_sha, cleanup=True)
    origin = _origin_sha(namespace, owner)
    if origin is None:
        return {"result": "PASS", "state": "NO_RETAINED_FIXTURE",
                "cleanup_verified": True}
    _cleanup(namespace, origin, owner)
    return {"result": "PASS", "state": "CLEANED", "cleanup_verified": True}
