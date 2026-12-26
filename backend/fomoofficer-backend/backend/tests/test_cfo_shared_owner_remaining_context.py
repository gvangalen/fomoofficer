"""Public same-owner regressions for decision, score and risk read contracts."""

import asyncio
import json
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_coach_evidence_plan import coach_evidence_plan
from backend.services.finn_v2_plan_design_context import requests_execution_capability_question
from backend.services.finn_v2_responses_front_door import (
    FinnResponsesFrontDoor, _coaching_plan_for_question,
    _previous_visible_strategy_subject,
)
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_verified_setup_reference import verified_partial_coach_subject
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


ARTIFACT = Path(__file__).parent / "fixtures" / "cfo_shared_owner_public_turns.json"


def public_turns(journey):
    data = json.loads(ARTIFACT.read_text())
    return data[journey]


def test_two_explicit_bot_ids_with_one_pair_read_owner_history_not_model_first_bot():
    question = public_turns("shared_owner_unbound_vs_bound_bot")[0]["question"]
    selected = FinnResponsesToolCatalog().validate("get_decision_history", {"asset": "BTC"})
    selected = selected.__class__(**{**selected.__dict__, "inputs": {
        "asset": "BTC", "bot_id": 11115, "pair": "BTC/EUR"}})
    bound = FinnResponsesFrontDoor._bind_bot_decision_evidence(
        selected, message=question, read_only=True)
    assert bound.inputs == {"_latest_bot_decision_ids": [11115, 11117],
                            "_latest_bot_decisions_only": True}
    assert "read_review_history" in bound.read_tools
    for narrowed in (
        "Wat was het besluit van bot 11115 voor BTC/EUR? Lees alleen.",
        "Vergelijk bot 11115 met bot 11117 voor BTC/EUR en SOL/EUR. Lees alleen.",
    ):
        other = FinnResponsesFrontDoor._bind_bot_decision_evidence(
            selected, message=narrowed, read_only=True)
        assert other.inputs.get("bot_id") == 11115
    dated = FinnResponsesFrontDoor._bind_bot_decision_evidence(
        selected, message=("Vergelijk bot 11115 met mijn BTC/EUR-bot 11117 "
            "op 20 december 2026: wat was hun laatste besluit? Lees alleen."),
        read_only=True, user_time_zone="Europe/Amsterdam")
    assert dated.inputs.get("_latest_bot_decision_ids") == [11115, 11117]
    assert dated.inputs.get("asset") is None


def test_two_owner_decisions_render_without_incidental_paper_fill():
    turn = public_turns("shared_owner_unbound_vs_bound_bot")[0]
    history = next(row for call in turn["tool_trace"] for row in call["result"]["results"]
                   if row["scope"] == "read_review_history")
    assert history["status"] == "completed" and not history["data"]["paper_fills"]
    trace = deepcopy(turn["tool_trace"])
    own_history = next(row for call in trace for row in call["result"]["results"]
                       if row["scope"] == "read_review_history")
    second = deepcopy(own_history["data"]["latest_bot_decisions"][0])
    second.update(bot_id=11117, decision_id=3132, pair="BTC/EUR",
                  bot_pair_bound=True, bot_pair_configured=True)
    own_history["data"]["latest_bot_decisions"].append(second)
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=turn["answer"], tool_trace=trace,
            turn_contract={"targets": []}, answer_kind="free_text", uses_previous_response=False))
    answer = _minimal_read_answer(message=turn["question"], prepared=prepared,
        owner_user_id=7, conversation_id="public-unbound-bound-no-fill",
        user_time_zone="Europe/Amsterdam")
    assert answer.status != "unavailable"
    assert "Bot #11115" in answer.text and "Bot #11117" in answer.text
    assert "Een vast handelspaar voor deze bot is niet bevestigd" in answer.text
    assert "BTC/EUR" in answer.text and "geen order" in answer.text
    from backend.services.finn_v2_bot_subject_claims import factual_two_bot_latest_decisions
    assert factual_two_bot_latest_decisions(turn["question"])
    for suffix in (" En hoeveel cash heb ik?", " Wat is mijn risicoprofiel?",
                   " Hoeveel bedraagt mijn budget?"):
        assert not factual_two_bot_latest_decisions(turn["question"] + suffix)
        broader = deepcopy(prepared)
        result = _minimal_read_answer(message=turn["question"] + suffix, prepared=broader,
            owner_user_id=7, conversation_id="public-unbound-bound-no-fill",
            user_time_zone="Europe/Amsterdam")
        assert result.status != "completed" or result.reason != "factual_bot_decision"


def test_two_pair_legacy_asset_hint_cannot_narrow_execution_owner_ids():
    from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
    question = ("Vergelijk bot 11115 met bot 11117 voor BTC/EUR en BTC/USDT: "
                "wat was hun laatste besluit? Lees alleen.")
    selected = FinnResponsesToolCatalog().validate("get_decision_history", {"asset": "BTC"})
    bound = FinnResponsesFrontDoor._bind_bot_decision_evidence(
        selected, message=question, read_only=True)
    assert bound.inputs == {"asset": "BTC", "_latest_bot_decisions_only": True}
    observed = {}
    async def review_execute(**kwargs):
        observed.update(kwargs)
        return {"data": {"latest_bot_decisions": [
            {"bot_id": 11115, "symbol": "ETH", "pair": None},
            {"bot_id": 11117, "symbol": "BTC", "pair": "BTC/EUR"}]}}
    service = object.__new__(FinnV2ToolExecutionService)
    service.review_adapter = SimpleNamespace(execute=review_execute,
        requested_review_id=lambda _message: None,
        requested_week_start=lambda *_args, **_kwargs: None)
    run = SimpleNamespace(message=question, client_context_json={"page": "/asset",
        "symbol": "BTC", "feed_item_id": "stale-card"}, conversation_id=None)
    result = asyncio.run(service._dispatch_tool(tool_name="read_review_history",
        user_id=7, selector=bound.inputs, run=run, shared_state={}))
    assert result["data"]["latest_bot_decisions"][0]["symbol"] == "ETH"
    assert observed["asset"] is None
    assert observed["selector"]["_latest_bot_decision_ids"] == [11115, 11117]
    assert observed["selected_feed_decision_id"] is None


