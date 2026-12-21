"""Synthetic owner readbacks for the seven provider100 coaching gaps."""

import asyncio
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_coach_source_fallback import (
    coach_source_coverage_gap, render_coach_source_fallback,
)
from backend.services.finn_v2_coach_evidence_plan import coach_evidence_plan
from backend.services.finn_v2_guided_read_scope import known_read_facts, current_owner_source_conflicts
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_front_door import _coaching_plan_for_question
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_turn_contract import build_turn_contract
from backend.services.finn_v2_tool_adapters.bot_tool_adapter import BotToolAdapter
from backend.services.finn_v2_tool_adapters.review_tool_adapter import ReviewToolAdapter
from backend.domain.finn_v2_source_registry import FinnV2InformationSourceRegistry
from backend.services.bot_service import BotService


CASES = json.loads((Path(__file__).parent / "fixtures" /
    "cfo_provider100_risk_lineage_position_public_reads.json").read_text())


def rows(turn):
    return tuple(row for call in turn["tool_trace"] for row in call["result"]["results"])


def source_rows(turn, scope):
    return [row for row in rows(turn) if row.get("scope") == scope and row.get("status") == "completed"]


def answer(turn, *, draft=None):
    trace = tuple(turn["tool_trace"])
    contract = build_turn_contract(message=turn["question"], tool_trace=trace)
    plan = coach_evidence_plan(turn["question"], named_asset_count=1, read_only=True)
    if plan:
        contract["coach_evidence_plan"] = {
            "topics": plan.topics, "read_tools": plan.read_tools,
            "personal_plan_advice": plan.personal_plan_advice,
            "decision_required": plan.decision_required,
            "next_step_required": plan.next_step_required,
        }
    prepared = FinnResponsesFrontDoorResult(response=FinnResponsesResult(
        text=draft or turn["draft"], response_id="public-risk-lineage-position",
        tool_trace=trace, turn_contract=contract), proposal_analysis=None, locale="nl")
    return _minimal_read_answer(message=turn["question"], prepared=prepared,
        owner_user_id=7, conversation_id="public-risk-lineage-position",
        user_time_zone="Europe/Amsterdam")


def test_owned_bot_risk_is_published_separately_from_user_profile():
    bot = {"id": 81, "name": "Eigen Paper bot", "setup_id": 9,
        "strategy_id": 11, "symbol": "SOL", "quote_currency": "EUR",
        "is_live": False, "is_active": False, "mode": "manual",
        "risk_profile": "balanced"}
    adapter = BotToolAdapter()
    linked = asyncio.run(adapter.execute_linked_bot(bot=bot, resolution_source="owner_bot_id"))["data"]
    status = asyncio.run(adapter.execute_status(bot=bot))["data"]
    assert linked.risk_profile == status.risk_profile == "balanced"
    bot.pop("risk_profile")
    assert asyncio.run(adapter.execute_linked_bot(bot=bot,
        resolution_source="owner_bot_id"))["data"].risk_profile is None


def test_review_adapter_publishes_recorded_fk_without_backfilling_null():
    at = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)
    row = {"bot_id": 81, "decision_id": 301, "bot_name": "Eigen Paper bot",
        "symbol": "SOL", "is_live": False, "action": "hold", "status": "skipped",
        "decision_ts": at, "created_at": at, "scores_json": {}, "reason_json": [],
        "decision_market_id": 22, "bot_market_id": 22,
        "strategy_market_id": 22, "setup_market_id": 22,
        "market_asset_symbol": "SOL", "quote_currency": "EUR",
        "decision_setup_id": 9, "decision_strategy_id": 11}

    class Repo:
        async def get_latest_bot_decisions_for_owner(self, user_id):
            assert user_id == 7
            return [row]
        async def get_owner_paper_fills(self, user_id, **_kwargs):
            assert user_id == 7
            return []

    adapter = object.__new__(ReviewToolAdapter)
    adapter.repository = Repo()
    adapter.bot_service = BotService(None)
    adapter.bot_service.get_bot_history = AsyncMock(return_value=[])
    adapter.closed_trades = SimpleNamespace(recent=AsyncMock(return_value={
        "status": "no_data", "coverage": {"trades": 0, "analyzed": 0,
        "pending": 0, "unavailable": 0}, "reviews": []}))
    adapter.sources = FinnV2InformationSourceRegistry()
    read = asyncio.run(adapter.execute(user_id=7, asset="SOL"))["data"].latest_bot_decisions[0]
    assert (read["decision_id"], read["bot_id"], read["decision_setup_id"],
            read["decision_strategy_id"], read["decision_market_id"]) == (301, 81, 9, 11, 22)
    assert read["decision_at"].startswith("2026-12-20T10:00:00")
    row["decision_setup_id"] = None
    row["decision_strategy_id"] = None
    row["decision_market_id"] = None
    absent = asyncio.run(adapter.execute(user_id=7, asset="SOL"))["data"].latest_bot_decisions[0]
    assert absent["decision_setup_id"] is None
    assert absent["decision_strategy_id"] is None
    assert absent["decision_market_id"] is None


