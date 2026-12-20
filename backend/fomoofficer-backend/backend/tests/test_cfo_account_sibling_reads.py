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