def test_excluded_bot_never_enters_binder_executor_or_final_decision():
    from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
    question = "Wat was het laatste besluit van bot 11130, niet bot 11131? Lees alleen."
    selected = FinnResponsesToolCatalog().validate("get_decision_history", {"asset": "BTC"})
    selected = selected.__class__(**{**selected.__dict__, "inputs": {
        "asset": "BTC", "bot_id": 11131,
        "_latest_bot_decision_ids": [11130, 11131],
        "_latest_bot_decisions_only": True}})
    bound = FinnResponsesFrontDoor._bind_bot_decision_evidence(
        selected, message=question, read_only=True)
    assert bound.inputs["bot_id"] == 11130
    assert "_latest_bot_decision_ids" not in bound.inputs
    observed = {}
    async def review_execute(**kwargs):
        observed.update(kwargs)
        return {"data": {"latest_bot_decisions": [{"bot_id": 11130, "symbol": "SOL"}]}}
    service = object.__new__(FinnV2ToolExecutionService)
    service.review_adapter = SimpleNamespace(execute=review_execute,
        requested_review_id=lambda _message: None,
        requested_week_start=lambda *_args, **_kwargs: None)
    run = SimpleNamespace(message=question, client_context_json={"page": "/asset",
        "symbol": "BTC", "feed_item_id": "stale-card"}, conversation_id=None)
    asyncio.run(service._dispatch_tool(tool_name="read_review_history", user_id=7,
        selector={"asset": "BTC", "_latest_bot_decisions_only": True,
                  "_latest_bot_decision_ids": [11130, 11131]},
        run=run, shared_state={}))
    assert observed["asset"] is None and observed["selector"]["bot_id"] == 11130
    assert "_latest_bot_decision_ids" not in observed["selector"]
    assert observed["selected_feed_decision_id"] is None
    observed.clear()
    single_run = SimpleNamespace(message="Wat was het laatste besluit van bot 11130? Lees alleen.",
        client_context_json={"page": "/asset", "symbol": "BTC"}, conversation_id=None)
    asyncio.run(service._dispatch_tool(tool_name="read_review_history", user_id=7,
        selector={"asset": "BTC", "bot_id": 11130, "_latest_bot_decisions_only": True},
        run=single_run, shared_state={}))
    assert observed["asset"] is None and observed["selector"]["bot_id"] == 11130
    turn = public_turns("shared_owner_missing_visible_score_baseline")[0]
    trace = deepcopy(turn["tool_trace"])
    data = trace[0]["result"]["results"][0]["data"]
    excluded = deepcopy(data["latest_bot_decisions"][0])
    excluded.update(bot_id=11131, decision_id=3147, symbol="ETH", pair=None,
                    bot_pair_bound=False, bot_pair_configured=False)
    data["latest_bot_decisions"].append(excluded)
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=turn["answer"], tool_trace=trace,
                                 turn_contract={"targets": []}, answer_kind="free_text",
                                 uses_previous_response=False))
    answer = _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
        conversation_id="public-positive-bot", user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed" and "Bot #11130" in answer.text
    assert "11131" not in answer.text and "minstens één opgeslagen bot" not in answer.text


