from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from sqlalchemy import create_engine, text

from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.services.finn_v2_tool_adapters.portfolio_tool_adapter import PortfolioToolAdapter
from backend.services.portfolio_overview_service import project_portfolio
from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
from backend.services.finn_v2_reasoning_context_service import FinnV2ReasoningContextService
from backend.services.finn_v2_json_safety import to_json_safe
from backend.services.finn_live_diagnostic_sdk import DiagnosticCallBuffer, _safe_json
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog, FinnResponsesToolError
from backend.services.finn_v2_responses_loop import FinnResponsesLoop


class _PortfolioRepository:
    def __init__(self):
        self.user_ids: list[int] = []

    async def get_portfolio_intelligence_context(self, user_id: int):
        self.user_ids.append(user_id)
        return {
            "global": {"total_equity": 99999},
            "bots": [
                {
                    "bot_id": 1,
                    "name": "ETH plan",
                    "symbol": "ETH",
                    "strategy_id": 22,
                    "strategy_name": "ETH fixed DCA",
                    "setup_id": 11,
                    "setup_name": "ETH weekly setup",
                    "mode": "manual",
                    "cash": 100.0,
                    "invested": 200.0,
                    "position_value": 250.0,
                    "realized_pnl": 15.0,
                    "budget_total": 400.0,
                    "equity": 350.0,
                    "is_active": True,
                    "is_live": False,
                },
                {
                    "bot_id": 2,
                    "name": "BTC plan",
                    "symbol": "BTC",
                    "cash": 50.0,
                    "invested": 75.0,
                    "position_value": 80.0,
                    "realized_pnl": -2.0,
                    "budget_total": 125.0,
                    "equity": 130.0,
                    "is_active": False,
                    "is_live": False,
                },
            ],
        }


def _adapter():
    adapter = object.__new__(PortfolioToolAdapter)
    adapter.repository = _PortfolioRepository()
    return adapter


def test_portfolio_adapter_keeps_owner_scope_and_filters_only_the_existing_ledger():
    adapter = _adapter()

    result = asyncio.run(adapter.execute(user_id=17, asset="eth"))

    assert adapter.repository.user_ids == [17]
    assert result["asset"] == "ETH"
    assert {key: result["summary"][key] for key in (
        "title", "total_equity", "bot_count", "requested_asset",
    )} == {
        "title": "portfolio",
        "total_equity": 350.0,
        "bot_count": 1,
        "requested_asset": "ETH",
    }
    assert result["summary"]["read_at_amsterdam"].endswith((" CET", " CEST"))
    assert result["summary"]["valuation_as_of_amsterdam"].endswith((" CET", " CEST"))
    assert result["data"].global_.dict() == {
        "currency": "EUR",
        "total_equity": 350.0,
        "cash_balance": 100.0,
        "invested_value": 200.0,
        "current_position_value": 250.0,
        "realized_pnl": 15.0,
        "unrealized_pnl": 50.0,
        "total_budget_limit": 400.0,
        "allocations_pct": {"Cash": 28.57, "ETH": 71.43},
    }
    assert [bot.symbol for bot in result["data"].bots] == ["ETH"]
    assert result["data"].bots[0].budget_total_eur == 400.0
    assert result["data"].bots[0].strategy_name == "ETH fixed DCA"
    assert result["data"].bots[0].setup_name == "ETH weekly setup"
    assert result["data"].bots[0].mode == "manual"
    assert to_json_safe(result["data"])["bots"][0]["budget_total_eur"] == 400.0
    facts = FinnV2ReasoningContextService(session=object())._sanitize_facts(
        result["data"].dict(by_alias=True), "read_portfolio",
    )
    assert facts["bots"][0]["strategy_name"] == "ETH fixed DCA"
    assert facts["bots"][0]["mode"] == "manual"
    assert facts["valuation_status"] == "available"
    assert result["data"].covered_scopes == [
        "paper_bot_portfolio_valuation", "budget", "exposure",
    ]
    assert result["data"].excluded_scopes == [
        "broker_account_total", "trade_transaction_history", "tax_records", "tax_calculations",
    ]


def test_portfolio_adapter_returns_the_full_existing_owner_ledger_without_a_filter():
    adapter = _adapter()

    result = asyncio.run(adapter.execute(user_id=17))

    assert result["asset"] is None
    assert result["summary"]["bot_count"] == 2
    assert result["data"].global_.total_equity == 480.0
    assert {bot.symbol for bot in result["data"].bots} == {"ETH", "BTC"}
    assert {bot.name: bot.budget_total_eur for bot in result["data"].bots} == {
        "ETH plan": 400.0,
        "BTC plan": 125.0,
    }