def test_bot_status_publishes_the_same_event_fk_without_current_bot_backfill():
    class Repo:
        async def get_latest_bot_decision(self, user_id, bot_id):
            assert (user_id, bot_id) == (7, 81)
            return {"id": 301, "bot_id": 81, "setup_id": 9,
                "strategy_id": 11, "market_id": 22, "action": "hold",
                "decision_kind": "assessment", "status": "skipped",
                "decision_ts": datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
                "scores_json": {}, "reason_json": []}

    bot = {"id": 81, "symbol": "SOL", "is_live": False, "is_active": False,
        "mode": "manual", "setup_id": 999, "strategy_id": 999,
        "market_id": 999, "risk_profile": "balanced"}
    adapter = BotToolAdapter()
    adapter.repository = Repo()
    adapter.bot_service = BotService(None)
    status = asyncio.run(adapter.execute_status(bot=bot, user_id=7))["data"]
    decision = status.latest_decision
    assert (decision["decision_id"], decision["decision_setup_id"],
            decision["decision_strategy_id"], decision["decision_market_id"]) == (301, 9, 11, 22)
    assert status.risk_profile == "balanced"


def test_cautious_style_why_requires_a_sourced_relation_and_bounds_bot_risk():
    turn = deepcopy(CASES["crypto_bot_first_turn"])
    evidence = rows(turn)
    topics = ("profile", "setup", "score", "bot")
    assert coach_source_coverage_gap(asset="SOL", topics=topics, evidence=evidence,
        question=turn["question"], answer=turn["draft"],
        user_time_zone="Europe/Amsterdam") == "personal_risk_reason_missing"
    rendered = render_coach_source_fallback(asset="SOL", topics=topics,
        evidence=evidence, question=turn["question"], user_time_zone="Europe/Amsterdam")
    assert rendered and "toetsen past bij je opgeslagen voorzichtige risicostijl" in rendered
    assert "gebalanceerd" not in rendered  # The old completed DTO omits bot risk.
    linked = source_rows(turn, "read_linked_bot")
    assert len(linked) == 1
    linked[0]["data"]["risk_profile"] = "balanced"
    source_rows(turn, "read_bot_status")[0]["data"]["risk_profile"] = "balanced"
    rendered = render_coach_source_fallback(asset="SOL", topics=topics,
        evidence=rows(turn), question=turn["question"], user_time_zone="Europe/Amsterdam")
    assert "risicoinstelling van deze bot is gebalanceerd" in rendered
    assert "andere instelling dan je voorzichtige gebruikersprofiel" in rendered
    assert "geschiktheid of veiligheid" in rendered
    paraphrase = "Hoe sluit dit advies aan bij mijn risicoprofiel?"
    paraphrased = render_coach_source_fallback(asset="SOL", topics=topics,
        evidence=rows(turn), question=paraphrase, user_time_zone="Europe/Amsterdam")
    assert paraphrased and "risicoinstelling van deze bot is gebalanceerd" in paraphrased
    false_bot_role = rendered.replace("risicoinstelling van deze bot is gebalanceerd",
                                      "risicoinstelling van deze bot is conservatief")
    assert coach_source_coverage_gap(asset="SOL", topics=topics, evidence=rows(turn),
        question=turn["question"], answer=false_bot_role,
        user_time_zone="Europe/Amsterdam") == "personal_risk_reason_missing"
    linked[0]["data"]["risk_profile"] = "unknown"
    assert "risicoinstelling van deze bot is gebalanceerd" not in (
        render_coach_source_fallback(asset="SOL", topics=topics, evidence=rows(turn),
            question=turn["question"], user_time_zone="Europe/Amsterdam") or "")


