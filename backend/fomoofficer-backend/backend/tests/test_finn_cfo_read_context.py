import asyncio
from contextlib import asynccontextmanager
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_verified_setup_reference import continued_setup_pair
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor, FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


def previous(pair="BTC/EUR", status="completed"):
    return {"owner_user_id": 7, "terminal_status": status,
            "read_focus_is_immediate": True,
            "user_message": f"Wat betekent mijn {pair}-positie voor mijn plan? Lees alleen.",
            "tool_trace": [{"result": {"results": [{
                "scope": "read_asset_scores", "status": "completed", "data": {"pair": pair},
            }]}}]}


@pytest.mark.parametrize("pair", ["BTC/EUR", "BTC/USDT", "SOL/EUR", "AAPL/USD"])
@pytest.mark.parametrize("status", ["completed", "clarification_required"])
def test_short_setup_read_retains_only_immediate_owner_read_instrument(pair, status):
    assert continued_setup_pair("je opgeslagen setup", previous(pair, status), owner_id=7) == pair


@pytest.mark.parametrize("change", ["foreign", "failed", "no_read", "wrong_pair", "unrelated"])
def test_short_setup_read_never_inherits_unverified_or_unrelated_subject(change):
    prior = previous()
    if change == "foreign": prior["owner_user_id"] = 8
    if change == "failed": prior["terminal_status"] = "unavailable"
    if change == "no_read": prior["tool_trace"] = []
    if change == "wrong_pair": prior["tool_trace"][0]["result"]["results"][0]["data"]["pair"] = "BTC/USDT"
    if change == "unrelated": prior["user_message"] = "Wat is RSI?"
    assert continued_setup_pair("je opgeslagen setup", prior, owner_id=7) is None


@pytest.mark.parametrize("message", ["alle setups", "mijn ETH-plan", "koop nu BTC", "je opgeslagen setup; koop BTC", "niet je opgeslagen setup"])
def test_new_or_action_question_does_not_inherit_prior_market(message):
    assert continued_setup_pair(message, previous(), owner_id=7) is None


def test_stale_success_cursor_after_another_turn_cannot_supply_pair_focus():
    prior = {**previous(), "read_focus_is_immediate": False}
    assert continued_setup_pair("je opgeslagen setup", prior, owner_id=7) is None


def test_immediate_read_turn_uses_creation_order_not_late_updates_or_other_owners():
    from datetime import datetime
    from sqlalchemy import create_engine, text, DateTime, Integer
    from sqlalchemy.orm import Session
    from backend.infrastructure.models import FinnV2Run, FinnV2RuntimeContract
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository

    engine = create_engine("sqlite://")
    # SQLite exercises the real ORM query. No external DB or all-product
    # schema is needed; JSONB storage columns use SQLite JSON for this test.
    with engine.begin() as conn:
        for model in (FinnV2Run, FinnV2RuntimeContract):
            columns = []
            for col in model.__table__.columns:
                kind = ("DATETIME" if isinstance(col.type, DateTime) else
                        "INTEGER" if isinstance(col.type, Integer) else
                        "JSON" if "JSON" in str(col.type).upper() else "TEXT")
                columns.append(f'"{col.name}" {kind}' + (" PRIMARY KEY" if col.primary_key else ""))
            conn.execute(text(f'CREATE TABLE {model.__tablename__} ({", ".join(columns)})'))
    at = lambda hour: datetime(2026, 12, 18, hour)
    with Session(engine) as db:
        for run_id, owner, conv, created, updated in (
            ("run-a", 7, "chat", 10, 20),  # Old successful cursor, updated last.
            ("run-b", 7, "chat", 11, 11),
            ("run-c", 7, "chat", 11, 11),  # Equal-created tie is deterministic.
            ("run-current", 7, "chat", 12, 12),
            ("run-future", 7, "chat", 13, 13),
            ("run-foreign", 8, "chat", 11, 21),
            ("run-other-chat", 7, "elsewhere", 11, 22),
        ):
            db.add(FinnV2Run(id=run_id, user_id=owner, conversation_id=conv,
                            created_at=at(created), updated_at=at(updated)))
            db.add(FinnV2RuntimeContract(contract_id="contract-"+run_id, run_id=run_id,
                user_id=owner, conversation_id=conv, contract_version=1, revision=0,
                state_json={}, created_at=at(created), updated_at=at(updated)))
        db.commit()
        class AsyncBridge:
            async def execute(self, query): return db.execute(query)
        repo = FinnV2RuntimeContractRepository(AsyncBridge())
        revised = asyncio.run(repo.get_latest_for_conversation(
            user_id=7, conversation_id="chat", exclude_run_id="run-current"))
        assert revised.run_id == "run-a"
        preceding = asyncio.run(repo.get_preceding_read_turn(user_id=7, conversation_id="chat",
            before_created_at=at(12), before_run_id="run-current"))
        assert preceding.run_id == "run-c"