def test_saved_bot_pair_selector_keeps_exact_owner_market_and_mode():
    adapter = _adapter()

    async def owner_rows(user_id):
        assert user_id == 17
        return {"bots": [
            {"bot_id": 1, "name": "EUR Paper", "symbol": "BTC", "saved_pair": "BTC/EUR",
             "is_live": False, "is_active": False, "mode": "manual", "budget_total": 400},
            {"bot_id": 2, "name": "USDT Paper", "symbol": "BTC", "saved_pair": "BTC/USDT",
             "is_live": False, "is_active": True, "mode": "automatic", "budget_total": 500},
            {"bot_id": 3, "name": "EUR Live", "symbol": "BTC", "saved_pair": "BTC/EUR",
             "is_live": True, "is_active": True, "mode": "automatic", "budget_total": 600},
            {"bot_id": 4, "name": "Unbound Paper", "symbol": "BTC", "saved_pair": None,
             "is_live": False, "is_active": False, "mode": "manual", "budget_total": 100},
        ]}

    adapter.repository.get_portfolio_intelligence_context = owner_rows
    paper = asyncio.run(adapter.execute(user_id=17, asset="BTC/EUR", environment="paper"))
    assert [(bot.name, bot.saved_pair, bot.is_live) for bot in paper["data"].bots] == [
        ("EUR Paper", "BTC/EUR", False),
    ]
    assert paper["summary"]["bot_count"] == 1
    bare = asyncio.run(adapter.execute(user_id=17, asset="BTC", environment="paper"))
    assert {bot.name for bot in bare["data"].bots} == {
        "EUR Paper", "USDT Paper", "Unbound Paper",
    }
    live = project_portfolio(asyncio.run(owner_rows(17)), asset="BTC/EUR", environment="live")
    assert [bot.name for bot in live.bots] == ["EUR Live"]
    with pytest.raises(LookupError, match="portfolio_pair_conflict"):
        asyncio.run(adapter.execute(user_id=17, asset="BTC/EUR", quote_currency="USDT",
                                    environment="paper"))


def test_saved_bot_catalog_normalizes_exact_pair_before_owner_read():
    catalog = FinnResponsesToolCatalog()
    offered = next(item for item in catalog.definitions() if item["name"] == "get_saved_bots")
    assert "quote_currency" in offered["parameters"]["properties"]
    call = catalog.validate("get_saved_bots", {
        "asset": "BTC/EUR", "timeframe": None, "selection_scope": "single_subject",
        "environment": "paper", "quote_currency": None,
    })
    assert call.inputs == {"asset": "BTC", "quote_currency": "EUR", "environment": "paper"}
    with pytest.raises(FinnResponsesToolError, match="portfolio_pair_conflict"):
        catalog.validate("get_saved_bots", {"asset": "BTC/EUR", "quote_currency": "USDT"})


def test_exact_pair_unknown_market_identity_is_not_an_attested_empty_inventory():
    payload = {"bots": [{"bot_id": 1, "name": "Legacy BTC Paper", "symbol": "BTC",
                        "saved_pair": None, "is_live": False, "is_active": False}]}
    selected = project_portfolio(payload, asset="BTC/EUR", environment="paper")
    assert selected.bots == []
    assert selected.valuation_status == "saved_pair_identity_incomplete"
    assert selected.pair_match_completeness == "unknown_marketless_owner_rows"
    assert project_portfolio({"bots": []}, asset="BTC/EUR", environment="paper").valuation_status == "empty"