def test_personal_aapl_advice_requires_selected_existing_position_and_valuation_clock():
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    topics = ("setup", "bot", "score")
    assert coach_source_coverage_gap(asset="AAPL", topics=topics, evidence=rows(turn),
        question=turn["question"], answer=turn["draft"],
        user_time_zone="Europe/Amsterdam") == "personal_existing_position_missing"
    rendered = render_coach_source_fallback(asset="AAPL", topics=topics,
        evidence=rows(turn), question=turn["question"], user_time_zone="Europe/Amsterdam")
    assert rendered and "0,1 AAPL" in rendered and "€8,00" in rendered and "€10,00" in rendered
    assert "Waarderingsbronmoment" in rendered and "07:24:41 CET" in rendered
    assert "uitgevoerde order" in rendered
    assert coach_source_coverage_gap(asset="AAPL", topics=topics, evidence=rows(turn),
        question=turn["question"], answer=rendered,
        user_time_zone="Europe/Amsterdam") is None
    for wrong in (
            rendered.replace("€8,00 waard tegenover €10,00 kostprijs",
                "€10,00 waard tegenover €8,00 kostprijs"),
            rendered.replace("Waarderingsbronmoment voor deze positiewaarde: 2026-12-21 07:24:41 CET",
                "Waarderingsbronmoment voor deze positiewaarde: 2026-12-21 07:26:45 CET"),
            rendered.replace("Waarderingsbronmoment voor deze positiewaarde: 2026-12-21 07:24:41 CET",
                "Waarderingsbronmoment voor deze positiewaarde: 2026-12-21 08:24:41 CET"),
            rendered + "\nDezelfde Paper-positie is nu €10,00 waard tegenover €8,00 kostprijs.",
            rendered + "\nWaarderingsbronmoment voor deze positiewaarde: 2026-12-21 08:24:41 CET.",
    ):
        assert coach_source_coverage_gap(asset="AAPL", topics=topics, evidence=rows(turn),
            question=turn["question"], answer=wrong,
            user_time_zone="Europe/Amsterdam",
            strict_current_position_body=True) is not None
        corrected = answer(turn, draft=wrong)
        assert corrected.status == "completed" and "€8,00 waard tegenover €10,00 kostprijs" in corrected.text
        assert "Waarderingsbronmoment voor deze positiewaarde: 2026-12-21 07:24:41 CET" in corrected.text
    completed = answer(turn)
    assert completed.status == "completed", (completed.reason, completed.text)
    assert "0,1 AAPL" in completed.text and "€8,00" in completed.text


def test_personal_position_never_borrows_a_sibling_or_unavailable_value():
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    for item in source_rows(turn, "read_portfolio"):
        bot = next(bot for bot in item["data"]["bots"] if bot["bot_id"] == 12714)
        bot["valuation_available"] = False
        bot["position_value_eur"] = None
    completed = answer(turn)
    assert "€8,00" not in completed.text or completed.status != "completed"
    wrong = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    for item in source_rows(wrong, "read_portfolio"):
        next(bot for bot in item["data"]["bots"] if bot["bot_id"] == 12714)["setup_id"] = 999
    result = answer(wrong)
    assert result.status != "completed" or "0,1 AAPL" not in result.text


@pytest.mark.parametrize("account_status,bot_status", [
    ("unavailable", "unavailable"), ("unavailable", "available"),
    ("available", "unavailable"), ("unknown", "available"),
])
def test_personal_position_rejects_explicitly_unavailable_valuation_status(
        account_status, bot_status):
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    for item in source_rows(turn, "read_portfolio"):
        item["data"]["valuation_status"] = account_status
        bot = next(bot for bot in item["data"]["bots"] if bot["bot_id"] == 12714)
        bot["valuation_status"] = bot_status
        assert item["data"]["valuation_available"] is True
        assert bot["valuation_available"] is True
    result = answer(turn)
    assert "nu €8,00 waard" not in result.text
    assert "Waarderingsbronmoment voor deze positiewaarde" not in result.text


def test_personal_position_legacy_missing_status_still_requires_positive_booleans():
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    for item in source_rows(turn, "read_portfolio"):
        item["data"].pop("valuation_status", None)
        next(bot for bot in item["data"]["bots"] if bot["bot_id"] == 12714).pop(
            "valuation_status", None)
    result = answer(turn)
    assert result.status == "completed" and "nu €8,00 waard" in result.text
    for item in source_rows(turn, "read_portfolio"):
        item["data"]["valuation_available"] = False
    result = answer(turn)
    assert "nu €8,00 waard" not in result.text


