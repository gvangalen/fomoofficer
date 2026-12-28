"""A held Paper parent's dependent reads survive coherent sibling reads."""
import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_coach_source_fallback import (
    _account_held_plan_context, _account_held_plan_parent,
    _account_inventory_read_state, render_account_portfolio_source_fallback,
)
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts


def public_case():
    root = Path(__file__).parent / "fixtures"
    case = json.loads((root / "cfo_account_sibling_reads_public_9b.json").read_text())
    contract = json.loads((root / "cfo_account_multibot_read_context.json").read_text())["turn_contract"]
    assert case["synthetic_local_only"] is True
    rows = tuple(row for call in case["tool_trace"] for row in call["result"]["results"])
    return case, contract, rows


def account_answer(case, contract):
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=case["previous_bad_answer"],
            tool_trace=tuple(case["tool_trace"]), turn_contract=contract,
            uses_previous_response=False))
    return _minimal_read_answer(message=case["question"], prepared=prepared,
        owner_user_id=7, conversation_id="public-account-sibling-reads",
        user_time_zone="Europe/Amsterdam")


def test_public_account_trace_keeps_unique_held_eur_parent_after_usdt_reads():
    case, contract, rows = public_case()
    portfolio = next(row["data"] for row in rows if row["scope"] == "read_portfolio")
    parent, held = _account_held_plan_parent(rows, portfolio["bots"], question=case["question"])
    assert (parent["setup_id"], parent["pair"], held["bot_id"], held["position_qty"]) == (
        20434, "ETH/EUR", 9644, 0.1)
    assert _account_inventory_read_state(parent, held, rows) == (True, True, True)
    assert _account_held_plan_context(rows, portfolio["bots"], question=case["question"])
    rendered = render_account_portfolio_source_fallback(
        question=case["question"], evidence=rows, user_time_zone="Europe/Amsterdam")
    assert rendered and all(value in rendered for value in (
        "€498,00", "€490,00", "€8,00", "€10,00", "ETH/EUR", "90–100", "50", "hold"))
    assert "ETH/USDT-plan vraagt" not in rendered
    assert "welk plan" not in rendered.casefold()
    answer = account_answer(case, contract)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert all(value in answer.text for value in (
        "€498,00", "€490,00", "€8,00", "€10,00", "ETH/EUR", "90–100", "50", "hold"))
    assert "9644" in answer.text and "voorzichtige risicostijl" in answer.text
    assert "welk plan" not in answer.text.casefold()
    assert "ETH/USDT-plan vraagt" not in answer.text


@pytest.mark.parametrize("bad", ["two_held", "selected_parent_changed", "selected_config_changed",
                                   "foreign_child", "unknown_child", "duplicate_actor",
                                   "incomplete_cover", "live_contamination"])
def test_account_sibling_read_cannot_promote_an_unproved_held_parent(bad):
    case, contract, _ = public_case()
    case = deepcopy(case)
    rows = [row for call in case["tool_trace"] for row in call["result"]["results"]]
    portfolios = [row["data"] for row in rows if row["scope"] == "read_portfolio"]
    inventories = [row["data"] for row in rows if row["scope"] == "read_saved_setup_inventory"]
    if bad == "two_held":
        for data in portfolios:
            data["bots"][1]["position_qty"] = 0.2
    elif bad == "selected_parent_changed":
        next(row for row in rows if row["scope"] == "read_linked_strategy")["data"]["setup_id"] = 999
    elif bad == "selected_config_changed":
        next(row for row in rows if row["scope"] == "read_active_setup")["data"]["min_benchmark_score"] = 45
    elif bad in {"foreign_child", "unknown_child"}:
        parent = next(p for p in inventories[0]["setups"] if p["setup_id"] == 20434)
        child = parent["linked_bots"][0]
        child["bot_id"] = 999 if bad == "foreign_child" else None
    elif bad == "duplicate_actor":
        for data in portfolios:
            data["bots"].append(deepcopy(data["bots"][0]))
    elif bad == "incomplete_cover":
        for data in inventories:
            data["complete"] = False
    elif bad == "live_contamination":
        for data in portfolios:
            data["bots"].append({**data["bots"][1], "bot_id": 999, "is_live": True})
    assert _account_held_plan_context(tuple(rows), portfolios[0]["bots"], question=case["question"]) is None
    answer = account_answer(case, contract)
    assert not (answer.status == "completed" and "ETH/EUR" in answer.text and
                "90–100" in answer.text and "hold" in answer.text), (bad, answer.reason, answer.text)