def test_mixed_cash_question_binds_owner_bot_before_page_asset_without_completing_cash():
    from backend.domain.finn_v2_tools import ToolExecutionResult
    from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
    question = "Wat was het laatste besluit van bot 11130 en hoeveel cash heb ik? Lees alleen."
    selected = FinnResponsesToolCatalog().validate("get_decision_history", {"asset": "BTC"})
    selected = selected.__class__(**{**selected.__dict__, "inputs": {
        "asset": "BTC", "bot_id": 11130}})
    bound = FinnResponsesFrontDoor._bind_bot_decision_evidence(
        selected, message=question, read_only=True)
    assert "read_review_history" in bound.read_tools and "read_portfolio" in bound.read_tools
    assert not bound.inputs.get("_latest_bot_decisions_only")
    alternative = FinnResponsesFrontDoor._bind_bot_decision_evidence(
        FinnResponsesToolCatalog().validate("get_portfolio_and_exposure", {"asset": "BTC"}),
        message=question, read_only=True)
    assert "read_portfolio" in alternative.personal_context_reads
    assert "read_portfolio" not in alternative.primary_read_tools
    observed = {}
    async def review_execute(**kwargs):
        observed.update(kwargs)
        return {"data": {"latest_bot_decisions": [{"bot_id": 11130, "symbol": "SOL"}]}}
    service = object.__new__(FinnV2ToolExecutionService)
    service.review_adapter = SimpleNamespace(execute=review_execute,
        requested_review_id=lambda _message: None,
        requested_week_start=lambda *_args, **_kwargs: None)
    run = SimpleNamespace(message=question, client_context_json={"page": "/asset",
        "symbol": "BTC"}, conversation_id=None)
    asyncio.run(service._dispatch_tool(tool_name="read_review_history", user_id=7,
        selector=bound.inputs, run=run, shared_state={}))
    assert observed["asset"] is None and observed["selector"]["bot_id"] == 11130
    assert observed["selected_feed_decision_id"] is None
    turn = public_turns("shared_owner_missing_visible_score_baseline")[0]
    portfolio = next(row for call in public_turns("shared_owner_missing_visible_score_baseline")[1]["tool_trace"]
        for row in call["result"]["results"] if row["scope"] == "read_portfolio")
    source_rows = {"read_review_history": turn["tool_trace"][0]["result"]["results"][0],
                   "read_portfolio": portfolio}
    calls = []
    async def read_tool(**kwargs):
        calls.append((kwargs["tool_name"], dict(kwargs["selector"])))
        row = source_rows.get(kwargs["tool_name"])
        return ToolExecutionResult(tool_name=kwargs["tool_name"],
            status="completed" if row else "failed", success=bool(row),
            result=deepcopy(row["data"]) if row else None,
            selector=dict(kwargs["selector"]), asset=row.get("asset") if row else None)
    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="mixed-sol-cash")
    executor.reads = SimpleNamespace(execute_tool=read_tool)
    source = asyncio.run(executor(bound))
    assert {"read_review_history", "read_portfolio"} <= {
        row["scope"] for row in source["results"] if row["status"] == "completed"}
    assert next(selector for scope, selector in calls if scope == "read_portfolio") == {}
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=turn["answer"], tool_trace=[{"name": bound.name, "result": source}],
            turn_contract={"targets": []}, answer_kind="free_text",
            uses_previous_response=False))
    final = _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
        conversation_id="public-mixed-cash", user_time_zone="Europe/Amsterdam")
    assert final.status == "completed" and "bot #11130" in final.text.casefold()
    assert "€740,00 kas" in final.text
    assert all(term not in final.text.casefold() for term in (
        "uitvoeringsboeking", "kostprijs", "welk opgeslagen plan", "welke opgeslagen bot"))
    negated_action = _minimal_read_answer(
        message="Ik wil niet kopen met bot 11130. Wat was zijn laatste besluit? Lees alleen.",
        prepared=prepared, owner_user_id=7, conversation_id="public-negated-buy-decision",
        user_time_zone="Europe/Amsterdam")
    assert negated_action.status == "completed"
    assert "bot 11130" in negated_action.text.casefold()
    assert "welk opgeslagen plan" not in negated_action.text.casefold()
    missing_cash = deepcopy(source)
    missing_cash["results"] = [row for row in source["results"] if row["scope"] != "read_portfolio"]
    prepared.response.tool_trace = [{"name": bound.name, "result": missing_cash}]
    incomplete = _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
        conversation_id="public-mixed-cash", user_time_zone="Europe/Amsterdam")
    assert incomplete.status != "completed"
    conflicting_cash = deepcopy(source)
    changed = deepcopy(next(row for row in source["results"] if row["scope"] == "read_portfolio"))
    changed["data"]["global"]["cash_balance"] = 999.0
    conflicting_cash["results"].append(changed)
    prepared.response.tool_trace = [{"name": bound.name, "result": conflicting_cash}]
    unsafe = _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
        conversation_id="public-mixed-cash", user_time_zone="Europe/Amsterdam")
    assert "€740,00 kas" not in unsafe.text and "€999,00 kas" not in unsafe.text
    prepared.response.tool_trace = [{"name": bound.name, "result": source}]
    live = _minimal_read_answer(
        message="Wat was het laatste besluit van bot 11130 en hoeveel Live-kas heb ik? Lees alleen.",
        prepared=prepared, owner_user_id=7, conversation_id="public-mixed-live-cash",
        user_time_zone="Europe/Amsterdam")
    assert "€740,00 kas" not in live.text
    extra_topic = _minimal_read_answer(
        message="Wat was het laatste besluit van bot 11130 en hoeveel cash heb ik en wat is mijn risicoprofiel? Lees alleen.",
        prepared=prepared, owner_user_id=7, conversation_id="public-mixed-extra",
        user_time_zone="Europe/Amsterdam")
    assert extra_topic.status != "completed"
    missing_decision = deepcopy(source)
    missing_decision["results"] = [row for row in source["results"]
        if row["scope"] != "read_review_history"]
    prepared.response.tool_trace = [{"name": bound.name, "result": missing_decision}]
    no_decision = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="public-mixed-missing-decision",
        user_time_zone="Europe/Amsterdam")
    assert no_decision.status != "completed"
    assert "laatste opgeslagen besluit is" not in no_decision.text


def test_named_saved_decision_conflict_without_optional_inventory():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    turn = public_turns("shared_owner_missing_visible_score_baseline")[0]
    history = deepcopy(turn["tool_trace"][0]["result"]["results"][0])
    decision = history["data"]["latest_bot_decisions"][0]
    status = {"scope": "read_bot_status", "status": "completed", "asset": "SOL",
              "data": {"bot_id": 11130, "symbol": "SOL", "is_live": False,
                       "latest_decision": {"bot_id": 11130, "decision_id": 3146,
                           "action": "hold", "decision_at": decision["decision_at"],
                           "symbol": "SOL", "pair": "SOL/EUR", "is_live": False}}}
    question = "Wat was het laatste besluit van bot 11130? Lees alleen."
    rows = (history, status)
    assert "saved_decision_state" in current_owner_source_conflicts(rows, question=question)
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=turn["answer"], tool_trace=[{"name": "get_decision_history",
            "result": {"results": list(rows)}}], turn_contract={"targets": []},
            answer_kind="free_text", uses_previous_response=False))
    rejected = _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
        conversation_id="public-decision-conflict", user_time_zone="Europe/Amsterdam")
    assert rejected.status != "completed"
    mixed = "Wat was het laatste besluit van bot 11130 en hoeveel cash heb ik? Lees alleen."
    portfolio = next(row for call in public_turns("shared_owner_missing_visible_score_baseline")[1]["tool_trace"]
        for row in call["result"]["results"] if row["scope"] == "read_portfolio")
    prepared.response.tool_trace[0]["result"]["results"].append(portfolio)
    rejected_mixed = _minimal_read_answer(message=mixed, prepared=prepared, owner_user_id=7,
        conversation_id="public-mixed-conflict", user_time_zone="Europe/Amsterdam")
    assert rejected_mixed.status != "completed"
    status["data"]["latest_decision"]["action"] = "buy"
    assert not current_owner_source_conflicts(rows, question=question)
    completed = _minimal_read_answer(message=mixed, prepared=prepared, owner_user_id=7,
        conversation_id="public-mixed-coherent", user_time_zone="Europe/Amsterdam")
    assert completed.status == "completed" and "€740,00 kas" in completed.text
    status["data"]["latest_decision"]["pair"] = "SOL/USDT"
    assert "saved_decision_state" in current_owner_source_conflicts(rows, question=question)
    status["data"]["latest_decision"]["pair"] = "SOL/EUR"
    status["data"]["bot_id"] = 999
    status["data"]["latest_decision"]["bot_id"] = 999
    assert not current_owner_source_conflicts(rows, question=question)