def test_one_conflicting_valuation_copy_blocks_selected_value_but_not_other_actor():
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    portfolios = source_rows(turn, "read_portfolio")
    portfolios[1]["data"]["valuation_status"] = "unavailable"
    selected = answer(turn)
    assert "nu €8,00 waard" not in selected.text
    assert "geregistreerde kostprijs €10,00" in selected.text
    assert "Waarderingsbronmoment voor deze positiewaarde" not in selected.text
    false_copy = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    source_rows(false_copy, "read_portfolio")[1]["data"]["valuation_available"] = False
    assert "nu €8,00 waard" not in answer(false_copy).text
    bot_copy = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    middle = source_rows(bot_copy, "read_portfolio")[1]["data"]["bots"]
    next(bot for bot in middle if bot["bot_id"] == 12714)["valuation_status"] = "unavailable"
    assert "nu €8,00 waard" not in answer(bot_copy).text
    independent = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    for item in source_rows(independent, "read_portfolio"):
        next(bot for bot in item["data"]["bots"] if bot["bot_id"] == 12715)[
            "valuation_status"] = "unavailable"
    other = answer(independent)
    assert other.status == "completed" and "nu €8,00 waard" in other.text


def test_selected_bot_value_survives_unpriced_other_held_bot_without_account_total():
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    for item in source_rows(turn, "read_portfolio"):
        account = item["data"]
        account.update(valuation_available=False, valuation_status="missing_price",
            valuation_as_of=None)
        account["global"].update(total_equity=None, current_position_value=None)
        sibling = next(bot for bot in account["bots"] if bot["bot_id"] == 12715)
        sibling.update(position_qty=0.1, valuation_available=False,
            valuation_status="missing_price", position_value_eur=None,
            price_as_of=None)
    result = answer(turn)
    assert result.status == "completed", (result.reason, result.text)
    assert "0,1 AAPL" in result.text and "nu €8,00 waard tegenover €10,00 kostprijs" in result.text
    assert "Waarderingsbronmoment voor deze positiewaarde: 2026-12-21 07:24:41 CET" in result.text
    assert "Paper-portefeuille als geheel: kas" not in result.text
    no_own_clock = deepcopy(turn)
    for item in source_rows(no_own_clock, "read_portfolio"):
        next(bot for bot in item["data"]["bots"] if bot["bot_id"] == 12714)[
            "price_as_of"] = None
    assert "nu €8,00 waard" not in answer(no_own_clock).text
    no_fx_clock = deepcopy(turn)
    for item in source_rows(no_fx_clock, "read_portfolio"):
        next(bot for bot in item["data"]["bots"] if bot["bot_id"] == 12714)[
            "fx_as_of"] = None
    assert "nu €8,00 waard" not in answer(no_fx_clock).text
    no_missing_held_sibling = deepcopy(turn)
    for item in source_rows(no_missing_held_sibling, "read_portfolio"):
        next(bot for bot in item["data"]["bots"] if bot["bot_id"] == 12715)[
            "position_qty"] = 0.0
    assert "nu €8,00 waard" not in answer(no_missing_held_sibling).text


@pytest.mark.parametrize("field,bad", [
    ("price_as_of", None), ("price_as_of", "not-a-time"),
    ("price_as_of", "2099-12-21T06:24:41+00:00"),
    ("fx_as_of", None), ("fx_as_of", "2099-12-21T06:26:41+00:00"),
    ("fx_eur_per_unit", 0), ("fx_eur_per_unit", float("nan")),
])
def test_current_actor_value_needs_own_valid_clock_and_positive_fx(field, bad):
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    for item in source_rows(turn, "read_portfolio"):
        next(bot for bot in item["data"]["bots"] if bot["bot_id"] == 12714)[field] = bad
    result = answer(turn)
    assert "nu €8,00 waard" not in result.text
    assert "Waarderingsbronmoment voor deze positiewaarde" not in result.text