def test_marketless_paper_base_facts_survive_exact_pair_filter_without_pair_claim():
    payload = {"bots": [
        {"bot_id": 1, "name": "Base Paper", "symbol": "AAPL", "saved_pair": None,
         "is_live": False, "is_active": True, "portfolio_initialized": True,
         "unverified_ledger": False, "cash": 80, "qty": 2, "invested": 100,
         "price_available": False},
        {"bot_id": 2, "symbol": "AAPL", "saved_pair": None,
         "is_live": True, "is_active": False, "cash": None, "qty": 0},
        {"bot_id": 3, "symbol": "BTC", "saved_pair": None,
         "is_live": False, "is_active": True, "cash": 900, "qty": 10},
    ]}
    selected = project_portfolio(payload, asset="AAPL/USD", environment="paper")
    assert selected.bots == [] and selected.global_.cash_balance is None
    assert selected.pair_match_completeness == "unknown_marketless_owner_rows"
    assert [(fact.bot_id, fact.base_asset, fact.cash_eur, fact.position_qty,
             fact.pair_identity) for fact in selected.pair_unverified_paper_facts] == [
                 (1, "AAPL", 80, 2, "unknown")]
    encoded = json.dumps({"results": [{"scope": "read_portfolio", "status": "completed",
                           "data": to_json_safe(selected)}]})
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    buffer.request({"model": "synthetic", "input": "read"})
    buffer.request({"model": "synthetic", "input": [{
        "type": "function_call_output", "call_id": "c", "output": encoded}]})
    assert buffer.incomplete is None and len(buffer.events) == 2
    assert _safe_json({"kind": "server_result", "responses_exchange": {"tool_trace": [
        {"result": {"results": [{"scope": "read_portfolio", "data": to_json_safe(selected)}]}}
    ]}})["responses_exchange"]["tool_trace"][0]["result"]["results"][0]["data"]["pair_unverified_paper_facts"][0]["cash_eur"] == 80


@pytest.mark.parametrize("change", [
    {"is_live": True}, {"portfolio_initialized": False}, {"unverified_ledger": True},
    {"asset_identity_conflict": True}, {"cash": float("nan")},
    {"qty": float("inf")}, {"saved_pair": "AAPL/EUR"},
    {"cash": True}, {"qty": "2"},
])
def test_pair_unverified_paper_facts_require_own_verified_ledger(change):
    row = {"bot_id": 1, "symbol": "AAPL", "saved_pair": None,
           "is_live": False, "portfolio_initialized": True,
           "unverified_ledger": False, "cash": 80, "qty": 2}
    row.update(change)
    selected = project_portfolio({"bots": [row]}, asset="AAPL/USD", environment="paper")
    assert selected.pair_unverified_paper_facts == []


@pytest.mark.parametrize("marketless", [False, True])
def test_saved_pair_owner_projection_reaches_actual_next_sdk_request(marketless):
    adapter = _adapter()
    requested_pair = "AAPL/USD" if marketless else "BTC/EUR"

    async def owner_rows(user_id):
        assert user_id == 17
        if marketless:
            return {"bots": [
                {"bot_id": 1, "symbol": "AAPL", "saved_pair": None,
                 "is_live": False, "portfolio_initialized": True,
                 "unverified_ledger": False, "cash": 80, "qty": 2},
                {"bot_id": 2, "symbol": "AAPL", "saved_pair": None,
                 "is_live": True, "portfolio_initialized": True,
                 "cash": 900, "qty": 10},
            ]}
        return {"bots": [
            {"bot_id": 1, "name": "EUR Paper", "symbol": "BTC", "saved_pair": "BTC/EUR",
             "is_live": False, "is_active": False},
            {"bot_id": 2, "name": "USDT Paper", "symbol": "BTC", "saved_pair": "BTC/USDT",
             "is_live": False, "is_active": True},
        ]}

    adapter.repository.get_portfolio_intelligence_context = owner_rows

    async def execute(call):
        result = await adapter.execute(user_id=17, **call.inputs)
        return {"status": "completed", "results": [{
            "scope": "read_portfolio", "status": "completed",
            "data": to_json_safe(result["data"]), "summary": result["summary"],
        }]}

    class _Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return SimpleNamespace(id="select", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="pair-1", name="get_saved_bots",
                                    arguments=json.dumps({"asset": requested_pair, "timeframe": None,
                                                          "selection_scope": "single_subject",
                                                          "environment": "paper"}))])
            return SimpleNamespace(id="answer", status="completed", output_text="Gelezen.", output=[])

    responses = _Responses()
    asyncio.run(FinnResponsesLoop(
        client=SimpleNamespace(responses=responses), executor=execute,
    ).run(message=f"Welke {requested_pair} Paper bot heb ik?", instructions="Lees de bron.", model_led_coach=True))
    output = next(item["output"] for item in responses.requests[1]["input"]
                  if item.get("type") == "function_call_output")
    sdk = json.loads(output)
    if marketless:
        facts = sdk["results"][0]["data"]
        assert facts["bots"] == [] and facts["global"]["cash_balance"] is None
        assert facts["pair_unverified_paper_facts"] == [{
            "bot_id": 1, "base_asset": "AAPL", "pair_identity": "unknown",
            "fact_scope": "single_paper_bot_ledger",
            "cash_eur": 80, "position_qty": 2,
        }]
        return
    assert [bot["name"] for bot in sdk["results"][0]["data"]["bots"]] == ["EUR Paper"]
    assert sdk["results"][0]["data"]["bots"][0]["saved_pair"] == "BTC/EUR"