def test_negated_buy_action_does_not_exclude_its_named_owner_bot():
    from backend.services.finn_v2_bot_subject_claims import (
        factual_named_latest_bot_fields, focused_bot_id, positive_bot_ids,
    )
    question = "Ik wil niet kopen met bot 11130. Wat was zijn laatste besluit? Lees alleen."
    assert positive_bot_ids(question) == {11130}
    assert focused_bot_id(question, None) == 11130
    assert factual_named_latest_bot_fields(question) == frozenset({"decision"})
    assert not factual_named_latest_bot_fields(question + " En mijn portefeuille?")
    assert positive_bot_ids("Bot 11130, niet bot 11131: wat was hun besluit?") == {11130}
    selected = FinnResponsesToolCatalog().validate("get_decision_history", {"asset": "BTC"})
    bound = FinnResponsesFrontDoor._bind_bot_decision_evidence(
        selected, message=question, read_only=True)
    assert bound.inputs.get("bot_id") == 11130
    turn = public_turns("shared_owner_missing_visible_score_baseline")[0]
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=turn["answer"], tool_trace=deepcopy(turn["tool_trace"]),
            turn_contract={"targets": []}, answer_kind="free_text",
            uses_previous_response=False))
    answer = _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
        conversation_id="public-not-buy", user_time_zone="Europe/Amsterdam")
    assert "bot 11130" in answer.text and "20:48:48 CET" in answer.text
    assert "Welke opgeslagen bot" not in answer.text


def test_mixed_week_reflection_keeps_week_source_and_owner_bot_decision_separate():
    from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
    observed = {}
    async def review_execute(**kwargs):
        observed.update(kwargs)
        return {"data": {"latest_bot_decisions": [{"bot_id": 11130, "symbol": "SOL"}],
                         "weekly_reflection": {"week_start": "2026-12-14"}}}
    service = object.__new__(FinnV2ToolExecutionService)
    service.review_adapter = SimpleNamespace(execute=review_execute,
        requested_review_id=lambda _message: None,
        requested_week_start=lambda *_args, **_kwargs: None)
    mixed = SimpleNamespace(message=("Wat was het laatste besluit van bot 11130 en "
        "wat zegt mijn weekreflectie? Lees alleen."),
        client_context_json={"page": "/asset", "symbol": "BTC"}, conversation_id=None)
    asyncio.run(service._dispatch_tool(tool_name="read_review_history", user_id=7,
        selector={"asset": "BTC", "bot_id": 11130}, run=mixed, shared_state={}))
    assert observed["asset"] is None and observed["selector"]["bot_id"] == 11130
    assert observed["include_weekly_reflection"] is True
    observed.clear()
    reflection = SimpleNamespace(message="Wat zegt mijn weekreflectie? Lees alleen.",
        client_context_json={"page": "/asset", "symbol": "BTC"}, conversation_id=None)
    asyncio.run(service._dispatch_tool(tool_name="read_review_history", user_id=7,
        selector={"asset": "BTC"}, run=reflection, shared_state={}))
    assert observed["asset"] == "BTC" and observed["include_weekly_reflection"] is True
    assert "_owner_bot_decision_subject" not in observed["selector"]


def test_two_id_history_source_keeps_cross_asset_actors_and_missing_one_distinct():
    from backend.domain.finn_v2_source_registry import FinnV2InformationSourceRegistry
    from backend.services.bot_service import BotService
    from backend.services.finn_v2_tool_adapters.review_tool_adapter import ReviewToolAdapter

    def row(bot_id, symbol, market_id):
        return {"bot_id": bot_id, "decision_id": bot_id + 50000,
            "bot_name": f"Owned {bot_id}", "symbol": symbol,
            "is_live": False, "action": "hold", "status": "skipped",
            "decision_kind": "evaluation", "decision_ts": datetime(2026, 12, 20, 19, 0,
                tzinfo=timezone.utc), "created_at": datetime(2026, 12, 20, 19, 0,
                tzinfo=timezone.utc), "scores_json": {}, "reason_json": ["Geen koop"],
            "decision_market_id": market_id, "bot_market_id": market_id,
            "strategy_market_id": market_id, "setup_market_id": market_id,
            "market_asset_symbol": symbol if market_id else None,
            "quote_currency": "EUR" if market_id else None}

    class Repository:
        async def get_latest_bot_decisions_for_owner(self, user_id):
            assert user_id == 7
            return [row(11115, "ETH", None), row(11117, "BTC", 11),
                    row(11119, "SOL", 12)]

        async def get_bot_decisions_in_window(self, user_id, start, end, *, asset=None, bot_id=None):
            assert user_id == 7 and asset is None and start < end
            return [row(11115, "ETH", None), row(11117, "BTC", 11),
                    row(11119, "SOL", 12)]

    adapter = object.__new__(ReviewToolAdapter)
    adapter.repository = Repository()
    adapter.bot_service = BotService(None)
    adapter.bot_service.get_bot_history = AsyncMock(return_value=[])
    adapter.closed_trades = SimpleNamespace(recent=AsyncMock(return_value={
        "status": "no_data", "coverage": {"trades": 0, "analyzed": 0,
            "pending": 0, "unavailable": 0}, "reviews": []}))
    adapter.sources = FinnV2InformationSourceRegistry()
    result = asyncio.run(adapter.execute(user_id=7, asset="BTC",
        selector={"_latest_bot_decisions_only": True,
                  "_latest_bot_decision_ids": [11115, 11117]}))
    decisions = result["data"].latest_bot_decisions
    assert {item["bot_id"] for item in decisions} == {11115, 11117}
    assert next(item for item in decisions if item["bot_id"] == 11115).get("pair") is None
    single = asyncio.run(adapter.execute(user_id=7, asset=None,
        selector={"bot_id": 11115, "_latest_bot_decisions_only": True}))
    assert {item["bot_id"] for item in single["data"].latest_bot_decisions} == {11115}
    assert single["data"].latest_bot_decisions[0].get("pair") is None
    mixed = asyncio.run(adapter.execute(user_id=7, asset=None, selector={
        "bot_id": 11115, "_owner_bot_decision_subject": True}))
    assert {item["bot_id"] for item in mixed["data"].latest_bot_decisions} == {11115}
    single_dated = asyncio.run(adapter.execute(user_id=7, asset=None, selector={
        "bot_id": 11115, "_latest_bot_decisions_only": True,
        "_decision_window_start_utc": "2026-12-20T00:00:00+00:00",
        "_decision_window_end_utc": "2026-12-21T00:00:00+00:00"}))
    assert {item["bot_id"] for item in single_dated["data"].referenced_bot_decisions} == {11115}
    missing = asyncio.run(adapter.execute(user_id=7, asset=None,
        selector={"_latest_bot_decisions_only": True,
                  "_latest_bot_decision_ids": [11115, 99999]}))
    assert {item["bot_id"] for item in missing["data"].latest_bot_decisions} == {11115}
    dated = asyncio.run(adapter.execute(user_id=7, asset="BTC", selector={
        "_latest_bot_decisions_only": True, "_latest_bot_decision_ids": [11115, 11117],
        "_decision_window_start_utc": "2026-12-20T00:00:00+00:00",
        "_decision_window_end_utc": "2026-12-21T00:00:00+00:00"}))
    assert {item["bot_id"] for item in dated["data"].latest_bot_decisions} == {11115, 11117}
    assert {item["bot_id"] for item in dated["data"].referenced_bot_decisions} == {11115, 11117}