def test_resumed_setup_read_rereads_exact_pair_and_offers_only_matching_choices():
    # Bounded legacy repair still has its deterministic pair/choice contract.
    calls = []
    async def reads(call):
        calls.append(call)
        return {"status": "completed", "results": [{"scope": "read_saved_setup_inventory", "status": "completed", "data": {
            "asset_filter": "BTC", "quote_currency_filter": "EUR", "complete": True,
            "setups": [{"setup_id": 11, "name": "Rustig EUR plan", "symbol": "BTC", "quote_currency": "EUR"},
                       {"setup_id": 12, "name": "Actief EUR plan", "symbol": "BTC", "quote_currency": "EUR"}],
        }}]}
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7, run_id="pair-reload", model_led_coach=True)
    front.reads = reads
    result = asyncio.run(front.run(force_read_repair=True, message="je opgeslagen setup", instructions="", conversation_context={},
                                   verified_asset="BTC", previous_response=previous(),
                                   workspace_hints={"page": "/asset", "quote_currency": "USDT"}))
    assert calls[0].inputs == {"asset": "BTC", "quote_currency": "EUR"}
    verified = asyncio.run(FinnResponsesAnswerVerifier().verify(message="je opgeslagen setup", result=result.response, locale="nl"))
    assert verified.status == "completed"
    assert "BTC/EUR" in verified.text and "Welke setup" in verified.text
    assert "Rustig EUR plan" in verified.text and "Actief EUR plan" in verified.text
    assert "USDT" not in verified.text
    bad = replace(result.response, tool_trace=({"result": {"results": [{"scope": "read_saved_setup_inventory", "status": "completed", "data": {
        "asset_filter": "BTC", "quote_currency_filter": "EUR", "complete": True,
        "setups": [{"name": "Verkeerd paar", "symbol": "BTC", "quote_currency": "USDT"}],
    }}]}},))
    assert asyncio.run(FinnResponsesAnswerVerifier().verify(message="je opgeslagen setup", result=bad, locale="nl")).status == "unavailable"


def test_native_resumed_setup_main_read_keeps_exact_owner_pair_not_page_quote():
    rows = [{"scope": "read_saved_setup_inventory", "status": "completed",
             "data": {"asset_filter": "BTC", "quote_currency_filter": "EUR", "complete": True,
                      "setups": [{"setup_id": 11, "name": "Rustig EUR plan", "symbol": "BTC",
                                  "quote_currency": "EUR"},
                                 {"setup_id": 12, "name": "Actief EUR plan", "symbol": "BTC",
                                  "quote_currency": "EUR"}]}}]
    fake = FakeResponses(
        response("read", calls=(tool_call("inventory", "get_saved_setup_inventory",
                                      {"asset": "BTC", "quote_currency": "EUR"}),)),
        response("answer", text="Er zijn twee BTC/EUR-plannen; kies welk je bedoelt."),
    )
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
                                   user_id=7, run_id="pair-reload-native", model_led_coach=True)
    calls = []
    async def reads(call):
        calls.append(call)
        return {"status": "completed", "results": rows}
    front.reads = reads
    result = asyncio.run(front.run(message="je opgeslagen setup", instructions="",
                                   conversation_context={}, verified_asset="BTC",
                                   previous_response=previous(),
                                   workspace_hints={"page": "/asset", "quote_currency": "USDT"}))
    assert fake.requests[0]["tool_choice"] == "auto"
    assert len(calls) == 1
    assert {key: value for key, value in calls[0].inputs.items()
            if not key.startswith("_native_")} == {"asset": "BTC", "quote_currency": "EUR"}
    assert calls[0].inputs["_native_read_selected_asset"] == "BTC"
    assert result.response.tool_trace[0]["result"]["results"] == rows
    assert result.response.text == "Er zijn twee BTC/EUR-plannen; kies welk je bedoelt."
    assert result.model_owned_read_admission is not None
    assert result.proposal_analysis is None