def test_repository_attests_saved_market_pair_without_relabeling_conflicting_ledger():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE bot_configs (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, strategy_id INTEGER, is_active INTEGER, is_live INTEGER, mode TEXT, budget_total_eur REAL, budget_daily_limit_eur REAL, risk_profile TEXT, market_id INTEGER, broker_connection_id INTEGER, broker_credential_version INTEGER)"))
        connection.execute(text("CREATE TABLE strategies (id INTEGER, user_id INTEGER, setup_id INTEGER, name TEXT, market_id INTEGER, symbol TEXT)"))
        connection.execute(text("CREATE TABLE setups (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, market_id INTEGER)"))
        connection.execute(text("CREATE TABLE trading_markets (id INTEGER, asset_symbol TEXT, quote_currency TEXT)"))
        connection.execute(text("CREATE TABLE bot_portfolios (user_id INTEGER, bot_id INTEGER, symbol TEXT, cash_eur REAL, position_qty REAL, invested_eur REAL, avg_entry REAL, realized_pnl_eur REAL)"))
        connection.execute(text("CREATE TABLE portfolio_unverified_paper_bots (user_id INTEGER, bot_id INTEGER)"))
        connection.execute(text("CREATE TABLE bot_ledger (user_id INTEGER, bot_id INTEGER, entry_type TEXT, valuation_version INTEGER)"))
        connection.execute(text("CREATE TABLE asset_catalog (symbol TEXT, quote_currency TEXT)"))
        connection.execute(text("INSERT INTO trading_markets VALUES (1,'BTC','EUR'),(2,'BTC','USDT')"))
        connection.execute(text("INSERT INTO bot_configs VALUES (1,17,'EUR Paper','BTC',11,0,0,'manual',400,0,'balanced',1,NULL,NULL),(2,17,'USDT Paper','BTC',NULL,1,0,'manual',500,0,'balanced',2,NULL,NULL),(3,17,'EUR Live','BTC',NULL,1,1,'manual',600,0,'balanced',1,NULL,NULL),(4,99,'Foreign EUR','BTC',NULL,1,0,'manual',100,0,'balanced',1,NULL,NULL),(5,17,'Conflicted ledger','ETH',15,1,0,'manual',200,0,'balanced',1,NULL,NULL),(6,17,'Parent pair conflict','BTC',16,1,0,'manual',250,0,'balanced',1,NULL,NULL)"))
        connection.execute(text("INSERT INTO strategies VALUES (11,17,101,'EUR plan',1,'BTC/EUR'),(15,17,105,'Conflict plan',2,'BTC'),(16,17,106,'Wrong strategy market',2,'BTC')"))
        connection.execute(text("INSERT INTO setups VALUES (101,17,'EUR setup','BTC/EUR',1),(105,17,'Wrong setup','ETH',2),(106,17,'EUR setup under wrong strategy','BTC',1)"))
        connection.execute(text("INSERT INTO bot_portfolios VALUES (5,17,'ETH',100,2,100,50,0)"))

        class _Session:
            async def execute(self, query, parameters):
                return connection.execute(query, parameters)

        repository = BotRepository(_Session())
        repository.get_valuatable_market_prices = AsyncMock(return_value={})
        repository.get_valuatable_exact_market_prices = AsyncMock(return_value={})
        repository.get_portfolio_fx_rates = AsyncMock(return_value={})
        payload = asyncio.run(repository.get_portfolio_intelligence_context(17))
        assert project_portfolio(payload, asset="BTC/EUR", environment="paper").bots[0].market_id == 1
        connection.execute(text("UPDATE strategies SET symbol='ETH' WHERE id=11 AND user_id=17"))
        conflict = asyncio.run(repository.get_portfolio_intelligence_context(17))
        assert project_portfolio(conflict, asset="BTC/EUR", environment="paper").bots[0].market_id is None
    assert len(payload["bots"]) == 5
    paper = project_portfolio(payload, asset="BTC/EUR", environment="paper")
    assert [bot.name for bot in paper.bots] == ["EUR Paper", "Conflicted ledger", "Parent pair conflict"]
    assert paper.bots[0].saved_pair == "BTC/EUR"
    assert paper.bots[0].linked_plan_pair_status == "verified"
    assert paper.bots[0].operational_status == "paused"
    assert paper.bots[1].valuation_status == "asset_identity_conflict"
    assert paper.bots[1].linked_plan_pair_status == "conflict"
    assert paper.bots[1].setup_name == "Wrong setup"
    assert paper.bots[1].position_qty is None
    assert paper.bots[1].cash_eur is None
    assert paper.bots[2].linked_plan_pair_status == "conflict"
    assert paper.bots[2].valuation_status == "asset_identity_conflict"
    assert [bot.name for bot in project_portfolio(payload, asset="BTC/USDT", environment="paper").bots] == ["USDT Paper"]
    assert [bot.name for bot in project_portfolio(payload, asset="BTC/EUR", environment="live").bots] == ["EUR Live"]
    engine.dispose()