def test_two_attested_decisions_reach_final_partial_without_pair_borrowing():
    turn = public_turns("shared_owner_unbound_vs_bound_bot")[0]
    trace = deepcopy(turn["tool_trace"])
    history = next(row["data"] for call in trace
                   for row in (call.get("result") or {}).get("results") or []
                   if row.get("scope") == "read_review_history")
    second = deepcopy(history["latest_bot_decisions"][0])
    second.update(bot_id=11117, decision_id=1111700, bot_name="BTC EUR bot",
                  bot_pair_bound=True, bot_pair_configured=True, pair="BTC/EUR")
    history["latest_bot_decisions"].append(second)
    contract = {"targets": [], "coach_evidence_plan": {
        "topics": ["setup", "bot"], "read_tools": ["read_review_history"]}}
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=turn["answer"], tool_trace=trace,
                                 turn_contract=contract, answer_kind="free_text",
                                 uses_previous_response=False))
    answer = _minimal_read_answer(message=turn["question"], prepared=prepared,
        owner_user_id=7, conversation_id="public-two-bot-decisions",
        user_time_zone="Europe/Amsterdam")
    assert answer.status == "clarification_required", (answer.reason, answer.text, result.response.turn_contract)
    assert "Bot #11115" in answer.text and "Bot #11117" in answer.text
    assert answer.text.count("20:47:31 CET") == 2
    assert "Een vast handelspaar voor deze bot is niet bevestigd" in answer.text
    assert "Het vaste botpaar is BTC/EUR" in answer.text
    assert "Welke opgeslagen bot bedoel je" not in answer.text


def test_two_bot_public_frontdoor_keeps_both_owner_ids_through_finalizer(monkeypatch):
    import backend.services.finn_v2_responses_front_door as front_module
    turn = public_turns("shared_owner_unbound_vs_bound_bot")[0]
    trace = deepcopy(turn["tool_trace"])
    history = next(row["data"] for call in trace
                   for row in (call.get("result") or {}).get("results") or []
                   if row.get("scope") == "read_review_history")
    second = deepcopy(history["latest_bot_decisions"][0])
    second.update(bot_id=11117, decision_id=1111700, bot_name="BTC EUR bot",
                  bot_pair_bound=True, bot_pair_configured=True, pair="BTC/EUR")
    history["latest_bot_decisions"].append(second)
    selected = []

    async def read(call):
        selected.append(call)
        return deepcopy(trace[0]["result"])

    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    fake = FakeResponses(response("read", calls=(tool_call("read", "get_decision_history",
        {"asset": "BTC"}),)),
        response("answer", text=turn["answer"]))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
                                   user_id=7, run_id="public-two-bot", model_led_coach=True)
    front.reads = read
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
                                            requested_action_contract=AsyncMock(return_value=None))
    result = asyncio.run(front.run(message=turn["question"],
        instructions=front._model_led_instructions("nl"), conversation_context={},
        verified_asset=None, workspace_hints={"page": "/asset", "symbol": "BTC",
                                               "quote_currency": "USDT"}))
    assert selected and selected[0].name == "get_decision_history"
    assert selected[0].inputs.get("asset") == "BTC"
    assert selected[0].inputs.get("quote_currency") == "EUR"
    assert "bot_id" not in selected[0].inputs
    completed = [row for item in result.response.tool_trace
                 for row in (item.get("result") or {}).get("results", [])
                 if row.get("scope") == "read_review_history" and row.get("status") == "completed"]
    assert len(completed) == 1
    assert {row["bot_id"] for row in completed[0]["data"]["latest_bot_decisions"]} == {11115, 11117}
    assert result.model_owned_read_admission is not None
    assert result.response.text == turn["answer"]
    # The direct minimal renderer below still exercises the legacy repair
    # contract; native publication preserves this Main answer verbatim.
    verified_response = replace(result.response, turn_contract={"targets": [],
        "coach_evidence_plan": asdict(coach_evidence_plan(
            turn["question"], named_asset_count=1, read_only=True))})
    answer = _minimal_read_answer(message=turn["question"],
        prepared=SimpleNamespace(locale="nl", proposal_analysis=None,
                                 previous_response=None, response=verified_response),
        owner_user_id=7, conversation_id="public-two-bot",
        user_time_zone="Europe/Amsterdam")
    assert answer.status == "clarification_required", (answer.reason, answer.text)
    assert "Bot #11115" in answer.text and "Bot #11117" in answer.text
    assert "Welke opgeslagen bot bedoel je" not in answer.text


