"""Owner READ fact scopes before Main's original answer is published."""
from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from backend.services.finn_live_diagnostic_sdk import DiagnosticCallBuffer
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_loop import FinnResponsesLoop
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import (
    FinnResponsesToolCall, FinnResponsesToolCatalog,
)
from backend.services.finn_v2_tool_adapters.portfolio_tool_adapter import PortfolioToolAdapter
from backend.services.portfolio_overview_service import project_portfolio


def _owner_payload():
    # All values are synthetic. The stock price unit never supplies a bot market.
    return {"bots": [
        {"bot_id": 31, "symbol": "MSFT", "saved_pair": None, "is_live": False,
         "portfolio_initialized": True, "unverified_ledger": False,
         "cash": 137, "qty": 3.5, "price_quote_currency": "USD",
         "price_available": False, "is_active": False},
        {"bot_id": 32, "symbol": "BTC", "saved_pair": "BTC/EUR", "is_live": False,
         "portfolio_initialized": True, "unverified_ledger": False,
         "cash": 241, "qty": 1, "price_available": False, "is_active": False},
        {"bot_id": 33, "symbol": "MSFT", "saved_pair": None, "is_live": True,
         "portfolio_initialized": True, "cash": 999, "qty": 8,
         "price_quote_currency": "USD", "is_active": True},
    ]}


@pytest.mark.parametrize("asset,expected_scope,expected_bots,expected_cash", [
    ("MSFT", "asset_filtered", [31], 137),
    ("MSFT/USD", "pair_filtered", [], None),
    ("BTC/EUR", "pair_filtered", [32], 241),
    (None, "owner_environment", [31, 32], 378),
])
def test_typed_paper_scope_keeps_selected_bot_ledgers_distinct(
        asset, expected_scope, expected_bots, expected_cash):
    data = project_portfolio(_owner_payload(), asset=asset, environment="paper")
    assert data.aggregate_scope == expected_scope
    assert data.aggregate_basis == "paper_bot_ledgers"
    assert data.available_cash_scope == "unavailable"
    assert data.available_cash_eur is None
    assert [bot.bot_id for bot in data.bots] == expected_bots
    assert data.global_.cash_balance == expected_cash
    if asset == "MSFT":
        bot = data.bots[0]
        assert bot.saved_pair is None and bot.saved_pair_identity == "unknown"
        assert bot.cash_eur == 137 and bot.cash_scope == "single_paper_bot_ledger"
        assert bot.position_qty == 3.5 and bot.price_quote_currency == "USD"
    if asset == "MSFT/USD":
        assert data.pair_match_completeness == "unknown_marketless_owner_rows"
        assert [(fact.bot_id, fact.fact_scope, fact.pair_identity,
                 fact.cash_eur, fact.position_qty)
                for fact in data.pair_unverified_paper_facts] == [
                    (31, "single_paper_bot_ledger", "unknown", 137, 3.5)]
    if asset == "BTC/EUR":
        assert data.bots[0].saved_pair_identity == "verified"


def test_live_and_unknown_price_do_not_relabel_paper_cash_or_pair():
    data = project_portfolio(_owner_payload(), asset="MSFT", environment="paper")
    assert [bot.bot_id for bot in data.bots] == [31]
    assert data.global_.cash_balance == 137
    assert data.global_.current_position_value is None
    assert data.global_.total_equity is None
    assert data.bots[0].valuation_available is False
    assert data.bots[0].saved_pair is None
    live = project_portfolio({"bots": _owner_payload()["bots"][:1]},
                             asset="MSFT", environment="live")
    assert live.bots == [] and live.available_cash_eur is None
    assert live.aggregate_scope == "asset_filtered"
    assert live.aggregate_basis == "live_bot_rows"


def test_unspecified_environment_does_not_claim_one_environment_or_available_cash():
    data = project_portfolio(_owner_payload())
    assert data.aggregate_scope == "owner_all_environments"
    assert data.aggregate_basis == "selected_bot_rows"
    assert data.available_cash_scope == "unavailable"
    assert data.global_.cash_balance is None
    assert {bot.bot_id for bot in data.bots} == {31, 32, 33}