def test_portfolio_context_keeps_named_bot_beyond_first_eight_rows():
    facts = FinnV2ReasoningContextService(session=object())._sanitize_facts({
        "global": {},
        "bots": [{"bot_id": index, "name": f"Bot {index}", "mode": "manual"}
                 for index in range(20)],
    }, "read_portfolio")

    assert len(facts["bots"]) == 20
    assert facts["bots"][-1]["name"] == "Bot 19"


def test_portfolio_repository_keeps_saved_asset_for_bot_without_linked_strategy():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE bot_configs (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, strategy_id INTEGER, is_active INTEGER, is_live INTEGER, mode TEXT, budget_total_eur REAL, budget_daily_limit_eur REAL, risk_profile TEXT, market_id INTEGER, broker_connection_id INTEGER, broker_credential_version INTEGER)"))
        connection.execute(text("CREATE TABLE strategies (id INTEGER, user_id INTEGER, setup_id INTEGER, name TEXT, market_id INTEGER, symbol TEXT)"))
        connection.execute(text("CREATE TABLE setups (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, market_id INTEGER)"))
        connection.execute(text("CREATE TABLE bot_portfolios (user_id INTEGER, bot_id INTEGER, symbol TEXT, cash_eur REAL, position_qty REAL, invested_eur REAL, avg_entry REAL, realized_pnl_eur REAL)"))
        connection.execute(text("CREATE TABLE portfolio_unverified_paper_bots (user_id INTEGER, bot_id INTEGER)"))
        connection.execute(text("CREATE TABLE bot_ledger (user_id INTEGER, bot_id INTEGER, entry_type TEXT, valuation_version INTEGER)"))
        connection.execute(text("CREATE TABLE trading_markets (id INTEGER, asset_symbol TEXT, quote_currency TEXT)"))
        connection.execute(text("CREATE TABLE asset_catalog (symbol TEXT, quote_currency TEXT)"))
        connection.execute(text("INSERT INTO bot_configs VALUES (1, 17, 'Apple Paper', 'AAPL', NULL, 1, 0, 'manual', 110, 0, 'balanced', NULL, NULL, NULL)"))
        connection.execute(text("INSERT INTO bot_portfolios VALUES (99, 1, 'AAPL', 900, 0, 0, 0, 0)"))

        class _Session:
            async def execute(self, query, parameters):
                return connection.execute(query, parameters)

        repository = BotRepository(_Session())
        repository.get_valuatable_market_prices = AsyncMock(return_value={})
        repository.get_portfolio_fx_rates = AsyncMock(return_value={})
        context = asyncio.run(repository.get_portfolio_intelligence_context(17))

    assert len(context["bots"]) == 1
    assert context["bots"][0]["symbol"] == "AAPL"
    assert context["bots"][0]["mode"] == "manual"
    assert context["bots"][0]["strategy_name"] is None
    assert context["bots"][0]["portfolio_initialized"] is False
    engine.dispose()