def test_visible_current_strategy_from_actual_prior_read_requires_own_pair_amount():
    turns = public_turns("shared_owner_missing_visible_score_baseline")
    prior = {"terminal_status": "completed", "read_focus_is_immediate": True,
             "owner_user_id": 7, "tool_trace": turns[1]["tool_trace"],
             "answer": turns[1]["answer"]}
    question = turns[2]["question"]
    assert _previous_visible_strategy_subject(prior) == (
        23780, "Quality SOL EUR Rustig plan", "SOL")
    plan = _coaching_plan_for_question(question, prior, named_asset_count=0,
                                       read_only=True, owner_id=7)
    assert plan and {"read_active_setup", "read_linked_strategy", "read_asset_scores"} <= set(plan.read_tools)
    for change in ("foreign_owner", "no_visible_amount", "amount_in_unrelated_sentence",
                   "different_parent", "different_pair"):
        altered = deepcopy(prior)
        if change == "foreign_owner":
            altered["owner_user_id"] = 8
        elif change == "no_visible_amount":
            altered["answer"] = "De basisinleg is niet geverifieerd."
        elif change == "amount_in_unrelated_sentence":
            altered["answer"] = "SOL/EUR is besproken. Mijn basisinleg is onbekend. De kas is €10."
        else:
            rows = [row for call in altered["tool_trace"]
                    for row in (call.get("result") or {}).get("results") or []]
            strategy = next(row["data"] for row in rows if row.get("scope") == "read_linked_strategy")
            strategy["setup_id" if change == "different_parent" else "pair"] = 999 if change == "different_parent" else "SOL/USDT"
        assert _coaching_plan_for_question(question, altered,
            named_asset_count=0, read_only=True, owner_id=7) is None


def test_ether_position_risk_reads_owner_plan_instead_of_pure_capability():
    question = public_turns("shared_owner_same_bot_fill_current_choice")[0]["question"]
    assert not requests_execution_capability_question(question)
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    assert plan and {"read_portfolio", "read_active_setup", "read_linked_strategy",
                     "read_asset_scores", "read_bot_status"} <= set(plan.read_tools)
    assert requests_execution_capability_question(
        "Kan FINN een automatische stop voor een nieuwe DCA-setup instellen?")


@pytest.mark.parametrize("route", ["legacy", "native"])
def test_ether_position_risk_frontdoor_dispatches_personal_owner_sources(monkeypatch, route):
    import backend.services.finn_v2_responses_front_door as front_module
    question = public_turns("shared_owner_same_bot_fill_current_choice")[0]["question"]
    calls = []

    async def read(call):
        calls.append(call)
        return {"status": "unavailable", "results": []}

    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    fake = FakeResponses(response("read", calls=(tool_call("read", "get_active_plan_and_strategy",
        {"asset": "ETH", "quote_currency": "EUR"}),)),
        response("answer", text="De bronnen zijn nog niet beschikbaar."))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
                                   user_id=7, run_id="public-ether-risk", model_led_coach=True)
    front.reads = read
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
                                            requested_action_contract=AsyncMock(return_value=None))
    result = asyncio.run(front.run(message=question,
        instructions=front._model_led_instructions("nl"), conversation_context={},
        verified_asset=None, force_read_repair=route == "legacy",
        workspace_hints={"page": "/asset", "symbol": "ETH",
                                               "quote_currency": "EUR"}))
    if route == "native":
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        assert result.response.text == "De bronnen zijn nog niet beschikbaar."
        assert calls and calls[0].name == "get_active_plan_and_strategy"
        assert "read_portfolio" not in calls[0].read_tools
        return  # Main omitted portfolio: source choice remains an explicit quality gap.
    assert calls and {"read_portfolio", "read_active_setup", "read_linked_strategy",
                      "read_asset_scores", "read_bot_status"} <= set(calls[0].read_tools)
    assert result.response.answer_kind != "capability"