def test_same_held_bot_state_conflict_still_fails_the_final_source_boundary():
    case, contract, _ = public_case()
    row = next(row for call in case["tool_trace"] for row in call["result"]["results"]
               if row["scope"] == "read_linked_bot" and row["data"].get("bot_id") == 9644)
    row["data"]["mode"] = "automatic"  # Stored inventory/status say manual.
    answer = account_answer(case, contract)
    assert answer.status == "clarification_required"
    assert answer.reason == "current_owner_sources_conflict"
    assert "90–100" not in answer.text or "hold" not in answer.text


@pytest.mark.parametrize("strategy_id", [14851, 14852, 999])
def test_complete_held_parent_rejects_an_unlisted_direct_bot_child(strategy_id):
    case, contract, _ = public_case()
    own = next(row for call in case["tool_trace"] for row in call["result"]["results"]
               if row["scope"] == "read_linked_bot" and row["data"].get("bot_id") == 9644)
    extra = deepcopy(own)
    extra["data"].update(bot_id=999, setup_id=20434, strategy_id=strategy_id)
    case["tool_trace"].append({"result": {"results": [extra]}})
    rows = tuple(row for call in case["tool_trace"] for row in call["result"]["results"])
    assert "direct_bot_absent_from_inventory" in current_owner_source_conflicts(rows, question=case["question"])
    answer = account_answer(case, contract)
    assert answer.status == "clarification_required", (answer.reason, answer.text)
    assert not ("ETH/EUR" in answer.text and "90–100" in answer.text and "hold" in answer.text)


def test_unlisted_status_child_requires_a_supplied_parent_and_complete_child_list():
    case, _, _ = public_case()
    rows = [row for call in case["tool_trace"] for row in call["result"]["results"]]
    own = next(row for row in rows if row["scope"] == "read_bot_status" and row["data"].get("bot_id") == 9644)
    extra = deepcopy(own)
    extra["data"].update(bot_id=999, setup_id=20434, strategy_id=14851)
    assert "direct_bot_absent_from_inventory" in current_owner_source_conflicts(
        tuple(rows+[extra]), question=case["question"])
    extra["data"].pop("setup_id")
    assert "direct_bot_absent_from_inventory" not in current_owner_source_conflicts(
        tuple(rows+[extra]), question=case["question"])
    for row in rows:
        if row["scope"] == "read_saved_setup_inventory":
            for parent in row["data"]["setups"]:
                if parent.get("setup_id") == 20434:
                    parent.pop("linked_bots", None)
    extra["data"]["setup_id"] = 20434
    assert "direct_bot_absent_from_inventory" not in current_owner_source_conflicts(
        tuple(rows+[extra]), question=case["question"])


def test_sibling_read_order_does_not_change_the_proved_held_parent():
    case, contract, _ = public_case()
    case["tool_trace"] = [case["tool_trace"][0], *reversed(case["tool_trace"][1:])]
    answer = account_answer(case, contract)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert all(value in answer.text for value in ("ETH/EUR", "90–100", "50", "hold", "€498,00"))


def test_unlisted_actor_under_zero_position_sibling_does_not_block_held_parent():
    case, contract, _ = public_case()
    own = next(row for call in case["tool_trace"] for row in call["result"]["results"]
               if row["scope"] == "read_linked_bot" and row["data"].get("bot_id") == 9645)
    extra = deepcopy(own)
    extra["data"].update(bot_id=999, setup_id=20435, strategy_id=14852)
    case["tool_trace"].append({"result": {"results": [extra]}})
    rows = tuple(row for call in case["tool_trace"] for row in call["result"]["results"])
    assert "direct_bot_absent_from_inventory" not in current_owner_source_conflicts(rows, question=case["question"])
    answer = account_answer(case, contract)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "ETH/EUR" in answer.text and "90–100" in answer.text and "hold" in answer.text