def test_native_usdt_quote_is_not_reported_as_eur_portfolio_value():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE bot_configs (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, strategy_id INTEGER, is_active INTEGER, is_live INTEGER, mode TEXT, budget_total_eur REAL, budget_daily_limit_eur REAL, risk_profile TEXT, market_id INTEGER, broker_connection_id INTEGER, broker_credential_version INTEGER)"))
        connection.execute(text("CREATE TABLE strategies (id INTEGER, user_id INTEGER, setup_id INTEGER, name TEXT, market_id INTEGER, symbol TEXT)"))
        connection.execute(text("CREATE TABLE setups (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, market_id INTEGER)"))
        connection.execute(text("CREATE TABLE bot_portfolios (user_id INTEGER, bot_id INTEGER, symbol TEXT, cash_eur REAL, position_qty REAL, invested_eur REAL, avg_entry REAL, realized_pnl_eur REAL)"))
        connection.execute(text("CREATE TABLE portfolio_unverified_paper_bots (user_id INTEGER, bot_id INTEGER)"))
        connection.execute(text("CREATE TABLE bot_ledger (user_id INTEGER, bot_id INTEGER, entry_type TEXT, valuation_version INTEGER)"))
        connection.execute(text("CREATE TABLE trading_markets (id INTEGER, asset_symbol TEXT, quote_currency TEXT)"))
        connection.execute(text("INSERT INTO bot_configs VALUES (1, 17, 'ETH Paper', 'ETH', NULL, 1, 0, 'manual', 500, 0, 'balanced', NULL, NULL, NULL)"))
        connection.execute(text("INSERT INTO bot_portfolios VALUES (17, 1, 'ETH', 100, 1, 2000, 2000, 0)"))

        class _Session:
            async def execute(self, query, parameters):
                return connection.execute(query, parameters)

        repository = BotRepository(_Session())
        repository.get_valuatable_market_prices = AsyncMock(return_value={"ETH": {"price": 2500.0, "observed_at": datetime.now(timezone.utc), "quote_currency": "USDT"}})
        repository.get_asset_quote_currencies = AsyncMock(return_value={"ETH": "USDT"})
        repository.get_portfolio_fx_rates = AsyncMock(return_value={})
        context = asyncio.run(repository.get_portfolio_intelligence_context(17))

    assert context["bots"][0]["price_available"] is False
    assert context["bots"][0]["price_quote_currency"] == "USDT"
    assert context["bots"][0]["position_value"] is None
    assert context["global"]["total_equity"] is None
    assert project_portfolio(context, environment="paper").valuation_status == "missing_price"


def test_dated_usdt_fx_values_a_position_without_treating_usdt_as_eur():
    now = datetime.now(timezone.utc)
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE bot_configs (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, strategy_id INTEGER, is_active INTEGER, is_live INTEGER, mode TEXT, budget_total_eur REAL, budget_daily_limit_eur REAL, risk_profile TEXT, market_id INTEGER, broker_connection_id INTEGER, broker_credential_version INTEGER)"))
        connection.execute(text("CREATE TABLE strategies (id INTEGER, user_id INTEGER, setup_id INTEGER, name TEXT, market_id INTEGER, symbol TEXT)"))
        connection.execute(text("CREATE TABLE setups (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, market_id INTEGER)"))
        connection.execute(text("CREATE TABLE bot_portfolios (user_id INTEGER, bot_id INTEGER, symbol TEXT, cash_eur REAL, position_qty REAL, invested_eur REAL, avg_entry REAL, realized_pnl_eur REAL)"))
        connection.execute(text("CREATE TABLE portfolio_unverified_paper_bots (user_id INTEGER, bot_id INTEGER)"))
        connection.execute(text("CREATE TABLE bot_ledger (user_id INTEGER, bot_id INTEGER, entry_type TEXT, valuation_version INTEGER)"))
        connection.execute(text("CREATE TABLE trading_markets (id INTEGER, asset_symbol TEXT, quote_currency TEXT)"))
        connection.execute(text("INSERT INTO bot_configs VALUES (1, 17, 'ETH Paper', 'ETH', NULL, 1, 0, 'manual', 500, 0, 'balanced', NULL, NULL, NULL)"))
        connection.execute(text("INSERT INTO bot_portfolios VALUES (17, 1, 'ETH', 100, 1, 2000, 2000, 0)"))

        class _Session:
            async def execute(self, query, parameters=None):
                return connection.execute(query, parameters or {})

        repository = BotRepository(_Session())
        repository.get_valuatable_market_prices = AsyncMock(return_value={"ETH": {"price": 2500.0, "observed_at": now, "quote_currency": "USDT"}})
        repository.get_asset_quote_currencies = AsyncMock(return_value={"ETH": "USDT"})
        repository.get_portfolio_fx_rates = AsyncMock(return_value={
            "USDT": {"eur_per_unit": 0.8, "observed_at": now},
        })
        context = asyncio.run(repository.get_portfolio_intelligence_context(17))

    bot = context["bots"][0]
    assert bot["position_value"] == 2000.0
    assert bot["equity"] == 2100.0
    assert bot["fx_eur_per_unit"] == 0.8
    projected = project_portfolio(context, environment="paper")
    assert projected.global_.total_equity == 2100.0
    assert projected.bots[0].fx_eur_per_unit == 0.8
    engine.dispose()
    engine.dispose()