def test_nonempty_saved_pair_on_conflicted_or_unverified_row_is_not_certified():
    for reason in ("asset_identity_conflict", "unverified_ledger"):
        row = dict(_owner_payload()["bots"][1], **{reason: True})
        data = project_portfolio({"bots": [row]}, asset="BTC/EUR", environment="paper")
        assert data.bots[0].saved_pair == "BTC/EUR"
        assert data.bots[0].saved_pair_identity == "unknown"
        assert data.bots[0].cash_scope == "unavailable"


@pytest.mark.parametrize("missing_cash", [None, "unknown", True, float("nan"), float("inf"), -1])
@pytest.mark.parametrize("price_available", [False, True])
def test_missing_or_invalid_paper_cash_is_not_a_zero_ledger_fact(missing_cash,
                                                                   price_available):
    row = dict(_owner_payload()["bots"][0])
    row.update(price_available=price_available, position_value=200)
    if missing_cash is None:
        row.pop("cash")
    else:
        row["cash"] = missing_cash
    data = project_portfolio({"bots": [row]}, asset="MSFT", environment="paper")
    assert data.global_.cash_balance is None
    assert data.global_.total_equity is None
    assert data.valuation_available is False
    assert data.valuation_status != "available"
    assert data.global_.current_position_value == (200 if price_available else None)
    assert data.bots[0].cash_eur is None
    assert data.bots[0].cash_scope == "unavailable"
    assert data.bots[0].valuation_available is False
    assert data.bots[0].valuation_status == "missing_cash"
    assert data.bots[0].paper_cash_eur is None
    assert data.bots[0].position_qty == 3.5

    exact = project_portfolio({"bots": [row]}, asset="MSFT/USD", environment="paper")
    assert exact.pair_unverified_paper_facts == []


def test_explicit_zero_paper_cash_remains_a_known_single_bot_ledger_fact():
    row = dict(_owner_payload()["bots"][0], cash=0,
               price_available=True, position_value=200)
    data = project_portfolio({"bots": [row]}, asset="MSFT", environment="paper")
    assert data.global_.cash_balance == 0
    assert data.bots[0].cash_eur == 0
    assert data.bots[0].cash_scope == "single_paper_bot_ledger"
    assert data.global_.total_equity == 200
    assert data.valuation_status == data.bots[0].valuation_status == "available"


def test_actual_adapter_read_executor_and_next_sdk_input_preserve_fact_scope():
    adapter = object.__new__(PortfolioToolAdapter)
    class Repo:
        async def get_portfolio_intelligence_context(self, user_id):
            assert user_id == 17
            return _owner_payload()
    adapter.repository = Repo()

    class Reads:
        async def execute_tool(self, **kwargs):
            selector = kwargs["selector"]
            produced = await adapter.execute(user_id=kwargs["user_id"],
                                             asset=selector.get("asset"),
                                             quote_currency=selector.get("quote_currency"),
                                             environment=selector.get("environment"))
            assert produced["summary"]["aggregate_scope"] == "asset_filtered"
            assert produced["summary"]["aggregate_basis"] == "paper_bot_ledgers"
            assert produced["summary"]["available_cash_scope"] == "unavailable"
            return SimpleNamespace(success=True, availability="available",
                freshness_status="unknown", source=produced["source"],
                asset=produced["asset"], result=produced["data"],
                error_codes=[], as_of=produced["as_of"])

    reader = FinnResponsesReadExecutor(session=object(), user_id=17, run_id="synthetic-run")
    reader.reads = Reads()
    class Responses:
        def __init__(self): self.requests=[]
        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return SimpleNamespace(id="select", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="read-1",
                        name="get_portfolio_and_exposure",
                        arguments=json.dumps({"asset":"MSFT", "environment":"paper"}))])
            return SimpleNamespace(id="answer", status="completed", output_text="Bron gelezen.", output=[])
    responses=Responses()
    asyncio.run(FinnResponsesLoop(
        client=SimpleNamespace(responses=responses), executor=reader,
        catalog=FinnResponsesToolCatalog()).run(
            message="Wat zegt mijn Paper-botkas voor dit aandeel?", instructions="Lees de bron.",
            model_led_coach=True))
    sdk_input=responses.requests[1]["input"]
    output=json.loads(next(item["output"] for item in sdk_input
                           if item.get("type")=="function_call_output"))
    item=next(row for row in output["results"] if row["scope"]=="read_portfolio")
    data=item["data"]
    assert item["aggregate_scope"]==data["aggregate_scope"]=="asset_filtered"
    assert item["aggregate_basis"]==data["aggregate_basis"]=="paper_bot_ledgers"
    assert data["global"]["cash_balance"]==137
    assert data["available_cash_eur"] is None
    assert data["bots"][0]["saved_pair"] is None
    assert data["bots"][0]["saved_pair_identity"]=="unknown"
    assert data["bots"][0]["cash_scope"]=="single_paper_bot_ledger"
    assert "account-wide total" not in output.get("evidence_boundary", "")
    assert "CURRENT valuation pair" not in output.get("evidence_boundary", "")
    buffer=DiagnosticCallBuffer(17,"synthetic-conversation","synthetic-run","synthetic-lease")
    buffer.request({"model":"synthetic", "input":sdk_input})
    assert buffer.incomplete is None