def test_actor_clock_is_independent_of_older_sibling_account_minimum():
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    for item in source_rows(turn, "read_portfolio"):
        account = item["data"]
        account["valuation_as_of"] = "2026-12-21T04:00:00+00:00"
        account["global"].update(total_equity=753.0,
            current_position_value=13.0, invested_value=15.0)
        sibling = next(bot for bot in account["bots"] if bot["bot_id"] == 12715)
        sibling.update(position_qty=0.1, position_value_eur=5.0,
            invested_eur=5.0, price_quote_currency="EUR",
            price_as_of="2026-12-21T04:00:00+00:00",
            valuation_available=True, valuation_status="available")
    result = answer(turn)
    assert result.status == "completed", (result.reason, result.text)
    assert "nu €8,00 waard tegenover €10,00 kostprijs" in result.text
    assert "Waarderingsbronmoment voor deze positiewaarde: 2026-12-21 07:24:41 CET" in result.text
    assert "Waarderingsbronmoment voor deze positiewaarde: 2026-12-21 05:00:00 CET" not in result.text


def test_missing_global_clock_preserves_actor_only_but_changed_same_actor_fx_fails():
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    for item in source_rows(turn, "read_portfolio"):
        item["data"]["valuation_as_of"] = None
    assert "nu €8,00 waard" in answer(turn).text
    for item in source_rows(turn, "read_portfolio"):
        item["data"]["valuation_as_of"] = "not-an-instant"
    assert "nu €8,00 waard" in answer(turn).text
    source_rows(turn, "read_portfolio")[1]["data"]["bots"][0]["fx_eur_per_unit"] = 0.8
    assert "nu €8,00 waard" not in answer(turn).text


def test_same_effective_actor_time_does_not_hide_changed_fx_observation():
    turn = deepcopy(CASES["shared_owner_aapl_choice_continuation"])
    # The price remains the older observation in every row. The differing FX
    # source clock still makes the repeated official valuation incoherent.
    source_rows(turn, "read_portfolio")[1]["data"]["bots"][0]["fx_as_of"] = (
        "2026-12-21T06:26:42+00:00")
    assert "nu €8,00 waard" not in answer(turn).text


def test_assetless_style_followup_uses_verified_prior_setup_and_fresh_risk_roles():
    turn = deepcopy(CASES["crypto_bot_first_turn"])
    source_rows(turn, "read_linked_bot")[0]["data"]["risk_profile"] = "balanced"
    source_rows(turn, "read_bot_status")[0]["data"]["risk_profile"] = "balanced"
    prior_read = turn["prior"]
    prior = {"owner_user_id": 7, "conversation_id": "public-risk-lineage-position",
        "terminal_status": "completed", "read_focus_is_immediate": True,
        "user_message": prior_read["question"], "answer": prior_read["answer"],
        "tool_trace": prior_read["tool_trace"],
        "turn_contract": build_turn_contract(message=prior_read["question"],
            tool_trace=tuple(prior_read["tool_trace"]))}
    plan = _coaching_plan_for_question(turn["question"], prior,
        named_asset_count=0, read_only=True, owner_id=7)
    assert plan and plan.personal_plan_advice and "profile" in plan.topics
    trace = tuple(turn["tool_trace"])
    contract = build_turn_contract(message=turn["question"], tool_trace=trace)
    contract["coach_evidence_plan"] = {"topics": plan.topics,
        "read_tools": plan.read_tools, "personal_plan_advice": plan.personal_plan_advice,
        "decision_required": plan.decision_required, "next_step_required": plan.next_step_required}

    def checked(previous):
        prepared = FinnResponsesFrontDoorResult(response=FinnResponsesResult(
            text=turn["draft"], response_id="public-risk-followup", tool_trace=trace,
            turn_contract=contract, uses_previous_response=True),
            proposal_analysis=None, previous_response=previous, locale="nl")
        return _minimal_read_answer(message=turn["question"], prepared=prepared,
            owner_user_id=7, conversation_id="public-risk-lineage-position",
            user_time_zone="Europe/Amsterdam")

    result = checked(prior)
    assert result.status == "completed", (result.reason, result.text)
    assert "voorzichtige risicostijl" in result.text
    assert "risicoinstelling van deze bot is gebalanceerd" in result.text
    assert "geschiktheid of veiligheid" in result.text
    foreign = checked({**prior, "owner_user_id": 8})
    assert "risicoinstelling van deze bot is gebalanceerd" not in foreign.text
    changed = checked({**prior, "conversation_id": "another-conversation"})
    assert "risicoinstelling van deze bot is gebalanceerd" not in changed.text