def test_old_eur_quote_is_not_reported_as_current_value():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE bot_configs (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, strategy_id INTEGER, is_active INTEGER, is_live INTEGER, mode TEXT, budget_total_eur REAL, budget_daily_limit_eur REAL, risk_profile TEXT, market_id INTEGER, broker_connection_id INTEGER, broker_credential_version INTEGER)"))
        connection.execute(text("CREATE TABLE strategies (id INTEGER, user_id INTEGER, setup_id INTEGER, name TEXT, market_id INTEGER, symbol TEXT)"))
        connection.execute(text("CREATE TABLE setups (id INTEGER, user_id INTEGER, name TEXT, symbol TEXT, market_id INTEGER)"))
        connection.execute(text("CREATE TABLE bot_portfolios (user_id INTEGER, bot_id INTEGER, symbol TEXT, cash_eur REAL, position_qty REAL, invested_eur REAL, avg_entry REAL, realized_pnl_eur REAL)"))
        connection.execute(text("CREATE TABLE portfolio_unverified_paper_bots (user_id INTEGER, bot_id INTEGER)"))
        connection.execute(text("CREATE TABLE bot_ledger (user_id INTEGER, bot_id INTEGER, entry_type TEXT, valuation_version INTEGER)"))
        connection.execute(text("CREATE TABLE trading_markets (id INTEGER, asset_symbol TEXT, quote_currency TEXT)"))
        connection.execute(text("INSERT INTO bot_configs VALUES (1, 17, 'EUR Paper', 'BTCEUR', NULL, 1, 0, 'manual', 500, 0, 'balanced', NULL, NULL, NULL)"))
        connection.execute(text("INSERT INTO bot_portfolios VALUES (17, 1, 'BTCEUR', 100, 1, 2000, 2000, 0)"))

        class _Session:
            async def execute(self, query, parameters):
                return connection.execute(query, parameters)

        repository = BotRepository(_Session())
        repository.get_valuatable_market_prices = AsyncMock(return_value={"BTCEUR": {"price": 2500.0, "observed_at": datetime.now(timezone.utc) - timedelta(days=3)}})
        repository.get_asset_quote_currencies = AsyncMock(return_value={"BTCEUR": "EUR"})
        repository.get_portfolio_fx_rates = AsyncMock(return_value={})
        context = asyncio.run(repository.get_portfolio_intelligence_context(17))

    assert context["bots"][0]["price_available"] is False
    assert context["global"]["total_equity"] is None
    engine.dispose()


def test_empty_portfolio_has_no_fabricated_allocation_and_keeps_currency():
    adapter = _adapter()

    async def empty(_user_id):
        return {"bots": []}

    adapter.repository.get_portfolio_intelligence_context = empty
    result = asyncio.run(adapter.execute(user_id=17))

    assert result["data"].global_.currency == "EUR"
    assert result["data"].global_.total_equity is None
    assert result["data"].global_.cash_balance is None
    assert result["data"].global_.allocations_pct == {}


def test_uninitialized_bot_portfolio_is_not_reported_as_zero_balance():
    adapter = _adapter()

    async def uninitialized(_user_id):
        return {"bots": [{
            "bot_id": 1, "name": "Paper", "symbol": "BTC", "cash": 0,
            "invested": 0, "position_value": 0, "equity": 0,
            "budget_total": 400, "portfolio_initialized": False,
            "is_active": True, "is_live": False,
        }]}

    adapter.repository.get_portfolio_intelligence_context = uninitialized
    result = asyncio.run(adapter.execute(user_id=17))

    assert result["data"].global_.total_equity is None
    assert result["data"].global_.cash_balance is None
    assert result["data"].global_.total_budget_limit == 400
    assert result["data"].bots[0].equity is None


def test_paper_and_live_cash_are_not_summed_as_one_spendable_balance():
    adapter = _adapter()

    async def mixed(_user_id):
        return {"bots": [
            {"bot_id": 1, "name": "Paper", "symbol": "ETH", "cash": 80,
             "position_value": 0, "invested": 0, "budget_total": 100,
             "portfolio_initialized": True, "price_available": True, "is_live": False},
            {"bot_id": 2, "name": "Live", "symbol": "BTC", "cash": 20,
             "position_value": 0, "invested": 0, "budget_total": 100,
             "portfolio_initialized": True, "price_available": True, "is_live": True},
        ]}

    adapter.repository.get_portfolio_intelligence_context = mixed
    result = asyncio.run(adapter.execute(user_id=17))
    assert result["data"].global_.cash_balance is None
    assert result["data"].global_.total_equity is None
    assert result["data"].bots[0].paper_cash_eur == 80
    assert result["data"].bots[1].paper_cash_eur is None