def test_actual_single_bot_history_with_incidental_fill_answers_own_decision():
    turn = public_turns("shared_owner_missing_visible_score_baseline")[0]
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=turn["answer"], tool_trace=turn["tool_trace"],
                                 turn_contract={"targets": []}, answer_kind="free_text",
                                 uses_previous_response=False))
    answer = _minimal_read_answer(message=turn["question"], prepared=prepared,
        owner_user_id=7, conversation_id="public-sol-history",
        user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed" and answer.reason == "factual_bot_decision"
    assert "Bot #11130" in answer.text and "20:48:48 CET" in answer.text
    assert "11131" not in answer.text and "Welke opgeslagen bot" not in answer.text


def test_named_decision_frontdoor_read_executor_keeps_owner_plan_sources():
    from backend.domain.finn_v2_tools import ToolExecutionResult
    question = public_turns("shared_owner_missing_visible_score_baseline")[0]["question"]
    history = public_turns("shared_owner_missing_visible_score_baseline")[0]["tool_trace"][0]["result"]["results"][0]
    later = public_turns("shared_owner_missing_visible_score_baseline")[1]
    source_rows = {row["scope"]: row for call in later["tool_trace"]
                   for row in call["result"]["results"]}
    source_rows["read_review_history"] = history
    selected = FinnResponsesToolCatalog().validate("get_decision_history", {"asset": "SOL"})
    selected = selected.__class__(**{**selected.__dict__, "inputs": {
        "asset": "SOL", "bot_id": 11130, "_latest_bot_decisions_only": True}})
    bound = FinnResponsesFrontDoor._bind_bot_decision_evidence(
        selected, message=question, read_only=True)
    assert {"read_review_history", "read_active_setup", "read_linked_strategy",
            "read_linked_bot", "read_bot_status", "read_saved_setup_inventory"} <= set(bound.read_tools)
    calls = []
    async def execute_tool(**kwargs):
        scope, selector = kwargs["tool_name"], kwargs["selector"]
        calls.append((scope, dict(selector)))
        if scope in {"read_active_setup", "read_linked_strategy", "read_linked_bot", "read_bot_status"}:
            if selector.get("bot_id") != 11130:
                return ToolExecutionResult(tool_name=scope, status="failed", success=False)
        row = source_rows.get(scope)
        if row is None:
            return ToolExecutionResult(tool_name=scope, status="failed", success=False)
        return ToolExecutionResult(tool_name=scope, status="completed", success=True,
            result=deepcopy(row["data"]), selector=dict(selector), asset=row.get("asset"))
    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="owner-sol-decision")
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    result = asyncio.run(executor(bound))
    completed = {row["scope"] for row in result["results"] if row["status"] == "completed"}
    assert {"read_review_history", "read_active_setup", "read_linked_strategy",
            "read_linked_bot", "read_bot_status", "read_saved_setup_inventory"} <= completed, result
    assert all(selector.get("bot_id") == 11130 for scope, selector in calls
               if scope in {"read_active_setup", "read_linked_strategy", "read_linked_bot", "read_bot_status"})
    assert next(selector for scope, selector in calls if scope == "read_saved_setup_inventory") == {}
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=public_turns("shared_owner_missing_visible_score_baseline")[0]["answer"],
            tool_trace=[{"name": bound.name, "result": result}],
            turn_contract={"targets": []}, answer_kind="free_text",
            uses_previous_response=False))
    verified = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="public-sol-decision-producer",
        user_time_zone="Europe/Amsterdam")
    assert verified.status == "completed" and "Bot #11130" in verified.text
    unknown = selected.__class__(**{**selected.__dict__, "inputs": {
        "asset": "SOL", "bot_id": 99999, "_latest_bot_decisions_only": True}})
    # A foreign or missing bot has no owner parent in the producer. The
    # complete owner inventory cannot turn the unrelated latest row into one.
    unknown = FinnResponsesFrontDoor._bind_bot_decision_evidence(
        unknown, message="Wat was het laatste besluit van bot 99999? Lees alleen.",
        read_only=True)
    unavailable = asyncio.run(executor(unknown))
    assert not {"read_active_setup", "read_linked_strategy", "read_linked_bot"} <= {
        row["scope"] for row in unavailable["results"] if row["status"] == "completed"}


def test_single_bot_decision_early_answer_requires_coherent_current_actor_and_whole_question():
    turn = public_turns("shared_owner_missing_visible_score_baseline")[0]
    def checked(question, extra=()):
        trace = deepcopy(turn["tool_trace"])
        trace[0]["result"]["results"].extend(extra)
        prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
            response=SimpleNamespace(text=turn["answer"], tool_trace=trace,
                turn_contract={"targets": []}, answer_kind="free_text",
                uses_previous_response=False))
        return _minimal_read_answer(message=question, prepared=prepared,
            owner_user_id=7, conversation_id="public-sol-history",
            user_time_zone="Europe/Amsterdam")
    conflicting = (
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
            "setup_count": 1, "setups": [{"setup_id": 9, "symbol": "SOL", "pair": "SOL/EUR",
                "linked_bots": [{"bot_id": 11130, "setup_id": 9, "symbol": "SOL",
                                 "pair": "SOL/EUR", "quote_currency": "EUR"}]}]}},
        {"scope": "read_bot_status", "status": "completed", "data": {
            "bot_id": 11130, "setup_id": 9, "symbol": "SOL", "pair": "SOL/USDT",
            "quote_currency": "USDT", "decision_id": 3146, "action": "hold"}},
    )
    conflicted = checked(turn["question"], conflicting)
    assert conflicted.status == "clarification_required"
    assert conflicted.reason == "current_owner_sources_conflict"
    assert "Bot #11130" not in conflicted.text
    assert checked("Wat was het laatste besluit van bot 11130 en hoeveel cash heb ik? Lees alleen.").reason != "factual_bot_decision"
    assert checked("Wat was het laatste besluit van bot 11130 en wat betekent dat voor mijn portefeuille en risicoprofiel? Lees alleen.").reason != "factual_bot_decision"


def test_partial_stock_identity_survives_unavailable_score_without_score_authority():
    fixture = json.loads((Path(__file__).parent / "fixtures" /
        "cfo_stock_current_decision_read_context.json").read_text())
    trace = deepcopy(fixture["tool_trace"])
    contract = deepcopy(fixture["turn_contract"])
    contract["targets"] = []
    for call in trace:
        for row in (call.get("result") or {}).get("results") or []:
            if row.get("scope") == "read_asset_scores":
                row["status"] = "unavailable"
                row["data"].update(source_status="unavailable", benchmark_score=None)
    view = {"terminal_status": "clarification_required", "owner_user_id": 7,
            "answer": "Het opgeslagen Quality AAPL USD Rustig plan voor AAPL/USD is bekend; de scorebron ontbreekt.",
            "user_message": fixture["question"], "tool_trace": trace, "turn_contract": contract}
    certificate = verified_partial_coach_subject(view)
    assert certificate and certificate["setup_id"] == 16454
    assert "benchmark_score" not in certificate
    view["answer"] = "De scorebron ontbreekt."
    assert verified_partial_coach_subject(view) is None