@pytest.mark.parametrize("symbol,quote", [("BTC", "EUR"), ("SOL", "USDT"), ("AAPL", "USD")])
def test_inventory_exact_quote_filter_never_returns_other_markets(symbol, quote):
    service = FinnV2ToolExecutionService(session=object())
    wrong_quote = "USDT" if quote != "USDT" else "EUR"
    venue = "NYSE" if symbol == "AAPL" else "BINANCE"
    service.resolver.setups.get_user_setups = AsyncMock(return_value=[
        {"id": 11, "user_id": 7, "name": "Right", "symbol": symbol,
         "market_id": 111, "market_asset_symbol": symbol, "quote_currency": quote,
         "venue": venue, "market_active": True},
        {"id": 12, "user_id": 7, "name": "Wrong", "symbol": symbol,
         "market_id": 112, "market_asset_symbol": symbol, "quote_currency": wrong_quote,
         "venue": venue, "market_active": True},
    ])
    service.resolver.strategies.query_strategies = AsyncMock(return_value=[])
    service.resolver.bots.get_bot_configs = AsyncMock(return_value=[])
    result = asyncio.run(service._dispatch_tool(tool_name="read_saved_setup_inventory", user_id=7,
        selector={"asset": symbol, "quote_currency": quote}, run=SimpleNamespace(), shared_state={}))
    assert [row["name"] for row in result["data"].setups] == ["Right"]
    assert result["data"].quote_currency_filter == quote


@pytest.mark.parametrize("owner_bot", [True, False])
def test_open_bot_reference_is_owner_verified_before_becoming_read_subject(monkeypatch, owner_bot):
    # Bounded legacy repair: foreign page bot IDs never become source authority.
    bot = {"id": 304, "symbol": "BTC", "is_live": False}
    class Resolver:
        def __init__(self, _session):
            self.bots = SimpleNamespace(get_bot_config=AsyncMock(return_value=bot if owner_bot else None),
                                       get_bot_configs=AsyncMock(return_value=[]))
        _message_mentions_name = staticmethod(lambda message, name: False)
    @asynccontextmanager
    async def factory(): yield object()
    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7, run_id="page-bot", model_led_coach=True)
    front.reads = SimpleNamespace(session_factory=factory)
    front._run = AsyncMock(return_value=FinnResponsesFrontDoorResult(FinnResponsesResult(text="bot 304", response_id="bound", tool_trace=()), None))
    result = asyncio.run(front.run(force_read_repair=True, message="Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.",
        instructions="", conversation_context={}, verified_asset="BTC", workspace_hints={"page": "/bot", "bot_id": 304}))
    if owner_bot:
        question = front._run.call_args.kwargs["message"]
        assert "bot #304" in question and "BTC" in question and "Paper" in question
        assert result.response.verification_message == question
    else:
        front._run.assert_not_called()
        assert result.response.tool_trace[0]["name"] == "ask_for_clarification"
        verified = asyncio.run(FinnResponsesAnswerVerifier().verify(
            message="Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.",
            result=result.response, locale="nl"))
        assert verified.status == "clarification_required"
        assert "Welke bot bedoel je?" in verified.text


def test_selected_bot_decision_is_read_before_newer_other_bot_and_verified(monkeypatch):
    # This bounded legacy repair must not prefer the newer sibling decision.
    bot = {"id": 304, "symbol": "BTC", "is_live": False}
    class Resolver:
        def __init__(self, _session):
            self.bots = SimpleNamespace(get_bot_config=AsyncMock(return_value=bot),
                                       get_bot_configs=AsyncMock(return_value=[bot]))
        _message_mentions_name = staticmethod(lambda message, name: False)
    @asynccontextmanager
    async def factory(): yield object()
    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    calls = []
    class Reads:
        session_factory = staticmethod(factory)
        async def __call__(self, call):
            calls.append(call)
            rows = [{"bot_id": 129, "symbol": "BTC", "action": "hold", "is_live": False,
                     "decision_at": "2026-12-18T09:30:00+00:00", "decision_reason": "Wrong newer decision"},
                    {"bot_id": 304, "symbol": "BTC", "action": "hold", "is_live": False,
                     "decision_at": "2026-12-18T07:30:00+00:00", "decision_reason": "Selected saved reason"}]
            if call.inputs.get("bot_id"):
                rows = [row for row in rows if row["bot_id"] == call.inputs["bot_id"]]
            return {"status": "completed", "results": [{"scope": scope, "status": "completed",
                "data": {"latest_bot_decisions": rows} if scope == "read_review_history" else
                        {"setups": [], "complete": True} if scope == "read_saved_setup_inventory" else {}}
                for scope in call.read_tools]}
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7, run_id="owner-bot-history", model_led_coach=True)
    front.reads = Reads()
    result = asyncio.run(front.run(force_read_repair=True, message="Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.",
        instructions="", conversation_context={}, verified_asset="BTC", workspace_hints={"page": "/bot", "bot_id": 304}))
    history = [call for call in calls if "read_review_history" in call.read_tools]
    assert history and all(call.inputs.get("bot_id") == 304 for call in history)
    assert "Selected saved reason" in result.response.text
    assert "Wrong newer decision" not in result.response.text
    checked = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=result.response.verification_message, result=result.response, locale="nl"))
    assert checked.status == "completed", (checked.reason, checked.rejection_details)
    wrong = replace(result.response, text="Bot 129 koos voor wachten. Wrong newer decision.")
    assert asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=result.response.verification_message, result=wrong, locale="nl")).status == "unavailable"