def test_live_only_ledger_delta_is_not_presented_as_exchange_equity():
    adapter = _adapter()

    async def live_only(_user_id):
        return {"bots": [{
            "bot_id": 2, "name": "Live", "symbol": "BTC", "cash": -100,
            "position_value": 100, "invested": 100, "equity": 0,
            "budget_total": 200, "portfolio_initialized": True,
            "price_available": True, "is_live": True,
        }]}

    adapter.repository.get_portfolio_intelligence_context = live_only
    result = asyncio.run(adapter.execute(user_id=17))
    assert result["data"].global_.cash_balance is None
    assert result["data"].global_.total_equity is None
    assert result["data"].bots[0].equity is None
    assert result["data"].global_.current_position_value == 100


def test_missing_position_price_does_not_become_zero_market_value():
    adapter = _adapter()

    async def unpriced(_user_id):
        return {"bots": [{
            "bot_id": 1, "name": "Paper", "symbol": "BTC", "cash": 100,
            "invested": 200, "position_value": 0, "equity": 100,
            "budget_total": 400, "portfolio_initialized": True,
            "price_available": False, "is_active": True, "is_live": False,
        }]}

    adapter.repository.get_portfolio_intelligence_context = unpriced
    result = asyncio.run(adapter.execute(user_id=17))

    assert result["data"].global_.cash_balance == 100
    assert result["data"].global_.invested_value == 200
    assert result["data"].global_.current_position_value is None
    assert result["data"].global_.total_equity is None
    assert result["data"].bots[0].equity is None


def test_portfolio_reports_read_time_separately_from_stale_position_price():
    adapter = _adapter()
    read_at = datetime(2026, 10, 3, 11, 0, tzinfo=timezone.utc)
    price_as_of = read_at - timedelta(days=2)

    async def priced(_user_id):
        return {"read_at": read_at, "bots": [{
            "bot_id": 1, "name": "Paper", "symbol": "BTC", "cash": 100,
            "qty": 0.01, "invested": 200, "position_value": 300,
            "budget_total": 1000, "portfolio_initialized": True,
            "price_available": True, "price_as_of": price_as_of,
            "is_active": True, "is_live": False,
        }]}

    adapter.repository.get_portfolio_intelligence_context = priced
    result = asyncio.run(adapter.execute(user_id=17))

    assert result["as_of"] == price_as_of
    assert result["data"].read_at == read_at
    assert result["data"].valuation_available is True
    assert result["data"].bots[0].price_as_of == price_as_of
    assert result["data"].global_.total_equity == 400
    assert result["data"].global_.total_budget_limit == 1000


def test_uninitialized_budget_has_read_time_but_no_valuation_date():
    adapter = _adapter()
    read_at = datetime(2026, 10, 3, 11, 0, tzinfo=timezone.utc)

    async def budget_only(_user_id):
        return {"read_at": read_at, "bots": [{
            "bot_id": 1, "name": "Paper", "symbol": "BTC", "cash": 0,
            "budget_total": 1000, "portfolio_initialized": False,
            "is_active": True, "is_live": False,
        }]}

    adapter.repository.get_portfolio_intelligence_context = budget_only
    result = asyncio.run(adapter.execute(user_id=17))

    assert result["as_of"] is None
    assert result["data"].read_at == read_at
    assert result["data"].valuation_available is False
    assert result["data"].global_.total_equity is None
    assert result["data"].global_.total_budget_limit == 1000


def test_portfolio_tool_dispatch_passes_only_the_contract_derived_asset_filter():
    captured = {}

    class _Adapter:
        async def execute(self, **kwargs):
            captured.update(kwargs)
            return {"data": {}}

    service = object.__new__(FinnV2ToolExecutionService)
    service.portfolio_adapter = _Adapter()

    asyncio.run(
        service._dispatch_tool(
            tool_name="read_portfolio",
            user_id=17,
            selector={"asset": "SOL", "user_id": 999},
            run=SimpleNamespace(),
            shared_state={},
        )
    )

    assert captured == {"user_id": 17, "asset": "SOL", "quote_currency": None,
                        "environment": None}