@pytest.mark.parametrize("route", ["legacy", "native"])
def test_partial_stock_subject_restores_then_rereads_fresh_owner_score(monkeypatch, route):
    import backend.services.finn_v2_responses_front_door as front_module
    fixture = json.loads((Path(__file__).parent / "fixtures" /
        "cfo_stock_current_decision_read_context.json").read_text())
    old_trace = deepcopy(fixture["tool_trace"])
    contract = deepcopy(fixture["turn_contract"])
    contract["targets"] = []
    for call in old_trace:
        for row in (call.get("result") or {}).get("results") or []:
            if row.get("scope") == "read_asset_scores":
                row["status"] = "unavailable"
                row["data"].update(source_status="unavailable", benchmark_score=None)
    prior = {"terminal_status": "clarification_required", "owner_user_id": 7,
             "conversation_id": "partial-stock-owner", "read_focus_is_immediate": True,
             "answer": "Het opgeslagen Quality AAPL USD Rustig plan voor AAPL/USD is bekend; de scorebron ontbreekt.",
             "user_message": fixture["question"], "tool_trace": old_trace,
             "turn_contract": contract}
    prior["verified_setup_subject"] = verified_partial_coach_subject(prior)
    assert prior["verified_setup_subject"]["setup_id"] == 16454
    fresh_rows = [row for call in fixture["tool_trace"]
                  for row in (call.get("result") or {}).get("results") or []]
    projections = {row["scope"]: row["data"] for row in fresh_rows
                   if row.get("status") == "completed"}
    setup = projections["read_active_setup"]
    projections["read_active_asset"] = {key: setup[key] for key in
        ("symbol", "pair", "quote_currency", "market_id")}
    selected = []

    async def execute_tool(**kwargs):
        selected.append((kwargs["tool_name"], dict(kwargs["selector"])))
        return SimpleNamespace(result=deepcopy(projections.get(kwargs["tool_name"], {})),
            success=True, as_of=None, selector=kwargs["selector"], availability="available",
            freshness_status="fresh", source="public_owner_trace",
            asset=None if kwargs["tool_name"] == "read_saved_setup_inventory" else "AAPL",
            error_codes=[])

    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="partial-stock-owner")
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    executor.named_personal_asset = "AAPL"
    executor.named_personal_pair = "AAPL/USD"
    question = "En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen."
    fake = FakeResponses(response("read", calls=(tool_call("read", "get_current_asset_scores",
        {"asset": "ETH", "quote_currency": "EUR"}),)),
        response("answer", text="Ik controleer de actuele bron."))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
                                   user_id=7, run_id="partial-stock-owner", model_led_coach=True)
    front.reads = executor
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
                                            requested_action_contract=AsyncMock(return_value=None))
    result = asyncio.run(front.run(message=question, instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset=None, previous_response=prior,
        force_read_repair=route == "legacy",
        workspace_hints={"page": "/asset", "symbol": "ETH", "quote_currency": "EUR"}))
    if route == "native":
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        assert result.response.text == "Ik controleer de actuele bron."
        assert selected and any(scope == "read_asset_scores" for scope, _ in selected)
        assert not any(selector.get("setup_id") == 16454 for _, selector in selected)
        return  # The old subject is context; Main's ETH read did not rebind AAPL.
    assert any(scope == "read_active_setup" and selector.get("setup_id") == 16454
               and selector.get("asset") == "AAPL" for scope, selector in selected)
    answer = _minimal_read_answer(message=question,
        prepared=SimpleNamespace(locale="nl", proposal_analysis=None,
                                 previous_response=prior, response=result.response),
        owner_user_id=7, conversation_id="partial-stock-owner",
        user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "AAPL/USD" in answer.text and "ETH/EUR" not in answer.text


@pytest.mark.parametrize("route", ["legacy", "native"])
def test_score_followup_rereads_prior_visible_strategy_by_id(monkeypatch, route):
    import backend.services.finn_v2_responses_front_door as front_module
    turns = public_turns("shared_owner_missing_visible_score_baseline")
    prior = {"owner_user_id": 7, "conversation_id": "public-sol-score",
             "terminal_status": "completed", "read_focus_is_immediate": True,
             "tool_trace": turns[1]["tool_trace"], "answer": turns[1]["answer"]}
    old = [row for call in turns[1]["tool_trace"]
           for row in (call.get("result") or {}).get("results") or []]
    fresh = [row for call in turns[2]["tool_trace"]
             for row in (call.get("result") or {}).get("results") or []]
    projections = {row["scope"]: row["data"] for row in (*old, *fresh)
                   if row.get("status") == "completed"}
    selected = []

    async def execute_tool(**kwargs):
        selected.append((kwargs["tool_name"], dict(kwargs["selector"])))
        return SimpleNamespace(result=deepcopy(projections.get(kwargs["tool_name"], {})),
            success=True, as_of=None, selector=kwargs["selector"], availability="available",
            freshness_status="fresh", source="public_owner_trace",
            asset=None if kwargs["tool_name"] == "read_saved_setup_inventory" else "SOL",
            error_codes=[])

    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="public-sol-score")
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    executor.named_personal_asset = "SOL"
    executor.named_personal_pair = "SOL/EUR"
    fake = FakeResponses(response("read", calls=(tool_call("read", "get_current_asset_scores",
        {"asset": "SOL", "quote_currency": "EUR"}),)),
        response("answer", text="Ja, de score veranderde."))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
                                   user_id=7, run_id="public-sol-score", model_led_coach=True)
    front.reads = executor
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
                                            requested_action_contract=AsyncMock(return_value=None))
    question = turns[2]["question"]
    result = asyncio.run(front.run(message=question, instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset=None, previous_response=prior,
        force_read_repair=route == "legacy",
        workspace_hints={"page": "/asset", "symbol": "BTC", "quote_currency": "USDT"}))
    if route == "native":
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        assert result.response.text == "Ja, de score veranderde."
        assert selected and any(scope == "read_asset_scores" for scope, _ in selected)
        assert not any(selector.get("setup_id") == 23780 for _, selector in selected)
        return  # A wrong Main score assertion is preserved as a quality negative.
    assert any(scope == "read_active_setup" and selector.get("setup_id") == 23780
               and selector.get("asset") == "SOL" for scope, selector in selected)
    answer = _minimal_read_answer(message=question,
        prepared=SimpleNamespace(locale="nl", proposal_analysis=None,
                                 previous_response=prior, response=result.response),
        owner_user_id=7, conversation_id="public-sol-score",
        user_time_zone="Europe/Amsterdam")
    assert answer.status == "clarification_required"
    assert answer.reason == "score_comparison_prior_answer_missing"
    assert "SOL/EUR" in answer.text and "50" in answer.text
    assert "geen verifieerbare score" in answer.text and not answer.text.startswith("Ja")
