"""An explicit pair binds its own zero-position bot, not a held sibling."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_coach_evidence_plan import ordinary_coach_recovery_subject
from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.tests.test_cfo_ordinary_source_recovery import current_rows


def pair_case(asset, quote):
    pair = f"{asset}/{quote}"
    sibling_quote = "EUR" if quote == "USDT" else "USDT"
    sibling_pair = f"{asset}/{sibling_quote}"
    market = 3 if quote == "USDT" else 2
    sibling_market = 2 if quote == "USDT" else 3
    q = (f"Wat zou jij doen met mijn {pair}-plan en botvoorstel? "
         "Gebruik mijn score en Paper-positie. Lees alleen.")
    rows = current_rows()
    setup = next(r["data"] for r in rows if r["scope"] == "read_active_setup")
    setup.update(setup_id=9, name="Eigen plan", symbol=asset, pair=pair,
                 quote_currency=quote, market_id=market)
    strategy = next(r["data"] for r in rows if r["scope"] == "read_linked_strategy")
    strategy.update(setup_id=9, strategy_id=11, name="Eigen strategie",
                    symbol=asset, pair=pair, quote_currency=quote, market_id=market)
    linked = next(r["data"] for r in rows if r["scope"] == "read_linked_bot")
    linked.update(bot_id=7, setup_id=9, strategy_id=11, symbol=asset,
                          pair=pair, quote_currency=quote, market_id=market,
                          name="Eigen bot", is_live=False, mode="manual")
    score = next(r["data"] for r in rows if r["scope"] == "read_asset_scores")
    score.update(symbol=asset, pair=pair, quote_currency=quote, market_id=market)
    active = next(r["data"] for r in rows if r["scope"] == "read_active_asset")
    active.update(symbol=asset, pair=pair, quote_currency=quote, market_id=market)
    for r in rows:
        if r["scope"] in {"read_active_setup", "read_linked_strategy", "read_linked_bot", "read_asset_scores", "read_active_asset"}:
            r["asset"] = asset
    portfolio = next(r["data"] for r in rows if r["scope"] == "read_portfolio")
    portfolio["environment"] = "paper"
    own = portfolio["bots"][0]
    own.update(bot_id=7, setup_id=9, strategy_id=11, symbol=asset, name="Eigen bot",
               price_quote_currency=quote, position_qty=0, position_value_eur=0,
               paper_cash_eur=250, is_live=False, mode="manual")
    sibling = deepcopy(own)
    sibling.update(bot_id=8, setup_id=10, strategy_id=12, name="Andere bot",
                   price_quote_currency=sibling_quote, position_qty=.1,
                   position_value_eur=8, paper_cash_eur=240)
    portfolio["bots"].append(sibling)
    inv = next(r["data"] for r in rows if r["scope"] == "read_saved_setup_inventory")
    inv.update(asset_filter=asset, quote_currency_filter=quote)
    own_setup = deepcopy(setup)
    own_setup["linked_bots"] = [dict(bot_id=7, strategy_id=11, is_live=False, name="Eigen bot", mode="manual")]
    own_setup["linked_strategies"] = [dict(strategy_id=11, name="Eigen strategie")]
    inv["setups"] = [own_setup]
    sibling_setup = deepcopy(own_setup)
    sibling_setup.update(setup_id=10, name="Ander plan", pair=sibling_pair,
                         quote_currency=sibling_quote, market_id=sibling_market,
                         linked_bots=[dict(bot_id=8, strategy_id=12, is_live=False, name="Andere bot", mode="manual")],
                         linked_strategies=[dict(strategy_id=12, name="Andere strategie")])
    owner_inventory = deepcopy(inv)
    owner_inventory.update(quote_currency_filter=None, setup_count=2,
                           setups=[own_setup, sibling_setup])
    decision = dict(bot_id=7, decision_id=17, symbol=asset, pair=pair,
                    market_id=market, is_live=False, action="hold", decision_reason="Score onder de opgeslagen band.",
                    decision_at="2026-12-20T14:25:15+00:00")
    rows.extend([
        dict(scope="read_bot_status", status="completed", data=dict(bot_id=7, is_live=False,
            mode="manual", operational_status="paused", read_at="2026-12-20T14:30:00+00:00",
            latest_decision=decision)),
        dict(scope="read_review_history", status="completed", data=dict(latest_bot_decisions=[decision])),
    ])
    first = deepcopy(rows)
    second = [deepcopy(next(r for r in rows if r["scope"] == "read_portfolio")),
              dict(scope="read_saved_setup_inventory", status="completed", data=owner_inventory)]
    foreign = dict(scope="read_active_asset", status="completed", asset=asset,
                   data=dict(symbol=asset, pair=sibling_pair, quote_currency=sibling_quote,
                             market_id=sibling_market, asset_class="crypto"))
    contract = dict(question=q, targets=[dict(setup_id=9, name="Eigen plan", evidence=dict(symbol=asset))],
                    coach_evidence_plan=dict(topics=["setup", "score", "bot", "portfolio"],
                                             personal_plan_advice=True))
    return q, first, second, foreign, contract


@pytest.mark.parametrize("asset,quote", [("BTC", "EUR"), ("BTC", "USDT"),
                                         ("SOL", "EUR"), ("SOL", "USDT")])
def test_explicit_pair_zero_position_keeps_own_bot_and_separate_sibling(asset, quote):
    q, first, second, foreign, contract = pair_case(asset, quote)
    rows = first + second + [foreign]
    trace = ({"result": {"results": first}}, {"result": {"results": second+[foreign]}})
    proof = ordinary_coach_recovery_subject(q, contract, tuple(rows), tool_trace=trace)
    assert proof
    rendered = render_coach_source_fallback(asset=asset, topics=("setup", "score", "bot", "portfolio"),
        evidence=proof[1], question=q, user_time_zone="Europe/Amsterdam", selected_setup_id=9)
    assert rendered and "90–100" in rendered and "Eigen bot" in rendered
    assert "0 " + asset in rendered and "0,1 " + asset not in rendered
    prepared = SimpleNamespace(response=SimpleNamespace(
        text="Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.",
        tool_trace=trace, uses_previous_response=False, turn_contract=contract),
        previous_response=None, locale="nl", proposal_analysis=None)
    answer = _minimal_read_answer(message=q, prepared=prepared, user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", answer.reason
    assert "90–100" in answer.text and "Eigen bot" in answer.text
    assert "0,1 " + asset not in answer.text


@pytest.mark.parametrize("change", ["two_own_bots", "two_pair_plans", "missing_cover",
                                    "wrong_parent", "foreign_same_id"])
def test_explicit_pair_zero_position_does_not_guess_ambiguous_parent_or_actor(change):
    q, first, second, foreign, contract = pair_case("BTC", "USDT")
    inv = next(r["data"] for r in second if r["scope"] == "read_saved_setup_inventory")
    if change == "two_own_bots":
        clone = deepcopy(first[1]["data"]["bots"][0]); clone["bot_id"] = 19
        first[1]["data"]["bots"].append(clone)
        next(r["data"] for r in first if r["scope"] == "read_saved_setup_inventory")["setups"][0]["linked_bots"].append(
            dict(bot_id=19, strategy_id=11, is_live=False, name="Tweede bot", mode="manual"))
    if change == "two_pair_plans":
        extra = deepcopy(inv["setups"][1]); extra.update(setup_id=20, pair="BTC/USDT",
            quote_currency="USDT", market_id=3, name="Tweede USDT plan")
        inv["setups"].append(extra); inv["setup_count"] = 3
    if change == "missing_cover":
        next(r["data"] for r in first if r["scope"] == "read_saved_setup_inventory")["complete"] = False
        inv["complete"] = False
    if change == "wrong_parent":
        first[1]["data"]["bots"][0]["setup_id"] = 99
    if change == "foreign_same_id":
        foreign = dict(scope="read_active_setup", status="completed", asset="BTC",
                       data=dict(setup_id=9, name="Eigen plan", symbol="BTC", pair="BTC/EUR",
                                 quote_currency="EUR", market_id=2))
    rows = first + second + [foreign]
    assert ordinary_coach_recovery_subject(q, contract, tuple(rows)) is None
    prepared = SimpleNamespace(response=SimpleNamespace(
        text="Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.",
        tool_trace=({"result": {"results": rows}},), uses_previous_response=False, turn_contract=contract),
        previous_response=None, locale="nl", proposal_analysis=None)
    answer = _minimal_read_answer(message=q, prepared=prepared, user_time_zone="Europe/Amsterdam")
    assert answer.status == "clarification_required", (change, answer.reason, answer.text)


def test_canonical_stock_pair_keeps_zero_position_separate_from_other_asset():
    q, first, _, _, contract = pair_case("BTC", "EUR")
    q = q.replace("BTC/EUR", "AAPL/USD")
    contract["question"] = q
    contract["targets"][0]["evidence"]["symbol"] = "AAPL"
    for row in first:
        data = row["data"]
        if row["scope"] in {"read_active_setup", "read_linked_strategy", "read_linked_bot",
                            "read_asset_scores", "read_active_asset"}:
            row["asset"] = "AAPL"
            data.update(symbol="AAPL", pair="AAPL/USD", quote_currency="USD", market_id=None)
        if row["scope"] == "read_active_asset":
            data["pair"] = None  # Canonical stock catalog identity.
        if row["scope"] == "read_portfolio":
            data["bots"][0].update(symbol="AAPL", price_quote_currency="USD")
            data["bots"][1]["symbol"] = "BTC"
        if row["scope"] == "read_saved_setup_inventory":
            data.update(asset_filter="AAPL", quote_currency_filter="USD")
            data["setups"][0].update(symbol="AAPL", pair="AAPL/USD",
                                      quote_currency="USD", market_id=None)
        if row["scope"] == "read_review_history":
            data["latest_bot_decisions"][0].update(symbol="AAPL", pair="AAPL/USD", market_id=None)
    assert ordinary_coach_recovery_subject(q, contract, tuple(first))
    rendered = render_coach_source_fallback(asset="AAPL", topics=("setup", "score", "bot", "portfolio"),
        evidence=tuple(first), question=q, user_time_zone="Europe/Amsterdam", selected_setup_id=9)
    assert rendered and "0 AAPL" in rendered and "0,1 AAPL" not in rendered