def test_recorded_decision_fk_proves_entity_link_not_fill_or_old_rule_version():
    turn = deepcopy(CASES["selected_bot_history_followup_sol"])
    subject = ("Is dat voorstel hetzelfde als de uitgevoerde koop van bot 12672 voor SOL/USDT? "
               "Wat zijn nu mijn SOL-positiewaarde en kostprijs?")
    for item in source_rows(turn, "read_review_history"):
        for decision in item["data"]["latest_bot_decisions"]:
            if decision["bot_id"] == 12672:
                decision.update(decision_setup_id=27171, decision_strategy_id=19661,
                    decision_market_id=decision.get("market_id"))
    facts = known_read_facts(subject, rows(turn), "nl", "Europe/Amsterdam")
    text = " ".join(facts)
    assert "dezelfde setup" in text and "niet welke planvoorwaarden toen golden" in text
    assert "geen uitgevoerde order" in text and "zonder vastgelegde besliskoppeling" in text
    assert "Paper-waardering op 2026-12-21 07:15:32 CET" in text
    for item in source_rows(turn, "read_review_history"):
        for decision in item["data"]["latest_bot_decisions"]:
            if decision["bot_id"] == 12672:
                decision["decision_setup_id"] = None
    assert "hoort bij dezelfde setup" not in " ".join(known_read_facts(
        subject, rows(turn), "nl", "Europe/Amsterdam"))


def test_repeated_same_event_parent_fk_must_agree():
    turn = deepcopy(CASES["selected_bot_history_followup_sol"])
    histories = source_rows(turn, "read_review_history")
    assert histories
    event = next(d for d in histories[0]["data"]["latest_bot_decisions"] if d["bot_id"] == 12672)
    event.update(decision_setup_id=27171, decision_strategy_id=19661)
    twin = deepcopy(histories[0]); twin["data"]["latest_bot_decisions"][0]["decision_setup_id"] = 999
    trace = rows(turn) + (twin,)
    assert "saved_decision_state" in current_owner_source_conflicts(trace, question=turn["question"])


@pytest.mark.parametrize("case,bot_id,setup_id,strategy_id", [
    ("unlinked_historical_fill", 12669, 27168, 19658),
    ("selected_bot_history_followup_btc", 12670, 27169, 19659),
    ("selected_bot_history_followup_sol", 12672, 27171, 19661),
    ("historical_link_current_value_first_turn", 12709, 27210, 19698),
    ("shared_owner_composite_history_current", 12723, 27227, 19712),
])
def test_five_public_history_answers_keep_event_parent_separate_from_fill(
        case, bot_id, setup_id, strategy_id):
    turn = deepcopy(CASES[case])
    for history in source_rows(turn, "read_review_history"):
        for decision in history["data"]["latest_bot_decisions"]:
            if decision.get("bot_id") == bot_id:
                decision.update(decision_setup_id=setup_id,
                                decision_strategy_id=strategy_id)
    completed = answer(turn)
    assert "hoort bij dezelfde setup" in completed.text, (case, completed.reason, completed.text)
    assert "niet welke planvoorwaarden toen golden" in completed.text
    assert "koppeling van dat besluit aan de huidige setup" not in completed.text
    assert "zonder vastgelegde besliskoppeling" in completed.text
    assert "zonder vastgelegd orderpaar" in completed.text
    if case == "selected_bot_history_followup_sol":
        assert "Paper-waardering op 2026-12-21 07:15:32 CET" in completed.text


def test_excluded_previous_held_pair_gets_targeted_question_without_old_bot_facts():
    turn = deepcopy(CASES["selected_bot_history_followup_sol"])
    turn["question"] += " Niet SOL/USDT."
    for history in source_rows(turn, "read_review_history"):
        for decision in history["data"]["latest_bot_decisions"]:
            if decision.get("bot_id") == 12672:
                decision.update(decision_setup_id=27171, decision_strategy_id=19661)
    result = answer(turn)
    assert result.status == "clarification_required"
    assert result.reason == "coach_subject_excluded"
    assert "Welk ander eigen bot of handelspaar bedoel je?" in result.text
    assert "botkas" not in result.text and "€8,00" not in result.text
    changed = deepcopy(turn)
    changed["question"] += " Ik bedoel BTC/EUR."
    newer = answer(changed)
    assert newer.reason != "coach_subject_excluded"
    assert "€8,00" not in newer.text