def test_native_main_selected_bot_keeps_owner_history_rows_distinct():
    decisions = [
        {"bot_id": 129, "symbol": "BTC", "action": "hold", "is_live": False,
         "decision_reason": "Wrong newer decision"},
        {"bot_id": 304, "symbol": "BTC", "action": "hold", "is_live": False,
         "decision_reason": "Selected saved reason"},
    ]
    rows = [{"scope": "read_review_history", "status": "completed",
             "data": {"latest_bot_decisions": decisions}}]
    fake = FakeResponses(
        response("read", calls=(tool_call("history", "get_decision_history",
                                      {"asset": "BTC"}),)),
        response("answer", text="Bot 304 wachtte: Selected saved reason."),
    )
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
                                   user_id=7, run_id="owner-bot-history-native", model_led_coach=True)
    calls = []
    async def reads(call):
        calls.append(call)
        return {"status": "completed", "results": rows}
    front.reads = reads
    result = asyncio.run(front.run(message="Wat was het besluit van bot 304? Lees alleen.",
                                   instructions="", conversation_context={}, verified_asset="BTC"))
    assert fake.requests[0]["tool_choice"] == "auto"
    assert len(calls) == 1 and calls[0].name == "get_decision_history"
    # The registered owner history source is a collection. It does not
    # silently filter to the selected bot or prefer the newer sibling.
    assert calls[0].inputs.get("bot_id") is None
    assert {row["bot_id"] for row in rows[0]["data"]["latest_bot_decisions"]} == {129, 304}
    assert result.response.tool_trace[0]["result"]["results"] == rows
    assert result.response.text == "Bot 304 wachtte: Selected saved reason."
    assert "Wrong newer decision" not in result.response.text
    assert result.model_owned_read_admission is not None
    assert result.proposal_analysis is None

    wrong = FakeResponses(
        response("read", calls=(tool_call("history", "get_decision_history",
                                      {"asset": "BTC"}),)),
        response("answer", text="Bot 129 wachtte: Wrong newer decision."),
    )
    wrong_front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=wrong), session=object(), user_id=7,
        run_id="owner-bot-history-native-wrong", model_led_coach=True,
    )
    wrong_front.reads = reads
    wrong_result = asyncio.run(wrong_front.run(
        message="Wat was het besluit van bot 304? Lees alleen.", instructions="",
        conversation_context={}, verified_asset="BTC"))
    assert wrong_result.response.text == "Bot 129 wachtte: Wrong newer decision."
    assert wrong_result.model_owned_read_admission is not None
    # This scripted Main choice is a content-quality negative, not a
    # server-certified fact or a different owner/source DTO.


def test_failed_continuation_inventory_does_not_read_another_market():
    # Bounded legacy repair under a synthetic owner-source outage.
    calls = []
    async def reads(call):
        calls.append(call)
        raise TimeoutError("synthetic read outage")
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7, run_id="pair-outage", model_led_coach=True)
    front.reads = reads
    result = asyncio.run(front.run(force_read_repair=True, message="je opgeslagen setup", instructions="", conversation_context={},
                                   verified_asset="BTC", previous_response=previous()))
    assert len(calls) == 1 and calls[0].inputs["quote_currency"] == "EUR"
    checked = asyncio.run(FinnResponsesAnswerVerifier().verify(message="je opgeslagen setup", result=result.response, locale="nl"))
    assert checked.status == "unavailable" and "BTC/EUR" in checked.text
    assert checked.reason == "owner_setup_inventory_unavailable"
