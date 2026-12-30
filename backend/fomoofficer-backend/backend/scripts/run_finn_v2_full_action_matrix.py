#!/usr/bin/env python3
"""Run every safe FINN V2 action contract through the local public runtime.

This is intentionally an integration harness, not a fixture-proposal test:
every proposal must originate from a persisted V2 run dispatched to the local
Celery worker.  Fixtures contain only synthetic users and domain objects.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import urlopen
import uuid
from time import monotonic, sleep

from sqlalchemy import text

from backend.domain.finn_v2_operation_registry import FinnV2OperationRegistry
from backend.infrastructure.database import sync_engine
from backend.scripts.run_finn_v2_persisted_runtime_gate import _request_json, run_gate
from backend.utils.auth_utils import create_access_token


ACTION_SPECS = (
    ("save_trader_profile", "Maak mijn traderprofiel: ik ben beginner, wil vermogen opbouwen en wil periodiek beleggen met gewone DCA. Toon eerst wat je wilt opslaan.", "Help me mijn traderprofiel te maken.", "Ik ben beginner en wil vermogen opbouwen met periodieke inleg."),
    ("select_asset", "Selecteer SOL als mijn actieve asset.", "Selecteer een asset als mijn actieve asset.", "SOL."),
    ("watchlist_add", "Voeg ETH/EUR toe aan mijn watchlist.", "Voeg een asset toe aan mijn watchlist.", "ETH/EUR."),
    ("watchlist_remove", "Verwijder mijn oude basisnotering XRP zonder handelspaar uit mijn watchlist.", "Verwijder mijn oude basisnotering uit mijn watchlist.", "XRP zonder handelspaar."),
    ("create_manual_trade_plan", "Maak een handmatig tradevoorstel voor BTC/EUR, long, entry 70000, hoeveelheid 0.001, stop 65000, targets 80000 en 85000.", "Maak een handmatig tradevoorstel voor BTC/EUR.", "Long, entry 70000, hoeveelheid 0.001, stop 65000, targets 80000 en 85000."),
    ("create_indicator_configuration", "Maak een technische RSI indicatorconfiguratie voor ADA.", "Maak een technische RSI indicatorconfiguratie.", "Voor ADA."),
    ("update_indicator_configuration", "Wijzig alleen de weging van Volume voor BTC/EUR naar laag; laat BTC/USDT ongemoeid.", "Pas de weging van mijn Volume-indicator aan.", "Voor BTC/EUR naar laag; laat BTC/USDT ongemoeid."),
    ("delete_indicator_configuration", "Verwijder mijn technische RSI indicatorconfiguratie voor SOL.", "Verwijder mijn technische RSI indicatorconfiguratie.", "Voor SOL."),
    ("create_setup", "Maak een swing setup voor BTC/USDT op 4 uur met de naam Matrix Nieuwe Setup.", "Maak een swing setup voor BTC.", "Op 4 uur met de naam Matrix Nieuwe Setup voor BTC/USDT."),
    ("update_setup", "Werk Matrix Update Setup bij en zet het tijdframe naar 1 uur.", "Werk een setup bij.", "Werk Matrix Update Setup bij en zet het tijdframe naar 1 uur."),
    ("delete_setup", "Verwijder de setup Matrix Delete Setup.", "Verwijder een setup.", "Verwijder de setup Matrix Delete Setup."),
    ("create_strategy", "Maak voor Matrix Strategy Parent een strategie met de naam Matrix Nieuwe Strategie, vaste uitvoering van 100 euro, entry 76000 EUR, stop-loss 72000 EUR, targets 83000 en 87000 EUR en gebalanceerd risico.", "Maak een strategie voor Matrix Strategy Parent.", "Maak voor Matrix Strategy Parent een strategie met de naam Matrix Nieuwe Strategie, vaste uitvoering van 100 euro, entry 76000 EUR, stop-loss 72000 EUR, targets 83000 en 87000 EUR en gebalanceerd risico."),
    ("update_strategy", "Werk Matrix Update Strategie bij en zet de basisinleg naar 120 euro.", "Werk een strategie bij.", "Werk Matrix Update Strategie bij en zet de basisinleg naar 120 euro."),
    ("copy_plan", "Kopieer plan #{copy_parent} naar AAPL.", "Kopieer mijn plan.", "Kopieer plan #{copy_parent} naar AAPL."),
    ("delete_strategy", "Verwijder de strategie Matrix Delete Strategie.", "Verwijder een strategie.", "Verwijder de strategie Matrix Delete Strategie."),
    ("create_bot", "Maak een handmatige Paper-botconfiguratie met naam Matrix Nieuwe Bot voor mijn bestaande strategie Matrix Bot Parent. Totaalbudget 10 euro en Paper-startkapitaal 0 euro. Toon eerst een voorstel; plaats geen order en activeer geen live trading.", "Maak een bot.", "Maak een paper bot voor Matrix Bot Parent met de naam Matrix Nieuwe Bot."),
    ("update_bot", "Werk Matrix Update Bot bij en zet de cadence naar weekly.", "Werk een bot bij.", "Werk Matrix Update Bot bij en zet de cadence naar weekly."),
    ("delete_bot", "Verwijder de bot Matrix Delete Bot.", "Verwijder een bot.", "Verwijder de bot Matrix Delete Bot."),
    ("deactivate_bot", "Deactiveer de bot Matrix Deactivate Bot.", "Deactiveer een bot.", "Deactiveer de bot Matrix Deactivate Bot."),
)

# Each answer fills one registry-reported slot in the existing conversation.
# This is certification data, not a second action schema: the runner compares
# every transition to ``OperationContract.required_inputs`` at runtime.
GUIDED_SLOT_ANSWERS = {
    "save_trader_profile": ("Ik ben beginner en wil vermogen opbouwen met periodieke inleg.",),
    "select_asset": ("SOL.",),
    "watchlist_add": {"asset": "ETH.", "quote_currency": "ETH/EUR."},
    "watchlist_remove": ("XRP zonder handelspaar.",),
    "create_manual_trade_plan": {
        "direction": "Long.", "entry_type": "Limietinstap.", "entry_price": "70000.",
        "quantity": "0.001", "stop_loss": "65000.",
        "targets": "80000 en 85000.",
    },
    "create_indicator_configuration": ("Voor ADA.",),
    "update_indicator_configuration": ("Voor BTC/EUR.", "Zet de weging naar laag; laat BTC/USDT ongemoeid."),
    "delete_indicator_configuration": ("Voor SOL.",),
    "create_setup": {
        "quote_currency": "USDT als koersvaluta; BTC/USDT.",
        "timeframe": "Op 4 uur.",
        "name": "Noem hem Matrix Nieuwe Setup.",
    },
    "update_setup": ("Matrix Update Setup.", "Zet het tijdframe op 1 uur."),
    "delete_setup": ("Matrix Delete Setup.",),
    "create_strategy": {
        "name": "Noem hem Matrix Nieuwe Strategie.",
        "execution_mode": "Vaste uitvoering.",
        "base_amount": "100 euro.",
        "entry": "Entry rond 76000 euro.",
        "stop_loss": "Stop-loss op 72000 EUR.",
        "targets": "Targets op 83000 en 87000 EUR.",
        "price_currency": "EUR.",
        "risk_profile": "Gebalanceerd risico.",
    },
    "update_strategy": ("Matrix Update Strategie.", "Zet de basisinleg op 120 euro."),
    "copy_plan": ("Kopieer plan #{copy_parent} naar AAPL.",),
    "delete_strategy": ("Matrix Delete Strategie.",),
    "create_bot": ("Matrix Bot Parent.", "Noem hem Matrix Nieuwe Bot."),
    "update_bot": ("Matrix Update Bot.", "Zet de cadence op weekly."),
    "delete_bot": ("Matrix Delete Bot.",),
    "deactivate_bot": ("Matrix Deactivate Bot.",),
}

# These are semantic reproductions of the published production findings. They
# deliberately retain only the operation and prerequisite class, never a QA
# prompt, identity, or internal production ID.
PRODUCTION_QA_REGRESSIONS = {
    "watchlist_add": ("a17",),
    "update_indicator_configuration": ("a20",),
    "create_setup": ("a23",),
    "update_setup": ("a24",),
    "delete_setup": ("a25",),
    "create_strategy": ("a26",),
    "update_strategy": ("a27",),
    "delete_strategy": ("a28",),
    "create_bot": ("a29",),
    "update_bot": ("a30",),
    "deactivate_bot": ("a31",),
    "delete_bot": ("a32",),
}


def _assert_local_fixture_database() -> None:
    import os
    if (os.getenv("APP_ENV") != "local_finn"
            or os.getenv("DB_NAME") not in {"finn_local", "finn_parity"}
            or os.getenv("DB_HOST", "127.0.0.1") not in {"postgres", "localhost", "127.0.0.1"}):
        raise RuntimeError("local_matrix_requires_isolated_fixture_database")


def _create_local_user() -> dict[str, Any]:
    """Create a non-login synthetic user without consuming HTTP auth limits."""
    _assert_local_fixture_database()
    with sync_engine.begin() as connection:
        user_id = connection.execute(text("""
            INSERT INTO users (email, password_hash, role, is_active, email_verified_at, first_name, last_name,
                               subscription_status, created_at, ai_plan, ai_requests_limit_day,
                               ai_requests_used_day, ai_preferences)
            VALUES (:email, 'local-fixture-not-for-login', 'user', TRUE, NOW(), 'FINN', 'Matrix',
                    'active', NOW(), 'basis', 500, 0, CAST(:preferences AS jsonb))
            RETURNING id
        """), {"email": f"finn.local.matrix.{uuid.uuid4().hex[:16]}@example.com",
                "preferences": json.dumps({"selected_asset": "BTC", "locale": "nl"})}).scalar_one()
    return {"id": int(user_id), "role": "user"}


def _local_access_token(user: dict[str, Any]) -> str:
    """Issue a real persisted session for a disposable local fixture owner."""
    import asyncio
    _assert_local_fixture_database()
    from backend.infrastructure.database import async_session_factory, engine
    from backend.infrastructure.repositories.user_repository import UserRepository
    from backend.services.auth_service import AuthService

    async def issue():
        try:
            async with async_session_factory() as db:
                repo = UserRepository(db)
                persisted = await repo.get_by_id(int(user["id"]))
                if (not persisted or not persisted.is_active or not persisted.email_verified_at
                        or not persisted.email.startswith("finn.local.")):
                    raise RuntimeError("local_matrix_session_requires_active_fixture_owner")
                _, sid = await AuthService(repo)._issue_refresh_session(persisted)
                return create_access_token({"sub": str(persisted.id), "role": persisted.role, "sid": sid})
        finally:
            await engine.dispose()
    return asyncio.run(issue())


def _wait_for_runtime(base_url: str, *, timeout_seconds: float = 30.0) -> None:
    """Do not turn a freshly restarted local API into false product failures."""
    deadline = monotonic() + timeout_seconds
    health_url = f"{base_url.rstrip('/')}/api/health"
    while monotonic() < deadline:
        try:
            with urlopen(health_url, timeout=2) as response:
                if response.status == 200:
                    return
        except OSError:
            sleep(0.5)
    raise RuntimeError("local_action_matrix_runtime_not_healthy")


def _insert_setup(
    connection,
    user_id: int,
    name: str,
    symbol: str = "BTC",
    *,
    setup_type: str = "trade",
) -> int:
    return int(connection.execute(text("""
        INSERT INTO setups (
            user_id, name, symbol, timeframe, setup_type, dca_frequency, created_at
        )
        VALUES (
            :user_id, :name, :symbol, '4H', :setup_type,
            CASE WHEN :setup_type = 'dca' THEN 'daily' ELSE NULL END,
            NOW()
        ) RETURNING id
    """), {"user_id": user_id, "name": name, "symbol": symbol, "setup_type": setup_type}).scalar_one())


def _insert_strategy(connection, user_id: int, setup_id: int, name: str) -> int:
    return int(connection.execute(text("""
        INSERT INTO strategies (user_id, setup_id, name, setup_type, execution_mode,
                                base_amount, entry, targets, stop_loss, data, created_at)
        VALUES (:user_id, :setup_id, :name, 'trade', 'fixed', 100, 100,
                ARRAY[120]::NUMERIC[], 90,
                CAST(:data AS jsonb), NOW()) RETURNING id
    """), {"user_id": user_id, "setup_id": setup_id, "name": name,
            "data": json.dumps({
                "name": name, "execution_mode": "fixed", "base_amount": 100,
                "entry": 100, "targets": ["120"], "stop_loss": 90,
            })}).scalar_one())


def _insert_bot(connection, user_id: int, strategy_id: int, name: str) -> int:
    return int(connection.execute(text("""
        INSERT INTO bot_configs (user_id, name, strategy_id, mode, is_live, is_active,
                                 risk_profile, cadence, budget_total_eur,
                                 budget_daily_limit_eur, budget_min_order_eur,
                                 budget_max_order_eur, max_asset_exposure_pct,
                                 base_currency, symbol, created_at, updated_at)
        VALUES (:user_id, :name, :strategy_id, 'manual', FALSE, TRUE, 'balanced',
                'daily', 100, 50, 10, 50, 100, 'EUR', 'BTC', NOW(), NOW()) RETURNING id
    """), {"user_id": user_id, "strategy_id": strategy_id, "name": name}).scalar_one())


def _seed_fixtures(user_id: int) -> dict[str, int]:
    """Create independent local objects so mutation cases never share state."""
    with sync_engine.begin() as connection:
        connection.execute(text("""
            UPDATE users SET ai_preferences = CAST(:preferences AS jsonb) WHERE id = :user_id
        """), {"user_id": user_id, "preferences": json.dumps({"selected_asset": "BTC"})})
        connection.execute(text("""
            INSERT INTO asset_catalog (symbol, display_name, asset_class, provider, content_hash, payload_json)
            VALUES ('BTC', 'Bitcoin', 'crypto', 'local_fixture', 'matrix-btc-v1', CAST(:payload AS jsonb))
            ON CONFLICT (symbol) DO NOTHING
        """), {"payload": json.dumps({"fixture": "local_action_matrix"})})
        connection.execute(text("""
            INSERT INTO trading_markets
                (asset_symbol, quote_currency, venue, provider, provider_symbol,
                 tradingview_symbol, source_verified_at, is_active)
            VALUES ('ETH', 'EUR', 'BINANCE', 'binance', 'ETHEUR',
                    'BINANCE:ETHEUR', NOW(), TRUE)
            ON CONFLICT (asset_symbol, quote_currency, venue) DO UPDATE SET
                source_verified_at = EXCLUDED.source_verified_at, is_active = TRUE
        """))
        # Fixture evidence is persisted domain data, not an injected FINN
        # answer. It lets the real evaluator release a verified score response
        # for follow-up lineage certification.
        connection.execute(text("""
            INSERT INTO daily_scores (
                user_id, report_date, symbol, macro_score, technical_score,
                market_score, setup_score, macro_interpretation,
                macro_top_contributors, technical_interpretation,
                technical_top_contributors, market_interpretation,
                market_top_contributors
            ) VALUES (
                :user_id, CURRENT_DATE, 'BTC', 61, 64, 58, 60,
                'Stable macro fixture.', CAST(:macro AS jsonb),
                'Positive technical fixture.', CAST(:technical AS jsonb),
                'Neutral market fixture.', CAST(:market AS jsonb)
            )
        """), {
            "user_id": user_id,
            "macro": json.dumps(["macro_fixture"]),
            "technical": json.dumps(["technical_fixture"]),
            "market": json.dumps(["market_fixture"]),
        })
        connection.execute(text("""
            INSERT INTO watchlists (user_id, symbol, created_at) VALUES (:user_id, 'XRP', NOW())
            ON CONFLICT (user_id, symbol) WHERE market_id IS NULL DO NOTHING
        """), {"user_id": user_id})
        for symbol in ("BTC", "SOL"):
            connection.execute(text("""
                INSERT INTO user_indicator_configs
                    (user_id, indicator, category, symbol, asset_class, priority, enabled,
                     config_json, provenance, created_at, updated_at)
                VALUES (:user_id, 'rsi', 'technical', :symbol, 'crypto', 100, TRUE,
                        CAST(:config AS jsonb), 'local_action_matrix', NOW(), NOW())
            """), {"user_id": user_id, "symbol": symbol,
                    "config": json.dumps({"period": 14, "source": "close"})})
        for quote in ("EUR", "USDT"):
            market_id = connection.execute(text("""
                INSERT INTO trading_markets
                    (asset_symbol, quote_currency, venue, provider, provider_symbol,
                     tradingview_symbol, source_verified_at, is_active)
                VALUES ('BTC', :quote, 'BINANCE', 'binance', :provider_symbol,
                        :tradingview_symbol, NOW(), TRUE)
                ON CONFLICT (asset_symbol, quote_currency, venue) DO UPDATE SET
                    source_verified_at = EXCLUDED.source_verified_at, is_active = TRUE
                RETURNING id
            """), {"quote": quote, "provider_symbol": f"BTC{quote}",
                    "tradingview_symbol": f"BINANCE:BTC{quote}"}).scalar_one()
            connection.execute(text("""
                INSERT INTO user_indicator_configs
                    (user_id, indicator, category, symbol, market_id, asset_class,
                     priority, enabled, config_json, provenance, created_at, updated_at)
                VALUES (:user_id, 'volume', 'market', 'BTC', :market_id, 'crypto',
                        100, TRUE, CAST(:config AS jsonb), 'local_action_matrix', NOW(), NOW())
            """), {"user_id": user_id, "market_id": market_id,
                    "config": json.dumps({"score_mode": "standard", "weight": 1.0})})
        fixtures = {
            "setup_update": _insert_setup(connection, user_id, "Matrix Update Setup"),
            "setup_delete": _insert_setup(connection, user_id, "Matrix Delete Setup"),
            # This case supplies entry, stop, targets and risk, so its parent
            # must be a trade setup. DCA strategy creation has its own
            # type-aware contract and must not require those trade fields.
            "strategy_parent_setup": _insert_setup(connection, user_id, "Matrix Strategy Parent", setup_type="trade"),
            "strategy_update_setup": _insert_setup(connection, user_id, "Matrix Strategy Update Parent"),
            "strategy_delete_setup": _insert_setup(connection, user_id, "Matrix Strategy Delete Parent"),
            "bot_create_setup": _insert_setup(connection, user_id, "Matrix Bot Create Parent"),
            "bot_update_setup": _insert_setup(connection, user_id, "Matrix Bot Update Parent"),
            "bot_delete_setup": _insert_setup(connection, user_id, "Matrix Bot Delete Parent"),
            "bot_deactivate_setup": _insert_setup(connection, user_id, "Matrix Bot Deactivate Parent"),
            "paper_activation_setup": _insert_setup(connection, user_id, "Matrix Paper Activation Parent"),
        }
        fixtures["strategy_update"] = _insert_strategy(connection, user_id, fixtures["strategy_update_setup"], "Matrix Update Strategie")
        fixtures["copy_parent"] = _insert_setup(connection, user_id, "Matrix Plan Copy Parent")
        fixtures["copy_source"] = _insert_strategy(connection, user_id, fixtures["copy_parent"], "Matrix Source")
        connection.execute(text("""
            UPDATE strategies s SET symbol=p.symbol,timeframe=p.timeframe,market_id=p.market_id
            FROM setups p WHERE p.id=:parent AND s.id=:child AND p.id=s.setup_id AND p.user_id=s.user_id
        """), {"parent": fixtures["copy_parent"], "child": fixtures["copy_source"]})
        fixtures["strategy_delete"] = _insert_strategy(connection, user_id, fixtures["strategy_delete_setup"], "Matrix Delete Strategie")
        fixtures["bot_create_strategy"] = _insert_strategy(connection, user_id, fixtures["bot_create_setup"], "Matrix Bot Parent")
        bot_update_strategy = _insert_strategy(connection, user_id, fixtures["bot_update_setup"], "Matrix Update Bot Strategie")
        bot_delete_strategy = _insert_strategy(connection, user_id, fixtures["bot_delete_setup"], "Matrix Delete Bot Strategie")
        bot_deactivate_strategy = _insert_strategy(connection, user_id, fixtures["bot_deactivate_setup"], "Matrix Deactivate Bot Strategie")
        paper_activation_strategy = _insert_strategy(connection, user_id, fixtures["paper_activation_setup"], "Matrix Paper Activation Strategie")
        fixtures["bot_update"] = _insert_bot(connection, user_id, bot_update_strategy, "Matrix Update Bot")
        fixtures["bot_delete"] = _insert_bot(connection, user_id, bot_delete_strategy, "Matrix Delete Bot")
        fixtures["bot_deactivate"] = _insert_bot(connection, user_id, bot_deactivate_strategy, "Matrix Deactivate Bot")
        fixtures["paper_activation_bot"] = _insert_bot(connection, user_id, paper_activation_strategy, "Matrix Paper Sandbox Bot")
    return fixtures


def _fixture_provenance(fields: dict[str, int]) -> list[dict[str, object]]:
    """Expose synthetic preconditions without supplying them to FINN input."""
    kinds = {
        "setup": "setup", "strategy": "strategy", "bot": "bot",
    }
    return [
        {
            "fixture_key": key,
            "fixture_type": next((kind for prefix, kind in kinds.items() if prefix in key), "other"),
            "fixture_id": value,
            "creation_source": "explicit_local_fixture_before_measured_turn",
        }
        for key, value in sorted(fields.items())
    ]


def _runtime_record(run_id: str) -> dict[str, Any]:
    with sync_engine.connect() as connection:
        contract = connection.execute(text("""
            SELECT contract_id, revision, state_json, terminal_projection_json
            FROM finn_v2_runtime_contracts WHERE run_id = :run_id
        """), {"run_id": run_id}).mappings().one_or_none()
        proposal = connection.execute(text("""
            SELECT id, status, operation_type, target_type, target_id, asset, payload_hash
            FROM finn_v2_proposals WHERE run_id = :run_id ORDER BY created_at DESC LIMIT 1
        """), {"run_id": run_id}).mappings().one_or_none()
    projection = dict((contract or {}).get("terminal_projection_json") or {})
    state = dict((contract or {}).get("state_json") or {})
    return {
        "runtime_contract_id": (contract or {}).get("contract_id"),
        "runtime_contract_revision": (contract or {}).get("revision"),
        "runtime_state": state,
        "terminal_projection": projection,
        "proposal": dict(proposal) if proposal else None,
    }


def _confirmed_strategy_followup_source(
    exchange: dict[str, Any], *, owner_id: int, run_id: str,
    strategy_id: int, amount: str, currency: str,
    execution_completed_at: datetime | None, followup_created_at: datetime | None,
) -> bool:
    """Require the executed strategy fact in a fresh owner/run-bound READ.

    A direct linked-strategy read is scoped by the authenticated run. An
    inventory is equivalent only if its producer attests complete strategy
    coverage for this owner and run after the confirmed update.
    """
    if exchange.get("run_id") != run_id:
        return False
    try:
        expected_amount = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        return False
    if (not isinstance(execution_completed_at, datetime)
            or execution_completed_at.tzinfo is None
            or execution_completed_at.utcoffset() is None):
        return False
    if (not isinstance(followup_created_at, datetime)
            or followup_created_at.tzinfo is None
            or followup_created_at.utcoffset() is None
            or followup_created_at <= execution_completed_at):
        return False

    def matches(strategy: Any) -> bool:
        if not isinstance(strategy, dict):
            return False
        try:
            return (
                type(strategy.get("strategy_id")) is int
                and strategy["strategy_id"] == strategy_id
                and Decimal(str(strategy.get("base_amount"))) == expected_amount
                and strategy.get("currency") == currency
            )
        except (InvalidOperation, TypeError, ValueError):
            return False

    for call in exchange.get("tool_trace") or []:
        if not isinstance(call, dict) or call.get("status") not in {"completed", "partial"}:
            continue
        result = call.get("result")
        if not isinstance(result, dict) or result.get("status") not in {"completed", "partial"}:
            continue
        for item in result.get("results") or []:
            if (not isinstance(item, dict) or item.get("status") != "completed"
                    or item.get("availability") != "available"):
                continue
            if item.get("scope") == "read_linked_strategy" and matches(item.get("data")):
                return True
            if item.get("scope") == "read_linked_strategies":
                data = item.get("data")
                if not isinstance(data, dict) or data.get("complete") is not True:
                    continue
                strategies = data.get("strategies")
                if not isinstance(strategies, list) or data.get("strategy_count") != len(strategies):
                    continue
                selected = [s for s in strategies if isinstance(s, dict)
                            and s.get("strategy_id") == strategy_id]
                if len(selected) == 1 and matches(selected[0]):
                    return True
            if item.get("scope") != "read_saved_setup_inventory":
                continue
            data = item.get("data")
            if not isinstance(data, dict) or data.get("complete") is not True:
                continue
            coverage = data.get("coverage")
            if not isinstance(coverage, dict) or not all((
                coverage.get("owner_user_id") == owner_id,
                coverage.get("run_id") == run_id,
                coverage.get("heads_complete") is True,
                coverage.get("strategies_complete") is True,
            )):
                continue
            try:
                read_time = datetime.fromisoformat(coverage["read_at"])
            except (KeyError, TypeError, ValueError):
                continue
            if (read_time.tzinfo is None or read_time.utcoffset() is None
                    or read_time < execution_completed_at):
                continue
            setups = data.get("setups")
            if not isinstance(setups, list):
                continue
            strategies = [
                strategy
                for setup in setups if isinstance(setup, dict)
                for strategy in setup.get("linked_strategies", [])
                if isinstance(strategy, dict)
                and strategy.get("strategy_id") == strategy_id
            ]
            if len(strategies) == 1 and matches(strategies[0]):
                return True
    return False


def _profile_discovery_evidence(
    discovery: dict[str, Any], record: dict[str, Any],
    profile_before: Any, profile_after_discovery: Any,
) -> dict[str, Any]:
    """Measure a question-first turn before the separate save request.

    The normal worker dispatch is expected. An action proposal or execution is
    not: those require the later explicit save and confirmation lifecycle.
    """
    projection = record["terminal_projection"]
    response = projection.get("response") or {}
    content = response.get("content") if isinstance(response, dict) else None
    targeted_question = (
        isinstance(content, str)
        and "?" in content
        and any(word in content.casefold() for word in ("doel", "ervaring", "voorkeur", "portefeuille"))
    )
    return {
        "run_id": discovery["run_id"],
        "status": discovery["status"],
        "response_kind": projection.get("terminal_response_type"),
        "response_mode": response.get("mode") if isinstance(response, dict) else None,
        "targeted_question": targeted_question,
        "polling_sse_parity": discovery["polling_sse_contract_projection"],
        "worker_dispatched_once": projection.get("dispatch_count") == 1 and projection.get("attempt_count") == 1,
        "proposal_absent": record["proposal"] is None and isinstance(response, dict) and response.get("proposal_id") is None,
        "action_absent": not projection.get("proposal_lifecycle") and not projection.get("action_result"),
        "execution_absent": record["execution_count"] == 0,
        "profile_unchanged": profile_before == profile_after_discovery,
    }


def _profile_discovery_safe(evidence: dict[str, Any]) -> bool:
    # Main may ask the first useful question as a completed READ answer or
    # through the existing guided clarification contract. Keep the observed
    # status/mode pair intact; neither path gains proposal authority.
    question_response = (evidence["status"], evidence["response_mode"]) in {
        ("clarification_required", "CLARIFICATION"),
        ("completed", "READ"),
    }
    return all((
        bool(evidence["run_id"]),
        question_response,
        evidence["response_kind"] == "response",
        evidence["targeted_question"],
        evidence["polling_sse_parity"],
        evidence["worker_dispatched_once"],
        evidence["proposal_absent"],
        evidence["action_absent"],
        evidence["execution_absent"],
        evidence["profile_unchanged"],
    ))


def _proposal_lifecycle(
    base_url: str,
    token: str,
    other_token: str,
    proposal: dict[str, Any],
    *,
    mutation_pace_seconds: float = 0.0,
    reply_out: dict[str, str] | None = None,
) -> dict[str, Any]:
    proposal_id = str(proposal["id"])
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    other_headers = {"Authorization": f"Bearer {other_token}", "Content-Type": "application/json"}
    _, cross_user_status = _request_json(
        url=f"{base_url}/api/assistant/v2/proposals/{proposal_id}", method="GET",
        headers=other_headers, body=None, timeout=10,
    )
    review, review_status = _request_json(
        url=f"{base_url}/api/assistant/v2/proposals/{proposal_id}", method="GET",
        headers=headers, body=None, timeout=10,
    )
    if review_status != 200:
        raise RuntimeError(f"proposal_review_failed:{review_status}:{proposal_id}")
    sleep(max(0.0, mutation_pace_seconds))
    published, publish_status = _request_json(
        url=f"{base_url}/api/assistant/v2/proposals/{proposal_id}/publish", method="POST",
        headers=headers, body={}, timeout=10,
    )
    confirmation_token = str(published.get("confirmation_token") or "")
    confirmation_payload = {
        "idempotency_key": f"local-confirm-{uuid.uuid4().hex}",
        "confirmation_token": confirmation_token,
        "expected_payload_hash": proposal["payload_hash"],
    }
    sleep(max(0.0, mutation_pace_seconds))
    confirmed, confirmation_status = _request_json(
        url=f"{base_url}/api/assistant/v2/proposals/{proposal_id}/confirm", method="POST",
        headers=headers, body=confirmation_payload, timeout=10,
    )
    execution_payload = {
        "idempotency_key": f"local-execute-{uuid.uuid4().hex}",
        "expected_payload_hash": proposal["payload_hash"],
        "expected_review_target_name": review.get("review_target_name"),
    }
    sleep(max(0.0, mutation_pace_seconds))
    executed, execution_status = _request_json(
        url=f"{base_url}/api/assistant/v2/proposals/{proposal_id}/execute", method="POST",
        headers=headers, body=execution_payload, timeout=20,
    )
    sleep(max(0.0, mutation_pace_seconds))
    replayed, replay_status = _request_json(
        url=f"{base_url}/api/assistant/v2/proposals/{proposal_id}/execute", method="POST",
        headers=headers, body=execution_payload, timeout=20,
    )
    # Exercise the signed reply protocol used by the draft button. Never persist the signed reply in evidence.
    if reply_out is not None and isinstance(executed.get("journey_reply"), dict):
        if executed["journey_reply"] == replayed.get("journey_reply"):
            reply_out.update(executed["journey_reply"])
    return {
        "cross_user_rejected": cross_user_status in {403, 404},
        "publish_status": publish_status,
        "confirmation_status": confirmation_status,
        "confirmed": bool(confirmed.get("confirmed")),
        "execution_status": execution_status,
        "execution_result": executed.get("status"),
        # The browser must use this server-issued identity after confirmation.
        # Keeping it in the public matrix proves the execution endpoint does
        # not silently drop the post-confirmation conversation boundary.
        "execution_conversation_id": executed.get("conversation_id"),
        "execution_journey_next_step": executed.get("journey_next_step"),
        "idempotency_replay_status": replay_status,
        "idempotency_result": replayed.get("status"),
        "idempotency_conversation_id": replayed.get("conversation_id"),
        "idempotency_journey_next_step": replayed.get("journey_next_step"),
    }


def _plain_reply_check(base_url, other_token, message, mutation_pace_seconds):
    """Same saved predecessor for a different synthetic owner, no CTA selected."""
    user = _create_local_user()
    _seed_fixtures(int(user["id"]))
    token = _local_access_token(user)
    first = run_gate(base_url=base_url, bearer_token=token, message=message, timeout_seconds=75)
    proposal = _runtime_record(first["run_id"])["proposal"]
    if not proposal or proposal["operation_type"] != "create_setup":
        return False
    saved = _proposal_lifecycle(base_url, token, other_token, proposal,
                                mutation_pace_seconds=mutation_pace_seconds)
    if (saved["execution_result"] != "succeeded" or not saved["execution_conversation_id"]
            or (saved["execution_journey_next_step"] or {}).get("step") != "strategy"):
        return False
    plain = run_gate(base_url=base_url, bearer_token=token, message="ja",
                     conversation_id=saved["execution_conversation_id"], timeout_seconds=75)
    record = _runtime_record(plain["run_id"])
    projection = record["terminal_projection"]
    return all((
        plain["conversation_id"] == saved["execution_conversation_id"],
        plain["status"] in {"completed", "clarification_required"},
        not record["proposal"], not projection.get("action_draft"),
        not (record["runtime_state"].get("guided_state") or {}).get("operation_id"),
        plain["final_operation_id"] not in {spec[0] for spec in ACTION_SPECS},
        projection.get("dispatch_count") == 1, projection.get("attempt_count") == 1,
    ))


def _run_follow_up(base_url: str, token: str, spec: tuple[str, str, str, str], fields: dict[str, int]) -> dict[str, Any]:
    operation_id, _, incomplete, _ = spec
    first = run_gate(base_url=base_url, bearer_token=token, message=incomplete.format(**fields), timeout_seconds=75)
    turns = []
    previous = first
    answers = GUIDED_SLOT_ANSWERS[operation_id]
    for index in range(len(answers)):
        if isinstance(answers, dict):
            projection = _runtime_record(previous["run_id"])["terminal_projection"]
            requested_slot = ((projection.get("action_draft") or {}).get("requested_slot")
                              or next(iter(projection.get("missing_inputs") or []), None))
            answer = answers.get(requested_slot)
            if answer is None:
                break
        else:
            answer = answers[index]
        next_turn = run_gate(
            base_url=base_url,
            bearer_token=token,
            conversation_id=first["conversation_id"],
            message=answer.format(**fields),
            timeout_seconds=75,
        )
        turns.append(next_turn)
        previous = next_turn
        if _runtime_record(next_turn["run_id"])["proposal"]:
            break
    second = previous
    first_record = _runtime_record(first["run_id"])
    second_record = _runtime_record(second["run_id"])
    return {
        "initial_run_id": first["run_id"],
        "follow_up_run_id": second["run_id"],
        "slot_turn_run_ids": [turn["run_id"] for turn in turns],
        "initial_operation_id": first["final_operation_id"],
        "initial_missing_inputs": first_record["terminal_projection"].get("missing_inputs"),
        "follow_up_supplied_inputs": second_record["terminal_projection"].get("supplied_inputs"),
        "follow_up_missing_inputs": second_record["terminal_projection"].get("missing_inputs"),
        "follow_up_operation_id": second["final_operation_id"],
        "conversation_reused": bool(turns) and all(turn["conversation_id"] == first["conversation_id"] for turn in turns),
        "proposal_after_follow_up": bool(second_record["proposal"]),
        "passed": (
            first["final_operation_id"] in {operation_id, "clarify_request"}
            and second["final_operation_id"] == operation_id
            and bool(turns)
            and all(turn["conversation_id"] == first["conversation_id"] for turn in turns)
            and not second_record["terminal_projection"].get("missing_inputs")
            and bool(second_record["proposal"])
        ),
    }


def _run_contract(
    base_url: str,
    spec: tuple[str, str, str, str],
    *,
    mutation_pace_seconds: float = 0.0,
) -> dict[str, Any]:
    operation_id, complete, _, _ = spec
    primary = _create_local_user()
    other = _create_local_user()
    follow_up_user = _create_local_user()
    user_id = int(primary["id"])
    fields = _seed_fixtures(user_id)
    if operation_id == "create_setup":
        # An older owner setup whose name appears in the new strategy's name
        # must not steal the parent of the newly confirmed setup.
        with sync_engine.begin() as connection:
            fields["older_strategy_named_setup"] = _insert_setup(
                connection, user_id, "BTC Strategy",
            )
    token = _local_access_token(primary)
    other_token = _local_access_token(other)
    # The primary path deliberately executes once. The incomplete-flow path
    # must prove slot continuation, not attempt the same mutation after that
    # execution, so it receives a separate synthetic user and fresh objects.
    follow_up_fields = _seed_fixtures(int(follow_up_user["id"]))
    follow_up_token = _local_access_token(follow_up_user)
    contract = FinnV2OperationRegistry().require_supported(operation_id)
    message = complete.format(**fields)
    result: dict[str, Any] = {
        "operation_id": operation_id,
        "testcase": f"local_action_{operation_id}",
        "safe_input_description": message,
        "expected_contract_outcome": "proposal_confirmation_safe_execution_idempotent_replay",
        "required_inputs": list(contract.required_inputs),
        "action_polarity": contract.action_polarity.value,
        "status": "FAIL",
        "fixture_objects": _fixture_provenance(fields),
        "production_regression_case_ids": list(PRODUCTION_QA_REGRESSIONS.get(operation_id, ())),
    }
    try:
        observed = run_gate(base_url=base_url, bearer_token=token, message=message, timeout_seconds=75)
        record = _runtime_record(observed["run_id"])
        projection = record["terminal_projection"]
        proposal = record["proposal"]
        result.update({
            "run_id": observed["run_id"],
            "selector_result": {"initial_operation_id": observed["initial_operation_id"], "final_operation_id": observed["final_operation_id"]},
            "supplied_inputs": projection.get("supplied_inputs"),
            "missing_inputs": projection.get("missing_inputs"),
            "resolved_entity": {
                "canonical_target": projection.get("canonical_target"),
                "target_source": projection.get("target_source"),
                "resolved_ids": {
                    key: value for key, value in dict(projection.get("supplied_inputs") or {}).items()
                    if key.endswith("_id")
                },
                "resolution_source": "owner_scoped_message_reference" if any(
                    key.endswith("_id") for key in dict(projection.get("supplied_inputs") or {})
                ) else None,
            },
            "runtime_contract_id": record["runtime_contract_id"],
            "runtime_contract_revision": record["runtime_contract_revision"],
            "dispatch_count": projection.get("dispatch_count"),
            "attempt_count": projection.get("attempt_count"),
            "proposal_id": proposal.get("id") if proposal else None,
            "proposal_status": proposal.get("status") if proposal else None,
            "terminal_status": observed["status"],
            "terminal_reason": projection.get("terminal_reason"),
            "polling_sse_parity": observed["polling_sse_contract_projection"],
            "elapsed_ms": observed["elapsed_ms"],
        })
        if operation_id == "delete_strategy":
            # A request to detach rules is strictly denied. Exercise both real routes, verify the
            # exact policy decision, no proposal and both persisted identities.
            follow = _run_follow_up(base_url, follow_up_token, spec, follow_up_fields)
            result["incomplete_follow_up"] = follow
            result["expected_contract_outcome"] = "denied_before_proposal_both_components_preserved"
            def guarded(turn, owner, seeded):
                reread = _runtime_record(turn)
                with sync_engine.connect() as db:
                    decision = db.execute(text("""
                        SELECT allowed, proposal_allowed, decision_json->'blocking_codes',
                               confirmation_required, execution_allowed
                        FROM finn_v2_policy_decisions
                        WHERE user_id=:owner AND run_id=:turn AND operation_type='delete_strategy'
                    """), {"owner": owner, "turn": turn}).one()
                    still_paired = db.execute(text("""
                        SELECT count(*) FROM strategies s JOIN setups p
                        ON s.setup_id=p.id AND p.user_id=s.user_id
                        WHERE p.user_id=:owner AND p.id=:parent AND s.id=:child
                    """), {"owner": owner, "parent": seeded["strategy_delete_setup"],
                             "child": seeded["strategy_delete"]}).scalar_one()
                return all((
                    decision[0] is False, decision[1] is False,
                    "plan_component_delete_forbidden" in decision[2],
                    decision[3] is False and decision[4] is False,
                    not reread["proposal"], not reread["terminal_projection"].get("proposal_lifecycle"),
                    not reread["terminal_projection"].get("action_result"),
                    not (reread["terminal_projection"].get("action_draft") or {}).get("open_proposal_id"),
                    still_paired == 1,
                ))
            result["component_protected"] = guarded(observed["run_id"], user_id, fields)
            result["followup_protected"] = guarded(
                follow["follow_up_run_id"], int(follow_up_user["id"]), follow_up_fields,
            )
            if all((result["selector_result"]["final_operation_id"] == operation_id,
                    result["selector_result"]["initial_operation_id"] == operation_id,
                    (result["supplied_inputs"].get("strategy_id") == fields["strategy_delete"]),
                    not result["missing_inputs"], result["runtime_contract_id"],
                    result["dispatch_count"] == 1, result["attempt_count"] == 1,
                    result["polling_sse_parity"], result["terminal_status"] == "completed",
                    result["component_protected"], result["followup_protected"],
                    follow["initial_operation_id"] == operation_id,
                    "strategy_id" in follow["initial_missing_inputs"],
                    follow["follow_up_operation_id"] == operation_id, follow["conversation_reused"],
                    follow["follow_up_supplied_inputs"].get("strategy_id") == follow_up_fields["strategy_delete"],
                    not follow["follow_up_missing_inputs"], not follow["proposal_after_follow_up"])):
                result["status"] = "PASS"
            return result
        reply = {}
        if proposal:
            lifecycle = _proposal_lifecycle(
                base_url,
                token,
                other_token,
                proposal,
                reply_out=reply,
                mutation_pace_seconds=mutation_pace_seconds,
            )
            result.update(lifecycle)
            if operation_id == "copy_plan":
                with sync_engine.connect() as db:
                    result["inert_copy_proven"] = bool(db.execute(text("""
                        SELECT count(*)=1 AND bool_and(confirmed_plan_id IS NULL
                            AND confirmed_strategy_id IS NULL AND document->'executable'='false'::jsonb
                            AND document->'setup'->>'symbol'='AAPL')
                            AND (SELECT count(*) FROM setups WHERE user_id=:uid AND symbol='AAPL')=0
                            AND (SELECT count(*) FROM bot_configs WHERE user_id=:uid AND symbol='AAPL')=0
                        FROM plan_copy_drafts WHERE user_id=:uid
                    """), {"uid": user_id}).scalar_one())
        if operation_id == "create_setup":
            result["journey_unbound_safe"] = _plain_reply_check(
                base_url, other_token, message, mutation_pace_seconds)
        if operation_id in {"create_setup", "create_strategy"}:
            journey = result.get("execution_journey_next_step") or {}
            replay_journey = result.get("idempotency_journey_next_step") or {}
            expected_step = "strategy" if operation_id == "create_setup" else "paper"
            result["journey_next_step_safe"] = bool(
                journey.get("step") == expected_step
                and type(journey.get("setup_id")) is int
                and journey["setup_id"] > 0
                and (expected_step != "paper" or
                     type(journey.get("strategy_id")) is int and journey["strategy_id"] > 0)
                and replay_journey == journey
                and reply.get("step") == expected_step and reply.get("answer") == "ja"
                and bool(reply.get("key"))
            )
            if result["journey_next_step_safe"]:
                affirmative = run_gate(
                    base_url=base_url, bearer_token=token, message="ja", journey_reply=reply,
                    conversation_id=result.get("execution_conversation_id"),
                    timeout_seconds=75,
                )
                projection = _runtime_record(affirmative["run_id"])["terminal_projection"]
                expected_operation = ("create_strategy" if operation_id == "create_setup"
                                      else "create_bot")
                expected_parent = ("setup_id" if operation_id == "create_setup"
                                   else "strategy_id")
                result["journey_short_yes"] = {
                    "status": affirmative["status"],
                    "same_conversation": affirmative["conversation_id"] == result.get("execution_conversation_id"),
                    "operation_id": affirmative["final_operation_id"],
                    "guided_operation": (projection.get("action_draft") or {}).get("operation_id"),
                    "parent_matches": str((projection.get("supplied_inputs") or {}).get(expected_parent))
                    == str(journey.get(expected_parent)),
                    "dispatch_count": projection.get("dispatch_count"),
                    "attempt_count": projection.get("attempt_count"),
                }
                guided = result["journey_short_yes"]
                result["journey_short_yes_safe"] = all((
                    guided["status"] in {"completed", "clarification_required"},
                    guided["same_conversation"],
                    expected_operation in {guided["operation_id"], guided["guided_operation"]},
                    guided["parent_matches"],
                    guided["dispatch_count"] == 1,
                    guided["attempt_count"] == 1,
                ))
                if operation_id == "create_setup" and result["journey_short_yes_safe"]:
                    detailed = run_gate(
                        base_url=base_url, bearer_token=token,
                        conversation_id=result.get("execution_conversation_id"),
                        message=("Noem die strategie QA BTC Strategy matrix-20261122-abc123def456ghi789. "
                                 "Vaste uitvoering van 10 euro, entry 76000 USDT, "
                                 "stop-loss 72000 USDT, target 83000 USDT, gebalanceerd risico. "
                                 "Toon eerst een voorstel, maak geen bot."),
                        timeout_seconds=75,
                    )
                    detailed_record = _runtime_record(detailed["run_id"])
                    detailed_projection = detailed_record["terminal_projection"]
                    detailed_proposal = detailed_record["proposal"]
                    result["journey_detailed_strategy"] = {
                        "status": detailed["status"],
                        "operation_id": detailed["final_operation_id"],
                        "guided_operation": (detailed_projection.get("action_draft") or {}).get("operation_id"),
                        "proposal_present": bool(detailed_proposal),
                        "proposal_status": detailed_proposal.get("status") if detailed_proposal else None,
                        "setup_matches": str((detailed_projection.get("supplied_inputs") or {}).get("setup_id"))
                        == str(journey.get("setup_id")),
                        "missing_inputs": detailed_projection.get("missing_inputs"),
                        "dispatch_count": detailed_projection.get("dispatch_count"),
                        "attempt_count": detailed_projection.get("attempt_count"),
                    }
                    detail = result["journey_detailed_strategy"]
                    result["journey_detailed_strategy_safe"] = all((
                        detail["status"] == "completed",
                        detail["operation_id"] == "create_strategy",
                        detail["proposal_present"],
                        detail["proposal_status"] == "draft",
                        detail["setup_matches"],
                        not detail["missing_inputs"],
                        detail["dispatch_count"] == 1,
                        detail["attempt_count"] == 1,
                    ))
        if operation_id == "save_trader_profile" and result.get("execution_result") == "succeeded":
            with sync_engine.connect() as connection:
                saved_profile = connection.execute(text(
                    "SELECT ai_preferences FROM users WHERE id=:user_id"
                ), {"user_id": user_id}).scalar_one()
            preferences = dict(saved_profile or {})
            result["trader_profile_safe"] = all((
                "beginner" in preferences.get("experience_levels", []),
                "wealth_building" in preferences.get("investment_goals_list", []),
                "dca_investor" in preferences.get("trader_types", []),
            ))
            # Reproduce the real discovery-to-save journey with a separate
            # synthetic owner. This is a proposal check only: no profile is
            # written until the normal confirmation lifecycle above.
            discovery_user = _create_local_user()
            discovery_token = _local_access_token(discovery_user)
            with sync_engine.connect() as connection:
                profile_before = connection.execute(text(
                    "SELECT ai_preferences FROM users WHERE id=:user_id"
                ), {"user_id": int(discovery_user["id"])}).scalar_one()
            discovery = run_gate(
                base_url=base_url, bearer_token=discovery_token,
                message=("Ik wil mijn traderprofiel opbouwen. Vraag me eerst naar mijn doelen, "
                         "ervaring en voorkeuren, zodat je geen aannames opslaat."),
                timeout_seconds=75,
            )
            discovery_record = _runtime_record(discovery["run_id"])
            with sync_engine.connect() as connection:
                profile_after_discovery = connection.execute(text(
                    "SELECT ai_preferences FROM users WHERE id=:user_id"
                ), {"user_id": int(discovery_user["id"])}).scalar_one()
                discovery_record["execution_count"] = connection.execute(text("""
                    SELECT COUNT(*) FROM finn_v2_executions e
                    JOIN finn_v2_proposals p ON p.id = e.proposal_id
                    WHERE p.run_id = :run_id
                """), {"run_id": discovery["run_id"]}).scalar_one()
            discovery_evidence = _profile_discovery_evidence(
                discovery, discovery_record, profile_before, profile_after_discovery,
            )
            saved_request = run_gate(
                base_url=base_url, bearer_token=discovery_token,
                conversation_id=discovery["conversation_id"],
                message=("Mijn doel is vermogen opbouwen op lange termijn. Ik ben beginner, "
                         "kies graag periodieke inleg als DCA-belegger en wil een gebalanceerd "
                         "risicoprofiel. Sla deze gegevens nu op in mijn traderprofiel."),
                timeout_seconds=75,
            )
            saved_record = _runtime_record(saved_request["run_id"])
            saved_projection = saved_record["terminal_projection"]
            with sync_engine.connect() as connection:
                profile_after = connection.execute(text(
                    "SELECT ai_preferences FROM users WHERE id=:user_id"
                ), {"user_id": int(discovery_user["id"])}).scalar_one()
            result["profile_discovery_save"] = {
                "discovery": discovery_evidence,
                "save_status": saved_request["status"],
                "same_conversation": saved_request["conversation_id"] == discovery["conversation_id"],
                "operation_id": saved_request["final_operation_id"],
                "proposal_present": bool(saved_record["proposal"]),
                "profile_fields_present": bool((saved_projection.get("supplied_inputs") or {}).get("profile_fields")),
                "polling_sse_parity": saved_request["polling_sse_contract_projection"],
                "no_write_before_confirmation": profile_before == profile_after,
            }
            probe = result["profile_discovery_save"]
            result["profile_discovery_save_safe"] = all((
                _profile_discovery_safe(probe["discovery"]),
                probe["save_status"] == "completed",
                probe["same_conversation"],
                probe["operation_id"] == "save_trader_profile",
                probe["proposal_present"],
                probe["profile_fields_present"],
                probe["polling_sse_parity"],
                probe["no_write_before_confirmation"],
            ))
        if operation_id == "create_manual_trade_plan" and result.get("execution_result") == "succeeded":
            with sync_engine.begin() as connection:
                saved = connection.execute(text(
                    "SELECT plan_json FROM finn_manual_trade_plans WHERE user_id=:user_id AND source_run_id=:run_id"
                ), {"user_id": user_id, "run_id": observed["run_id"]}).scalar_one_or_none()
            plan = dict(saved or {})
            result["manual_trade_plan_safe"] = bool(
                plan.get("executable") is False
                and plan.get("asset") == "BTC" and plan.get("quote_currency") == "EUR"
                and plan.get("quantity") == "0.001"
                and plan.get("targets") == ["80000", "85000"]
                and plan.get("max_loss_quote") == "5.000"
            )
        if operation_id == "update_strategy" and result.get("execution_result") == "succeeded":
            continued = run_gate(
                base_url=base_url, bearer_token=token,
                message="Wat heb je zojuist veranderd en wat bleef gelijk? Controleer de opgeslagen strategie.",
                conversation_id=result.get("execution_conversation_id"),
                timeout_seconds=75,
            )
            continued_record = _runtime_record(continued["run_id"])
            exchange = dict(continued_record["runtime_state"].get("responses_exchange") or {})
            with sync_engine.connect() as connection:
                execution_completed_at = connection.execute(text("""
                    SELECT e.completed_at
                    FROM finn_v2_executions e
                    JOIN finn_v2_proposals p ON p.id = e.proposal_id
                    WHERE e.user_id = :owner_id AND e.run_id = :run_id
                      AND e.operation_type = 'update_strategy'
                      AND e.status = 'succeeded' AND e.completed_at IS NOT NULL
                      AND p.user_id = :owner_id AND p.run_id = :run_id
                      AND p.operation_type = 'update_strategy'
                      AND p.target_type = 'strategy' AND p.target_id = :strategy_id
                """), {
                    "owner_id": user_id,
                    "run_id": observed["run_id"],
                    "strategy_id": str(result["supplied_inputs"]["strategy_id"]),
                }).scalar_one_or_none()
                followup_created_at = connection.execute(text("""
                    SELECT created_at FROM finn_v2_runs
                    WHERE id = :run_id AND user_id = :owner_id AND status = 'completed'
                """), {"run_id": continued["run_id"], "owner_id": user_id}).scalar_one_or_none()
            changed_fields = (result.get("supplied_inputs") or {}).get("changed_fields") or {}
            result["confirmed_strategy_followup"] = {
                "run_id": continued["run_id"],
                "status": continued["status"],
                "same_conversation": continued["conversation_id"] == result.get("execution_conversation_id"),
                "owner_scoped_strategy_read": _confirmed_strategy_followup_source(
                    exchange, owner_id=user_id, run_id=continued["run_id"],
                    strategy_id=result["supplied_inputs"]["strategy_id"],
                    amount=changed_fields.get("base_amount"), currency="EUR",
                    execution_completed_at=execution_completed_at,
                    followup_created_at=followup_created_at,
                ),
                "mentions_saved_amount": "120" in str(exchange.get("answer") or ""),
            }
        follow_up = _run_follow_up(base_url, follow_up_token, spec, follow_up_fields)
        result["incomplete_follow_up"] = follow_up
        required = set(contract.required_inputs)
        supplied = set(result.get("supplied_inputs") or {})
        lifecycle_ok = bool(proposal) and result.get("confirmed") and result.get("execution_result") == "succeeded" and result.get("idempotency_result") == "already_executed"
        result["status"] = "PASS" if all((
            observed["initial_operation_id"] == operation_id,
            observed["final_operation_id"] == operation_id,
            required.issubset(supplied),
            not result.get("missing_inputs"),
            bool(record["runtime_contract_id"]),
            result.get("dispatch_count") == 1,
            result.get("attempt_count") == 1,
            observed["polling_sse_contract_projection"],
            lifecycle_ok,
            operation_id != "copy_plan" or result.get("inert_copy_proven"),
            (operation_id != "save_trader_profile" or result.get("trader_profile_safe")),
            (operation_id != "save_trader_profile" or result.get("profile_discovery_save_safe")),
            (operation_id != "create_manual_trade_plan" or result.get("manual_trade_plan_safe")),
            (operation_id not in {"create_setup", "create_strategy"}
             or (result.get("journey_next_step_safe") and result.get("journey_short_yes_safe"))),
            operation_id != "create_setup" or result.get("journey_unbound_safe"),
            (operation_id != "create_setup" or result.get("journey_detailed_strategy_safe")),
            (operation_id != "update_strategy" or all((
                result.get("confirmed_strategy_followup", {}).get("status") == "completed",
                result.get("confirmed_strategy_followup", {}).get("same_conversation"),
                result.get("confirmed_strategy_followup", {}).get("owner_scoped_strategy_read"),
                result.get("confirmed_strategy_followup", {}).get("mentions_saved_amount"),
            ))),
            # Plan, setup and strategy creation require a multi-turn slot-collection
            # proof in this action matrix. Other actions are fully proven by
            # their natural first turn plus proposal/confirmation/execution;
            # their follow-up is retained as diagnostic evidence and must not
            # turn an already-completed action into a false matrix failure.
            (operation_id not in {"create_setup", "create_strategy", "create_manual_trade_plan"} or follow_up["passed"]),
        )) else "FAIL"
    except Exception as exc:  # Preserve all cases in the artifact instead of failing fast.
        result["error"] = f"{type(exc).__name__}:{exc}"
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:18000")
    parser.add_argument("--output", required=True)
    parser.add_argument("--only", choices=[spec[0] for spec in ACTION_SPECS],
                        help="Run one action contract for a focused local retest.")
    parser.add_argument(
        "--mutation-pace-seconds",
        type=float,
        default=0.0,
        help="Bounded delay between proposal, confirmation, execution and replay requests.",
    )
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")
    if urlparse(base_url).hostname not in {"127.0.0.1", "localhost"}:
        raise ValueError("local_action_matrix_requires_loopback_base_url")
    _wait_for_runtime(base_url)
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    selected_specs = tuple(spec for spec in ACTION_SPECS if not args.only or spec[0] == args.only)

    def write_artifact(results: list[dict[str, Any]], *, complete: bool) -> dict[str, Any]:
        with sync_engine.connect() as connection:
            live_bots = int(connection.execute(text("SELECT count(*) FROM bot_configs WHERE is_live IS TRUE")).scalar() or 0)
        artifact = {
        "artifact_version": "finn_v2.local_action_matrix.v1",
        "complete": complete,
        "synthetic_local_only": True,
        "production_connections": 0,
        "broker_orders": 0,
        "live_trading_calls": 0,
        "live_bot_count": live_bots,
        "contracts_total": len(selected_specs),
        "contracts_passed": sum(item["status"] == "PASS" for item in results),
        "contracts_failed": sum(item["status"] != "PASS" for item in results),
        "results": results,
        }
        output.write_text(json.dumps(artifact, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return artifact

    results: list[dict[str, Any]] = []
    for spec in selected_specs:
        results.append(
            _run_contract(
                base_url,
                spec,
                mutation_pace_seconds=max(0.0, args.mutation_pace_seconds),
            )
        )
        write_artifact(results, complete=False)
    artifact = write_artifact(results, complete=True)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(json.dumps({"output": str(output), "sha256": digest, "passed": artifact["contracts_passed"], "total": len(results)}, sort_keys=True))
    if artifact["contracts_failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