@pytest.mark.parametrize("tool_name,inputs", [
    ("get_profile_portfolio_and_bots", {"asset": "MSFT", "environment": "paper"}),
    ("get_personal_asset_outlook", {"asset": "MSFT"}),
])
def test_shared_composite_reads_receive_same_owner_portfolio_scope(tool_name, inputs):
    adapter = object.__new__(PortfolioToolAdapter)

    class Repo:
        async def get_portfolio_intelligence_context(self, user_id):
            assert user_id == 17
            return _owner_payload()

    adapter.repository = Repo()
    catalog = FinnResponsesToolCatalog()
    reader = FinnResponsesReadExecutor(session=object(), user_id=17, run_id="synthetic-run")

    class Reads:
        async def execute_tool(self, **kwargs):
            if kwargs["tool_name"] == "read_portfolio":
                produced = await adapter.execute(user_id=kwargs["user_id"],
                    asset=kwargs["selector"].get("asset"),
                    quote_currency=kwargs["selector"].get("quote_currency"),
                    environment=kwargs["selector"].get("environment"))
                return SimpleNamespace(success=True, availability="available",
                    freshness_status="unknown", source=produced["source"],
                    asset=produced["asset"], result=produced["data"],
                    error_codes=[], as_of=produced["as_of"])
            return SimpleNamespace(success=False, availability="unavailable",
                freshness_status="unknown", source="synthetic_empty_read",
                asset=None, result=None, error_codes=["no_fixture"], as_of=None)

    reader.reads = Reads()
    call = FinnResponsesToolCall(tool_name, None, inputs,
        catalog.read_tools[tool_name], (), ())
    result = asyncio.run(reader(call))
    portfolio = next(row for row in result["results"] if row["scope"] == "read_portfolio")
    data = portfolio["data"]
    assert portfolio["submitted_read_selector"] == {"environment": "paper"}
    assert portfolio["aggregate_scope"] == data["aggregate_scope"] == "owner_environment"
    assert portfolio["aggregate_basis"] == data["aggregate_basis"] == "paper_bot_ledgers"
    assert data["global"]["cash_balance"] == 378
    assert data["available_cash_eur"] is None
    assert {bot["bot_id"]: bot["cash_scope"] for bot in data["bots"]} == {
        31: "single_paper_bot_ledger", 32: "single_paper_bot_ledger"}


def test_main_instructions_do_not_certify_saved_bot_pair_from_catalog_price_unit():
    instructions=FinnResponsesFrontDoor._model_led_instructions("nl")
    assert "AAPL/USD names that same USD-priced stock" not in instructions
    assert "catalog-denominated pair has a verified instrument" not in instructions