def _legacy_paper_case():
    case, contract, _ = public_case()
    for row in (row for call in case["tool_trace"] for row in call["result"]["results"]
                if row["scope"] == "read_portfolio"):
        row["data"]["environment"] = None
    return case, contract


def test_legacy_none_environment_with_proved_all_paper_snapshot_keeps_held_plan():
    from backend.services.finn_v2_coach_source_fallback import _account_snapshot_facts
    case, contract = _legacy_paper_case()
    portfolio = next(row["data"] for call in case["tool_trace"]
        for row in call["result"]["results"] if row["scope"] == "read_portfolio")
    assert _account_snapshot_facts(portfolio)["environment"] == "paper"
    answer = account_answer(case, contract)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert all(value in answer.text for value in ("ETH/EUR", "90–100", "50", "hold", "€498,00"))


@pytest.mark.parametrize("scope,strategy_id", [
    ("read_linked_bot", 14851), ("read_linked_bot", 14852), ("read_linked_bot", 999),
    ("read_bot_status", 14851), ("read_bot_status", 14852), ("read_bot_status", 999),
])
def test_proved_legacy_paper_parent_rejects_unlisted_direct_child(scope, strategy_id):
    case, contract = _legacy_paper_case()
    own = next(row for call in case["tool_trace"] for row in call["result"]["results"]
               if row["scope"] == scope and row["data"].get("bot_id") == 9644)
    extra = deepcopy(own)
    extra["data"].update(bot_id=999, setup_id=20434, strategy_id=strategy_id)
    if scope == "read_bot_status":
        extra["data"]["latest_decision"] = deepcopy(extra["data"]["latest_decision"])
        extra["data"]["latest_decision"].update(bot_id=999, decision_id=999)
    case["tool_trace"].append({"result": {"results": [extra]}})
    rows = tuple(row for call in case["tool_trace"] for row in call["result"]["results"])
    assert "direct_bot_absent_from_inventory" in current_owner_source_conflicts(rows, question=case["question"])
    answer = account_answer(case, contract)
    assert answer.status == "clarification_required", (answer.reason, answer.text)
    assert not ("ETH/EUR" in answer.text and "90–100" in answer.text and "hold" in answer.text)


@pytest.mark.parametrize("bad", ["live", "unknown_environment", "unknown_mode", "incomplete_snapshot"])
def test_legacy_none_never_grants_paper_authority_without_existing_certificate(bad):
    from backend.services.finn_v2_coach_source_fallback import _account_snapshot_facts
    case, contract = _legacy_paper_case()
    portfolios = [row["data"] for call in case["tool_trace"] for row in call["result"]["results"]
                  if row["scope"] == "read_portfolio"]
    for portfolio in portfolios:
        if bad == "live": portfolio["environment"] = "live"
        if bad == "unknown_environment": portfolio["environment"] = "unknown"
        if bad == "unknown_mode": portfolio["bots"][0]["is_live"] = None
        if bad == "incomplete_snapshot": portfolio["valuation_available"] = False
    assert _account_snapshot_facts(portfolios[0]).get("environment") != "paper"
    answer = account_answer(case, contract)
    assert not (answer.status == "completed" and "ETH/EUR" in answer.text
                and "90–100" in answer.text and "hold" in answer.text)


def test_explicit_current_pair_direct_child_still_requires_complete_parent_membership():
    case, _, rows = public_case()
    question = "Wat betekent mijn ETH/EUR-plan en botvoorstel? Lees alleen."
    own = next(row for row in rows if row["scope"] == "read_linked_bot"
               and row["data"].get("bot_id") == 9644)
    extra = deepcopy(own)
    extra["data"].update(bot_id=999, setup_id=20434, strategy_id=14851)
    assert "direct_bot_absent_from_inventory" in current_owner_source_conflicts(
        rows + (extra,), question=question)
    extra["data"].update(pair=None, market_id=None)
    assert "direct_bot_absent_from_inventory" not in current_owner_source_conflicts(
        rows + (extra,), question=question)
