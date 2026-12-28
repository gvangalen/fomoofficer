from types import SimpleNamespace
import asyncio
from dataclasses import dataclass
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock
import pytest

from backend.services.asset_catalog_service import AssetCatalogService
from backend.services.finn_v2_freshness_service import FinnV2FreshnessService
from backend.services.finn_v2_tool_redaction_service import FinnV2ToolRedactionService
from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
from backend.services import finn_v2_tool_execution_service as execution_module


def test_relation_cache_never_reuses_a_monday_plan_for_selected_friday_bot():
    state = {}
    service = FinnV2ToolExecutionService
    service._reset_relation_cache_for_selector({"asset": "BTC", "setup_id": 11}, state)
    state.update({"asset": "BTC", "setup": {"id": 11}, "strategy": {"id": 301}, "bot": {"id": 170}})
    service._reset_relation_cache_for_selector({"asset": "BTC", "setup_id": 12, "strategy_id": 311, "bot_id": 171}, state)
    assert not any(key in state for key in ("asset", "setup", "strategy", "bot"))
    state.update({"asset": "BTC", "setup": {"id": 12}, "strategy": {"id": 311}, "bot": {"id": 171}})
    service._reset_relation_cache_for_selector({"asset": "BTC", "setup_id": 12, "strategy_id": 311, "bot_id": 171}, state)
    assert state["setup"]["id"] == 12


def test_active_setup_caches_base_asset_and_preserves_requested_pair_scope():
    service = object.__new__(FinnV2ToolExecutionService)
    setup = {"id": 9, "setup_id": 9, "symbol": "BTC", "market_id": 19,
             "quote_currency": "EUR", "trading_pair": "BTC/EUR",
             "market_asset_symbol": "BTC", "market_active": True, "venue": "BINANCE"}
    async def resolve_setup(**_kwargs):
        assert _kwargs["asset"] == "BTC"
        return {"setup": setup, "resolution_source": "owner_setup"}
    async def project(**_kwargs):
        return {"data": {"symbol": "BTC", "pair": "BTC/EUR"}}
    service.resolver = SimpleNamespace(resolve_setup=resolve_setup)
    service.setup_adapter = SimpleNamespace(execute=project)
    shared = {}
    asyncio.run(service._dispatch_tool(
        tool_name="read_active_setup", user_id=7,
        selector={"asset": "BTC/EUR", "quote_currency": "EUR"},
        run=SimpleNamespace(workspace_hints_json={}, client_context_json={}),
        shared_state=shared,
    ))
    assert shared["asset"] == "BTC" and shared["_read_quote_currency"] == "EUR"


def test_inventory_exact_pair_keeps_marketless_parent_and_children_separately_unverified():
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter
    service = object.__new__(FinnV2ToolExecutionService)
    async def setups(_owner):
        return [dict(id=9, user_id=7, name="Base AAPL plan", symbol="AAPL",
                     market_id=None, timeframe="4H", quote_currency=None,
                     market_asset_symbol=None, market_active=None, venue=None)]
    async def strategies(_owner, _filters):
        return [dict(id=11, user_id=7, setup_id=9, name="Base AAPL strategy")]
    async def bots(_owner):
        return [dict(id=13, user_id=7, strategy_id=11, name="Base Paper bot",
                     is_live=False, mode="manual")]
    service.resolver = SimpleNamespace(
        setups=SimpleNamespace(get_user_setups=setups),
        strategies=SimpleNamespace(query_strategies=strategies),
        bots=SimpleNamespace(get_bot_configs=bots),
    )
    service.setup_inventory_adapter = SetupInventoryToolAdapter()
    result = asyncio.run(service._dispatch_tool(
        tool_name="read_saved_setup_inventory", user_id=7,
        selector={"asset": "AAPL", "quote_currency": "USD"},
        run=SimpleNamespace(id="owner-run", workspace_hints_json={}, client_context_json={}),
        shared_state={},
    ))["data"]
    assert result.setups == [] and result.setup_count == 0 and result.complete is False
    assert result.pair_match_completeness == "unknown_marketless_owner_rows"
    assert [(row["setup_id"], row["base_asset"], row["pair_identity"],
             row["linked_strategies"][0]["strategy_id"], row["linked_bots"][0]["bot_id"])
            for row in result.pair_unverified_setups] == [(9, "AAPL", "unknown", 11, 13)]
    narrowed = asyncio.run(service._dispatch_tool(
        tool_name="read_saved_setup_inventory", user_id=7,
        selector={"asset": "AAPL", "quote_currency": "USD", "timeframe": "1D"},
        run=SimpleNamespace(id="owner-run", workspace_hints_json={}, client_context_json={}),
        shared_state={},
    ))["data"]
    assert narrowed.pair_unverified_setups == []
    assert narrowed.setups == [] and narrowed.complete is True


def test_inventory_exact_pair_requires_stored_active_market_not_catalog_or_wrong_market():
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter
    service = object.__new__(FinnV2ToolExecutionService)
    rows = [
        dict(id=9, user_id=7, name="EUR", symbol="ETH", market_id=19,
             market_asset_symbol="ETH", quote_currency="EUR", market_active=True, venue="BINANCE"),
        dict(id=10, user_id=7, name="USDT", symbol="ETH", market_id=20,
             market_asset_symbol="ETH", quote_currency="USDT", market_active=True, venue="BINANCE"),
        dict(id=11, user_id=7, name="Wrong asset", symbol="ETH", market_id=21,
             market_asset_symbol="BTC", quote_currency="EUR", market_active=True, venue="BINANCE"),
    ]
    async def setups(_owner):
        return rows
    async def strategies(_owner, _filters):
        return []
    service.resolver = SimpleNamespace(
        setups=SimpleNamespace(get_user_setups=setups),
        strategies=SimpleNamespace(query_strategies=strategies),
        bots=SimpleNamespace(get_bot_configs=None),
    )
    service.setup_inventory_adapter = SetupInventoryToolAdapter()
    with pytest.raises(LookupError, match="inventory_market_identity_conflict"):
        asyncio.run(service._dispatch_tool(
            tool_name="read_saved_setup_inventory", user_id=7,
            selector={"asset": "ETH/EUR", "quote_currency": "EUR"},
            run=SimpleNamespace(id="owner-run", workspace_hints_json={}, client_context_json={}),
            shared_state={},
        ))
    rows.pop()
    result = asyncio.run(service._dispatch_tool(
        tool_name="read_saved_setup_inventory", user_id=7,
        selector={"asset": "ETH/EUR", "quote_currency": "EUR"},
        run=SimpleNamespace(id="owner-run", workspace_hints_json={}, client_context_json={}),
        shared_state={},
    ))["data"]
    assert [row["setup_id"] for row in result.setups] == [9]
    assert result.pair_match_completeness == "attested"
    assert result.pair_unverified_setups == []
    rows[0]["symbol"] = "ETH/EUR"
    slash = asyncio.run(service._dispatch_tool(
        tool_name="read_saved_setup_inventory", user_id=7,
        selector={"asset": "ETH/EUR", "quote_currency": "EUR"},
        run=SimpleNamespace(id="owner-run", workspace_hints_json={}, client_context_json={}),
        shared_state={},
    ))["data"]
    assert slash.setups[0]["symbol"] == "ETH"
    assert slash.setups[0]["pair"] == "ETH/EUR"


def test_saved_inventory_uses_owner_market_quote_not_catalog_price_unit():
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter
    service = object.__new__(FinnV2ToolExecutionService)
    async def setups(_owner):
        return [{"id": 9, "user_id": 7, "name": "AAPL EUR saved market", "symbol": "AAPL",
                 "market_id": 19, "market_asset_symbol": "AAPL", "market_active": True,
                 "quote_currency": "EUR", "venue": "BINANCE"}]
    service.resolver = SimpleNamespace(
        setups=SimpleNamespace(get_user_setups=setups),
        strategies=SimpleNamespace(query_strategies=AsyncMock(return_value=[])),
        bots=SimpleNamespace(get_bot_configs=AsyncMock(return_value=[])))
    service.setup_inventory_adapter = SetupInventoryToolAdapter()
    async def selected(quote):
        return (await service._dispatch_tool(
            tool_name="read_saved_setup_inventory", user_id=7,
            selector={"asset": "AAPL", "quote_currency": quote},
            run=SimpleNamespace(id="owner-run", workspace_hints_json={}, client_context_json={}),
            shared_state={}))['data']
    eur = asyncio.run(selected("EUR"))
    assert [row["pair"] for row in eur.setups] == ["AAPL/EUR"]
    assert eur.pair_match_completeness == "attested"
    usd = asyncio.run(selected("USD"))
    assert usd.setups == [] and usd.pair_unverified_setups == []


def test_inventory_adapter_without_coverage_never_calls_marketless_rows_complete():
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter
    result = asyncio.run(SetupInventoryToolAdapter().execute(
        setups=[], asset_filter="AAPL", quote_currency_filter="USD", complete=True,
        pair_unverified_setups=[{"id": 9, "symbol": "AAPL", "name": "Base only"}],
        pair_unverified_strategies=[], pair_unverified_bots=[]))['data']
    assert result.complete is False
    assert result.pair_match_completeness == "unknown_marketless_owner_rows"


def test_direct_pair_inventory_requires_typed_scope_all_parents_and_fetched_children():
    from backend.schemas.finn_v2_evidence_schema import InventoryReadCoverage, InventoryReadFilters
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter
    adapter = SetupInventoryToolAdapter()
    parent = {"id": 9, "user_id": 7, "symbol": "ETH", "market_id": 19,
              "market_asset_symbol": "ETH", "quote_currency": "EUR",
              "venue": "BINANCE", "market_active": True}
    coverage = InventoryReadCoverage(
        owner_user_id=7, run_id="owner-run", read_at=datetime.now(timezone.utc),
        filters=InventoryReadFilters(asset="ETH", quote_currency="EUR"),
        query_limit=200, source_head_count=1, heads_complete=True,
        strategies_complete=True, bots_complete=True)
    async def read(**changes):
        kwargs = dict(setups=[parent], asset_filter="ETH", quote_currency_filter="EUR",
                      strategies=[], bots=[], coverage=coverage, complete=True)
        kwargs.update(changes)
        return (await adapter.execute(**kwargs))["data"]
    positive = asyncio.run(read())
    assert positive.complete and positive.pair_match_completeness == "attested"
    coverage_only_wrong_child = asyncio.run(adapter.execute(
        setups=[parent], strategies=[{
            "id": 12, "setup_id": 9, "user_id": 7, "symbol": "ETH",
            "market_id": 20, "strategy_market_asset_symbol": "ETH",
            "strategy_market_quote_currency": "USDT", "strategy_market_venue": "BINANCE",
            "strategy_market_active": True}],
        bots=[], coverage=coverage, complete=True))['data']
    assert coverage_only_wrong_child.quote_currency_filter == "EUR"
    assert coverage_only_wrong_child.setups[0]["linked_strategies"][0]["pair_identity"] == "conflict"
    assert coverage_only_wrong_child.pair_match_completeness == "child_identity_conflict"
    assert coverage_only_wrong_child.complete is False
    coverage_only_marketless_child = asyncio.run(adapter.execute(
        setups=[parent], strategies=[{
            "id": 13, "setup_id": 9, "user_id": 7, "symbol": "ETH",
            "market_id": None}], bots=[], coverage=coverage, complete=True))['data']
    assert coverage_only_marketless_child.setups[0]["linked_strategies"][0]["pair_identity"] == "unknown"
    assert coverage_only_marketless_child.pair_match_completeness == "child_identity_unknown"
    assert coverage_only_marketless_child.complete is False
    for changes in ({"coverage": None}, {"strategies": None}, {"bots": None}):
        incomplete = asyncio.run(read(**changes))
        assert incomplete.complete is False
        assert incomplete.pair_match_completeness == "incomplete_source_coverage"
    wrong_parent = asyncio.run(read(setups=[{**parent, "quote_currency": "USDT"}]))
    assert wrong_parent.complete is False
    assert wrong_parent.pair_match_completeness == "parent_identity_conflict"
    assert wrong_parent.setups[0]["pair"] == "ETH/USDT"


def test_pair_inventory_keeps_child_amounts_with_independent_market_conflict_status():
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter
    service = object.__new__(FinnV2ToolExecutionService)
    parent = {"id": 9, "user_id": 7, "name": "ETH EUR", "symbol": "ETH",
              "market_id": 19, "market_asset_symbol": "ETH", "quote_currency": "EUR",
              "venue": "BINANCE", "market_active": True}
    strategies = [
        {"id": 11, "setup_id": 9, "user_id": 7, "name": "EUR strategy",
         "symbol": "ETH", "market_id": 19, "strategy_market_asset_symbol": "ETH",
         "strategy_market_quote_currency": "EUR", "strategy_market_venue": "BINANCE",
         "strategy_market_active": True, "base_amount": 120},
        {"id": 12, "setup_id": 9, "user_id": 7, "name": "USDT strategy",
         "symbol": "ETH", "market_id": 20, "strategy_market_asset_symbol": "ETH",
         "strategy_market_quote_currency": "USDT", "strategy_market_venue": "BINANCE",
         "strategy_market_active": True, "base_amount": 90},
        {"id": 13, "setup_id": 9, "user_id": 7, "name": "Marketless strategy",
         "symbol": "ETH", "market_id": None, "base_amount": 80},
        {"id": 15, "setup_id": 9, "user_id": 7, "name": "Inactive market strategy",
         "symbol": "ETH", "market_id": 21, "strategy_market_asset_symbol": "ETH",
         "strategy_market_quote_currency": "EUR", "strategy_market_venue": "BINANCE",
         "strategy_market_active": False, "base_amount": 70},
        {"id": 16, "setup_id": 9, "user_id": 7, "name": "Wrong symbol strategy",
         "symbol": "BTC", "market_id": 19, "strategy_market_asset_symbol": "ETH",
         "strategy_market_quote_currency": "EUR", "strategy_market_venue": "BINANCE",
         "strategy_market_active": True, "base_amount": 60},
        {"id": 14, "setup_id": 9, "user_id": 8, "name": "Foreign strategy",
         "symbol": "ETH", "market_id": 19, "base_amount": 999},
    ]
    bots = [
        {"id": 31, "strategy_id": 11, "user_id": 7, "name": "EUR bot",
         "market_id": 19, "market_asset_symbol": "ETH", "quote_currency": "EUR",
         "market_venue": "BINANCE", "market_active": True, "bot_saved_symbol": "ETH",
         "is_live": False, "mode": "manual"},
        {"id": 32, "strategy_id": 11, "user_id": 7, "name": "USDT bot on EUR strategy",
         "market_id": 20, "market_asset_symbol": "ETH", "quote_currency": "USDT",
         "market_venue": "BINANCE", "market_active": True, "bot_saved_symbol": "ETH",
         "is_live": False, "mode": "manual"},
        {"id": 33, "strategy_id": 12, "user_id": 7, "name": "Bot on wrong strategy",
         "market_id": 19, "market_asset_symbol": "ETH", "quote_currency": "EUR",
         "market_venue": "BINANCE", "market_active": True, "bot_saved_symbol": "ETH",
         "is_live": False, "mode": "manual"},
    ]
    service.resolver = SimpleNamespace(
        setups=SimpleNamespace(get_user_setups=AsyncMock(return_value=[parent])),
        strategies=SimpleNamespace(query_strategies=AsyncMock(return_value=strategies)),
        bots=SimpleNamespace(get_bot_configs=AsyncMock(return_value=bots)))
    service.setup_inventory_adapter = SetupInventoryToolAdapter()
    data = asyncio.run(service._dispatch_tool(
        tool_name="read_saved_setup_inventory", user_id=7,
        selector={"asset": "ETH/EUR", "quote_currency": "EUR"},
        run=SimpleNamespace(id="owner-run", workspace_hints_json={}, client_context_json={}),
        shared_state={}))['data']
    row = data.setups[0]
    assert {item["strategy_id"]: (item["pair_identity"], item["base_amount"])
            for item in row["linked_strategies"]} == {
                11: ("verified", 120), 12: ("conflict", 90),
                13: ("unknown", 80), 15: ("unknown", 70), 16: ("conflict", 60)}
    assert {item["bot_id"]: item["pair_identity"] for item in row["linked_bots"]} == {
        31: "verified", 32: "conflict", 33: "conflict"}
    assert data.pair_match_completeness == "child_identity_conflict"
    assert data.complete is False
    assert data.coverage.heads_complete is True
    assert data.coverage.strategies_complete is True and data.coverage.bots_complete is True
    assert 14 not in [item["strategy_id"] for item in row["linked_strategies"]]


def test_selected_bot_context_outranks_a_stale_workspace_setup():
    run = SimpleNamespace(
        workspace_hints_json={"setup_id": 11, "bot_id": 171},
        client_context_json={},
    )
    selected = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={}, tool_name="read_active_setup", run=run,
    )
    assert selected == {"bot_id": 171}
    explicit = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"setup_name": "Another saved plan"}, tool_name="read_active_setup", run=run,
    )
    assert explicit == {"setup_name": "Another saved plan"}


@pytest.mark.parametrize("symbol,quote", [("BTC", "EUR"), ("SOL", "USDT"), ("AAPL", "USD")])
@pytest.mark.parametrize("tool", ["read_active_setup", "read_linked_strategy", "read_linked_bot", "read_bot_status"])
def test_exact_instrument_read_does_not_inherit_workspace_plan(symbol, quote, tool):
    selector = {"asset": symbol, "quote_currency": quote,
                "_verified_coach_read_pair": f"{symbol}/{quote}"}
    run = SimpleNamespace(workspace_hints_json={"setup_id": 11, "bot_id": 171},
                          client_context_json={"setup_id": 999})
    assert FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector=selector, tool_name=tool, run=run,
    ) == selector


def test_model_pair_alone_does_not_discard_selected_workspace_bot():
    run = SimpleNamespace(workspace_hints_json={"bot_id": 171}, client_context_json={})
    assert FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"asset": "BTC", "quote_currency": "EUR"},
        tool_name="read_active_setup", run=run,
    )["bot_id"] == 171


@pytest.mark.parametrize("saved_quote", ["EUR", "USDT"])
def test_verified_pair_checks_resolved_setup_even_with_inferred_identity(saved_quote):
    service = FinnV2ToolExecutionService(session=object())
    service.resolver.resolve_setup = AsyncMock(return_value={
        "setup": {"id": 11, "symbol": "BTC", "quote_currency": saved_quote},
        "resolution_source": "explicit_setup_id",
    })
    service.setup_adapter.execute = AsyncMock(return_value={"data": {"ok": True}})
    args = dict(tool_name="read_active_setup", user_id=7,
                selector={"asset": "BTC", "quote_currency": "EUR", "setup_id": 11,
                          "_verified_coach_read_pair": "BTC/EUR"},
                run=SimpleNamespace(workspace_hints_json={}, client_context_json={}), shared_state={})
    if saved_quote == "USDT":
        with pytest.raises(LookupError, match="setup_pair_conflict"):
            asyncio.run(service._dispatch_tool(**args))
        service.setup_adapter.execute.assert_not_called()
        assert args["shared_state"] == {}
    else:
        asyncio.run(service._dispatch_tool(**args))
        assert args["shared_state"]["setup"]["quote_currency"] == "EUR"


@pytest.mark.parametrize("tool", ["read_linked_strategy", "read_linked_bot", "read_bot_status"])
def test_verified_pair_blocks_wrong_setup_in_dependent_reads(tool):
    service = FinnV2ToolExecutionService(session=object())
    service.resolver.resolve_asset = AsyncMock(return_value={"asset": "BTC"})
    service.resolver.resolve_setup = AsyncMock(return_value={
        "setup": {"id": 11, "symbol": "BTC", "quote_currency": "USDT"}})
    service.resolver.resolve_strategy = AsyncMock()
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        asyncio.run(service._dispatch_tool(
            tool_name=tool, user_id=7,
            selector={"asset": "BTC", "quote_currency": "EUR", "setup_id": 11,
                      "_verified_coach_read_pair": "BTC/EUR"},
            run=SimpleNamespace(workspace_hints_json={}, client_context_json={}), shared_state={}))
    service.resolver.resolve_strategy.assert_not_called()


def test_relation_cache_is_reset_when_only_the_requested_quote_changes():
    state = {}
    service = FinnV2ToolExecutionService
    service._reset_relation_cache_for_selector({"asset": "BTC", "quote_currency": "USDT"}, state)
    state.update({"setup": {"id": 11}, "strategy": {"id": 301}, "bot": {"id": 170}})
    service._reset_relation_cache_for_selector({"asset": "BTC", "quote_currency": "EUR"}, state)
    assert not any(key in state for key in ("setup", "strategy", "bot"))


@pytest.mark.parametrize("active", [True, False])
def test_resumed_setup_read_resolves_only_eur_plans_despite_usdt_page(monkeypatch, active):
    from backend.services.finn_v2_guided_read_scope import selected_read_scope
    original = "Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen."
    scope, narrowed = selected_read_scope(original, "je opgeslagen setup", ["je opgeslagen setup"], "nl")
    assert scope == "read_active_setup" and "BTC/EUR" in narrowed
    rows = [
            {"id": 11, "symbol": "BTC", "quote_currency": "USDT", "market_id": 2,
             "market_asset_symbol": "BTC", "market_active": True, "venue": "BINANCE"},
            {"id": 12, "symbol": "BTC", "quote_currency": "EUR", "market_id": 1,
             "market_asset_symbol": "BTC", "market_active": True, "venue": "BINANCE"},
            {"id": 13, "symbol": "BTC", "quote_currency": "EUR", "market_id": 1,
             "market_asset_symbol": "BTC", "market_active": True, "venue": "BINANCE"},
    ]
    class Matches:
        def __init__(self, _session): pass
        async def for_all_assets(self, user_id, *, setups):
            assert {r["id"] for r in setups} == {12, 13}
            return {"matches": [{"setup_id": 12, "symbol": "BTC", "market_id": 1, "is_active": active}]}
    monkeypatch.setattr("backend.services.finn_v2_entity_resolution_service.SetupMarketMatchService", Matches)
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.runs = SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=SimpleNamespace(
        id="run-pair", status="planned", user_id=7, trace_id="trace-pair", message="je opgeslagen setup",
        workspace_hints_json={"setup_id": 11, "bot_id": 171}, client_context_json={})))
    service.resolver.setups.get_user_setups = AsyncMock(return_value=rows)
    service.resolver.enrich_tool_selector_from_message = AsyncMock(side_effect=lambda **kw: kw["selector"])
    service.setup_adapter.execute = AsyncMock(side_effect=lambda **kw: {"data": kw["setup"]})
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: False)
    result = asyncio.run(service.execute_tool(run_id="run-pair", user_id=7, tool_name=scope,
        selector={"asset": "BTC", "quote_currency": "EUR"}, verified_coach_read_pair="BTC/EUR"))
    if active:
        assert result.success and result.result["id"] == 12
    else:
        assert not result.success and "setup_ambiguous" in result.error_codes
        service.setup_adapter.execute.assert_not_called()


class _FakeRunRepo:
    async def get_by_id_for_user(self, *, run_id, user_id):
        return SimpleNamespace(
            id=run_id,
            user_id=user_id,
            status="planned",
            trace_id="trace-1",
            message="Vat mijn setup Resolver Gate Setup samen.",
            workspace_hints_json={},
            client_context_json={},
        )


class _FakeCallRepo:
    def __init__(self):
        self.rows = []

    async def create(self, **kwargs):
        row = SimpleNamespace(**kwargs)
        self.rows.append(row)
        return row

    async def update(self, row, **kwargs):
        for key, value in kwargs.items():
            setattr(row, key, value)
        return row


class _FailingUpdateCallRepo(_FakeCallRepo):
    async def update(self, row, **kwargs):
        raise RuntimeError("tool_call_flush_failed")


class _FakeTraceRepo:
    async def append_event(self, **kwargs):
        return kwargs


class _CollectingTraceRepo:
    def __init__(self):
        self.events = []

    async def append_event(self, **kwargs):
        self.events.append(kwargs)
        return kwargs


class _NestedTxn:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class _FakeSession:
    def __init__(self):
        self.sync_session = SimpleNamespace(is_active=True)
        self._transaction = SimpleNamespace(is_active=True)
        self.rollback_calls = 0
        self.commit_calls = 0

    def begin_nested(self):
        return _NestedTxn()

    def in_transaction(self):
        return True

    def get_transaction(self):
        return self._transaction

    async def rollback(self):
        self.rollback_calls += 1
        self.sync_session.is_active = True
        self._transaction.is_active = True

    async def commit(self):
        self.commit_calls += 1


@dataclass
class _ComplexSummary:
    symbol: str
    captured_at: datetime


def test_tool_execution_returns_feature_disabled_when_registry_off(monkeypatch):
    service = FinnV2ToolExecutionService(session=object())
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: False)

    result = asyncio.run(service.execute_tool(run_id="run-1", user_id=7, tool_name="read_profile", selector={}))

    assert result.error_codes == ["tool_feature_disabled"]


def test_tool_execution_logs_successful_profile_call(monkeypatch):
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.runs = _FakeRunRepo()
    service.calls = _FakeCallRepo()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)
    service.profile_adapter.execute = lambda **_kwargs: asyncio.sleep(0, result={"data": {"ok": True}, "summary": {"title": "profile"}, "as_of": None})

    result = asyncio.run(service.execute_tool(run_id="run-1", user_id=7, tool_name="read_profile", selector={}))

    assert result.success is True
    assert service.calls.rows[-1].status == "completed"


def test_tool_execution_preserves_source_as_of_for_responses_projection(monkeypatch):
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.runs = _FakeRunRepo()
    service.calls = _FakeCallRepo()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)
    captured = datetime.now(timezone.utc)

    async def dispatch(**_kwargs):
        return {"data": {"price": 100}, "summary": {"title": "market"},
                "as_of": captured, "source": "synthetic_market"}

    monkeypatch.setattr(service, "_dispatch_tool", dispatch)
    result = asyncio.run(service.execute_tool(
        run_id="run-1", user_id=7, tool_name="read_market_snapshot", selector={"asset": "BTC"},
    ))
    assert result.success is True
    assert result.as_of == captured
    assert result.freshness_status == "fresh"


def test_tool_selector_cannot_forge_verified_instrument_scope(monkeypatch):
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.runs = _FakeRunRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: False)
    service._dispatch_tool = AsyncMock(return_value={"data": {}})
    asyncio.run(service.execute_tool(run_id="run-1", user_id=7, tool_name="read_profile",
        selector={"_verified_coach_read_pair": "BTC/USDT"}))
    assert "_verified_coach_read_pair" not in service._dispatch_tool.call_args.kwargs["selector"]


def test_confirmed_lessons_disabled_is_unavailable_not_empty_success(monkeypatch):
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.runs = _FakeRunRepo()
    service.calls = _FakeCallRepo()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)
    service.review_adapter.confirmed_lessons = AsyncMock(side_effect=LookupError("trade_review_disabled"))

    result = asyncio.run(service.execute_tool(
        run_id="run-1", user_id=7, tool_name="read_confirmed_lessons", selector={},
    ))
    assert result.success is False
    assert result.availability == "unavailable"
    assert result.error_codes == ["trade_review_disabled"]


def test_tool_execution_preserves_initially_empty_shared_state(monkeypatch):
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.runs = _FakeRunRepo()
    service.calls = _FakeCallRepo()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)

    async def dispatch(**kwargs):
        kwargs["shared_state"].update({"asset": "BTC", "resolution_source": "selected_asset"})
        return {"data": {"symbol": "BTC"}, "summary": {"title": "asset"}, "as_of": None}

    monkeypatch.setattr(service, "_dispatch_tool", dispatch)
    shared_state = {}
    result = asyncio.run(service.execute_tool(
        run_id="run-1", user_id=7, tool_name="read_active_asset",
        selector={}, shared_state=shared_state,
    ))
    assert result.success is True
    assert shared_state == {"asset": "BTC", "resolution_source": "selected_asset"}


def test_active_asset_read_keeps_verified_symbol_when_saved_pairs_are_ambiguous():
    for symbol, reason in (
        ("BTC", "market_pair_ambiguous"),
        ("BTC", "market_pair_not_supported"),
        ("AAPL", "market_quote_not_supported"),
    ):
        service = FinnV2ToolExecutionService(session=_FakeSession())
        run = SimpleNamespace(workspace_hints_json={"symbol": symbol}, client_context_json={})
        service.resolver.resolve_asset = AsyncMock(return_value={
            "asset": symbol, "resolution_source": "workspace_state",
        })
        service._resolve_read_market_scope = AsyncMock(side_effect=LookupError(reason))
        service.asset_adapter.execute = AsyncMock(return_value={"data": {"symbol": symbol, "pair": None}})
        state = {}

        result = asyncio.run(service._dispatch_tool(
            tool_name="read_active_asset", user_id=7, selector={}, run=run, shared_state=state,
        ))

        assert result["data"] == {"symbol": symbol, "pair": None}
        service.asset_adapter.execute.assert_awaited_once_with(
            asset=symbol, resolution_source="workspace_state", market_id=None, quote_currency=None,
        )
        assert state["asset"] == symbol


def test_match_read_filters_workspace_asset_without_borrowing_its_pair(monkeypatch):
    seen = []

    class Context:
        def __init__(self, session):
            pass

            self.matches = self

        async def for_all_assets(self, user_id):
            seen.append(user_id)
            return {"symbol": "ALL", "as_of": None, "source_status": "per_asset",
                    "matches": [
                        {"setup_id": 1, "symbol": "ETH", "benchmark_score": 40},
                        {"setup_id": 2, "symbol": "BTC", "benchmark_score": None},
                    ]}

    monkeypatch.setattr(execution_module, "FinnSharedContextService", Context)
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service._resolve_read_market_scope = AsyncMock(return_value={"market_id": None, "quote_currency": None})
    result = asyncio.run(service._dispatch_tool(
        tool_name="read_setup_market_matches", user_id=7,
        selector={"asset": None}, run=SimpleNamespace(),
        shared_state={"asset": "ETH", "resolution_source": "selected_asset"},
    ))
    assert seen == [7]
    assert result["data"].symbol == "ETH"
    assert [row["setup_id"] for row in result["data"].matches] == [1]


def test_tool_execution_releases_primary_connection_around_durable_call_sessions(monkeypatch):
    session = _FakeSession()
    service = FinnV2ToolExecutionService(session=session)
    service.runs = _FakeRunRepo()
    service.persistence_session_factory = object()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "should_run_block3_shadow", lambda _user_id: False)

    events = []

    async def _create_tool_call(**_kwargs):
        events.append(("create", session.commit_calls))
        return SimpleNamespace(id=41), 41

    async def _complete_tool_call(**_kwargs):
        events.append(("complete", session.commit_calls))
        return SimpleNamespace(id=41), False

    service._create_tool_call = _create_tool_call
    service._complete_tool_call = _complete_tool_call
    service.profile_adapter.execute = lambda **_kwargs: asyncio.sleep(
        0,
        result={"data": {"ok": True}, "summary": {"title": "profile"}, "as_of": None},
    )

    result = asyncio.run(
        service.execute_tool(run_id="run-1", user_id=7, tool_name="read_profile", selector={})
    )

    assert result.success is True
    assert events == [("create", 1), ("complete", 2)]


def test_tool_execution_releases_connection_after_owner_scoped_selector_enrichment(monkeypatch):
    session = _FakeSession()
    service = FinnV2ToolExecutionService(session=session)
    service.runs = _FakeRunRepo()
    service.persistence_session_factory = object()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "should_run_block3_shadow", lambda _user_id: False)

    events = []

    async def _enrich(**_kwargs):
        events.append(("enrich", session.commit_calls))
        return {"setup_id": 8}

    async def _create_tool_call(**_kwargs):
        events.append(("create", session.commit_calls))
        return SimpleNamespace(id=42), 42

    async def _complete_tool_call(**_kwargs):
        events.append(("complete", session.commit_calls))
        return SimpleNamespace(id=42), False

    async def _dispatch_tool(**_kwargs):
        return {
            "data": {"setup_id": 8, "name": "Resolver Gate Setup"},
            "summary": {"setup_id": 8, "name": "Resolver Gate Setup"},
            "entity_type": "setup",
            "entity_id": 8,
            "as_of": None,
        }

    service.resolver.enrich_tool_selector_from_message = _enrich
    service._create_tool_call = _create_tool_call
    service._complete_tool_call = _complete_tool_call
    service._dispatch_tool = _dispatch_tool

    result = asyncio.run(
        service.execute_tool(
            run_id="run-1",
            user_id=7,
            tool_name="read_active_setup",
            selector={},
        )
    )

    assert result.success is True
    assert events == [("enrich", 0), ("create", 1), ("complete", 2)]


def test_tool_execution_dispatches_watchlist_adapter(monkeypatch):
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.runs = _FakeRunRepo()
    service.calls = _FakeCallRepo()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)
    service.asset_adapter.execute = lambda **_kwargs: asyncio.sleep(
        0,
        result={
            "data": {"asset": "ETH"},
            "summary": {"title": "active_asset", "symbol": "ETH"},
            "resolution_source": "selector",
            "entity_type": "asset",
            "entity_id": "ETH",
            "asset": "ETH",
            "as_of": None,
        },
    )
    service.watchlist_adapter.execute = lambda **_kwargs: asyncio.sleep(
        0,
        result={
            "data": {"target_asset": "ETH", "contains_target_asset": False, "symbols": []},
            "summary": {"target_asset": "ETH", "contains_target_asset": False, "symbol_count": 0},
            "resolution_source": "user_watchlist",
            "entity_type": "watchlist",
            "entity_id": "7",
            "asset": "ETH",
            "as_of": None,
        },
    )

    result = asyncio.run(service.execute_tool(run_id="run-1", user_id=7, tool_name="read_watchlist", selector={"asset": "ETH"}))

    assert result.success is True
    assert result.result["target_asset"] == "ETH"
    assert result.result["contains_target_asset"] is False
    assert service.calls.rows[-1].tool_name == "read_watchlist"
    assert service.calls.rows[-1].status == "completed"


def test_setup_reads_use_the_workspace_setup_reference_without_overriding_selector_intent():
    run = SimpleNamespace(
        workspace_hints_json={"setup_id": 326},
        client_context_json={"setup_id": 999},
    )

    derived = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={}, tool_name="read_active_setup", run=run
    )
    explicit = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"setup_id": 777}, tool_name="read_active_setup", run=run
    )
    unrelated = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={}, tool_name="read_watchlist", run=run
    )
    explicit_strategy = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"strategy_id": 42}, tool_name="read_active_setup", run=run
    )
    explicit_bot = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"bot_name": "Safe Paper Bot"}, tool_name="read_active_setup", run=run
    )
    collection = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"asset": "BTC", "setup_collection_requested": True},
        tool_name="read_active_setup",
        run=run,
    )

    assert derived == {"setup_id": 326}
    assert explicit == {"setup_id": 777}
    assert unrelated == {}
    assert explicit_strategy == {"strategy_id": 42}
    assert explicit_bot == {"bot_name": "Safe Paper Bot"}
    assert collection == {"asset": "BTC", "setup_collection_requested": True}


def test_relation_ids_discard_stale_workspace_asset_for_canonical_reads():
    run = SimpleNamespace(
        workspace_hints_json={"asset": "BTC", "setup_id": 11},
        client_context_json={"asset": "BTC"},
    )

    strategy = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"asset": "BTC", "setup_id": 42, "strategy_id": 73},
        tool_name="read_linked_strategy",
        run=run,
    )
    bot = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"asset": "BTC", "bot_id": 91},
        tool_name="read_linked_bot",
        run=run,
    )
    asset = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"asset": "BTC", "strategy_id": 73},
        tool_name="read_active_asset",
        run=run,
    )

    assert strategy == {"setup_id": 42, "strategy_id": 73}
    assert bot == {"bot_id": 91}
    assert asset == {"strategy_id": 73}


def test_active_setup_read_resolves_the_single_owner_setup_without_a_workspace_asset(monkeypatch):
    service = FinnV2ToolExecutionService(session=_FakeSession())
    run = SimpleNamespace(workspace_hints_json={}, client_context_json={})
    service.resolver.resolve_setup = AsyncMock(
        return_value={
            "setup": {"id": 326, "name": "FINN DCA Flow", "symbol": "BTC"},
            "resolution_source": "single_user_setup",
        }
    )
    service.setup_adapter.execute = AsyncMock(return_value={"data": {"setup_id": 326}})

    result = asyncio.run(
        service._dispatch_tool(
            tool_name="read_active_setup",
            user_id=7,
            selector={},
            run=run,
            shared_state={},
        )
    )

    assert result == {"data": {"setup_id": 326}}
    service.resolver.resolve_setup.assert_awaited_once_with(user_id=7, selector={}, asset=None)
    service.setup_adapter.execute.assert_awaited_once_with(
        setup={"id": 326, "name": "FINN DCA Flow", "symbol": "BTC"},
        resolution_source="single_user_setup",
    )


def test_linked_strategy_collection_reads_every_owner_strategy_without_selecting_one():
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service._ensure_setup = AsyncMock(return_value={
        "setup": {"id": 42, "name": "BTC Breakout Full", "symbol": "BTC"},
        "resolution_source": "explicit_setup_name",
    })
    service.resolver.strategies.query_strategies = AsyncMock(return_value=[
        {"id": 71, "setup_id": 42, "user_id": 7, "name": "BTC Breakout Full Strategy", "base_amount": 250},
        {"id": 72, "setup_id": 42, "user_id": 7, "name": "BTC Breakout Variant", "base_amount": 130},
        {"id": 73, "setup_id": 42, "user_id": 8, "name": "Foreign Strategy", "base_amount": 999},
    ])
    result = asyncio.run(service._dispatch_tool(
        tool_name="read_linked_strategies", user_id=7, selector={"setup_name": "BTC Breakout Full"},
        run=SimpleNamespace(workspace_hints_json={}, client_context_json={}), shared_state={},
    ))
    assert result["data"].strategy_count == 2
    assert [item.name for item in result["data"].strategies] == [
        "BTC Breakout Full Strategy", "BTC Breakout Variant",
    ]
    assert result["data"].complete is True
    service.resolver.strategies.query_strategies.assert_awaited_once_with(7, {"setup_id": 42})


def test_setup_inventory_carries_owner_scoped_strategy_and_bot_relationships_for_comparison():
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.resolver.setups.get_user_setups = AsyncMock(return_value=[
        {"id": 41, "name": "ETH DCA", "symbol": "ETH", "timeframe": "1D"},
        {"id": 42, "name": "ETH Trade", "symbol": "ETH", "timeframe": "4H"},
    ])
    service.resolver.strategies.query_strategies = AsyncMock(return_value=[
        {"id": 71, "setup_id": 41, "user_id": 7, "name": "ETH DCA Strategy"},
        {"id": 72, "setup_id": 42, "user_id": 7, "name": "ETH Trade Strategy"},
        {"id": 73, "setup_id": 42, "user_id": 8, "name": "Foreign Strategy"},
    ])
    service.resolver.bots.get_bot_configs = AsyncMock(return_value=[
        {"id": 91, "strategy_id": 71, "name": "ETH Paper", "mode": "manual", "is_live": False},
        {"id": 92, "strategy_id": 73, "name": "Foreign Bot", "mode": "auto", "is_live": True},
    ])

    result = asyncio.run(service._dispatch_tool(
        tool_name="read_saved_setup_inventory", user_id=7, selector={"asset": "ETH"},
        run=SimpleNamespace(workspace_hints_json={}, client_context_json={}), shared_state={},
    ))

    rows = {row["name"]: row for row in result["data"].setups}
    assert [(item["strategy_id"], item["name"], item["pair_identity"])
            for item in rows["ETH DCA"]["linked_strategies"]] == [
                (71, "ETH DCA Strategy", "unknown")]
    assert [(item["bot_id"], item["strategy_id"], item["mode"],
             item["is_live"], item["pair_identity"])
            for item in rows["ETH DCA"]["linked_bots"]] == [
                (91, 71, "manual", False, "unknown")]
    assert [(item["strategy_id"], item["name"])
            for item in rows["ETH Trade"]["linked_strategies"]] == [
                (72, "ETH Trade Strategy")]
    assert rows["ETH Trade"]["linked_bots"] == []
    service.resolver.strategies.query_strategies.assert_awaited_once_with(7, {})


def test_setup_inventory_pair_selector_reads_base_asset_without_hiding_other_pairs():
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.resolver.setups.get_user_setups = AsyncMock(return_value=[
        {"id": 41, "name": "BTC EUR", "symbol": "BTC", "market_id": 1,
         "quote_currency": "EUR", "timeframe": "4H", "market_asset_symbol": "BTC",
         "market_active": True, "venue": "BINANCE"},
        {"id": 42, "name": "BTC USDT", "symbol": "BTC", "market_id": 2,
         "quote_currency": "USDT", "timeframe": "4H", "market_asset_symbol": "BTC",
         "market_active": True, "venue": "BINANCE"},
        {"id": 43, "name": "SPY", "symbol": "SPY", "timeframe": "1D"},
    ])
    service.resolver.strategies.query_strategies = AsyncMock(return_value=[])

    result = asyncio.run(service._dispatch_tool(
        tool_name="read_saved_setup_inventory", user_id=7,
        selector={"asset": "BTC/EUR"},
        run=SimpleNamespace(id="owner-run", workspace_hints_json={}, client_context_json={}),
        shared_state={},
    ))

    assert result["data"].asset_filter == "BTC"
    assert {row["name"] for row in result["data"].setups} == {"BTC EUR"}
    assert result["data"].complete is True
    broad = asyncio.run(service._dispatch_tool(
        tool_name="read_saved_setup_inventory", user_id=7,
        selector={"asset": "BTC"},
        run=SimpleNamespace(id="owner-run", workspace_hints_json={}, client_context_json={}),
        shared_state={},
    ))
    assert {row["name"] for row in broad["data"].setups} == {"BTC EUR", "BTC USDT"}


def test_setup_inventory_preserves_legacy_complete_and_bounds_typed_coverage():
    from datetime import datetime, timezone
    from backend.schemas.finn_v2_evidence_schema import InventoryReadCoverage, InventoryReadFilters
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter

    adapter = SetupInventoryToolAdapter()
    setup = {"id": 41, "name": "Owned plan", "symbol": "BTC", "timeframe": "4H"}
    assert asyncio.run(adapter.execute(setups=[setup], complete=True))["data"].complete is True
    assert asyncio.run(adapter.execute(setups=[setup], complete=False))["data"].complete is False
    coverage = InventoryReadCoverage(
        owner_user_id=7, run_id="run-7", read_at=datetime.now(timezone.utc),
        filters=InventoryReadFilters(), query_limit=200, source_head_count=1,
        heads_complete=False, strategies_complete=True, bots_complete=True,
    )
    typed = asyncio.run(adapter.execute(setups=[setup], strategies=[], bots=[],
                                        complete=True, coverage=coverage))["data"]
    assert typed.complete is False
    assert typed.coverage.heads_complete is False


def test_setup_inventory_rejects_malformed_pair_selector_before_owner_read():
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.resolver.setups.get_user_setups = AsyncMock()

    with pytest.raises(LookupError, match="portfolio_pair_invalid"):
        asyncio.run(service._dispatch_tool(
            tool_name="read_saved_setup_inventory", user_id=7,
            selector={"asset": "SPY/EUR/USD"},
            run=SimpleNamespace(workspace_hints_json={}, client_context_json={}),
            shared_state={},
        ))
    service.resolver.setups.get_user_setups.assert_not_awaited()


def test_tool_redaction_service_serializes_nested_objects():
    service = FinnV2ToolRedactionService()

    payload = service.redact_result_summary(
        {
            "snapshot": _ComplexSummary(symbol="BTC", captured_at=datetime(2026, 8, 18, 10, 30, tzinfo=timezone.utc)),
            "items": [_ComplexSummary(symbol="AAPL", captured_at=datetime(2026, 8, 18, 11, 0, tzinfo=timezone.utc))],
        }
    )

    assert payload["snapshot"]["symbol"] == "BTC"
    assert payload["snapshot"]["captured_at"] == "2026-08-18T10:30:00+00:00"
    assert payload["items"][0]["symbol"] == "AAPL"


def test_complete_tool_call_uses_captured_id_when_update_fails(monkeypatch):
    service = FinnV2ToolExecutionService(session=_FakeSession())
    service.calls = _FailingUpdateCallRepo()

    result, rolled_back = asyncio.run(
        service._complete_tool_call(
            tool_call=SimpleNamespace(id=77),
            tool_call_id=77,
            result=SimpleNamespace(
                tool_name="read_profile",
                status="completed",
                success=True,
                resolution_source=None,
                freshness_status="fresh",
                result_summary={"ok": True},
                error_codes=[],
            ),
            duration_ms=5,
            run_id="run-1",
            user_id=7,
            trace_id="trace-1",
        )
    )

    assert result is None
    assert rolled_back is True


def test_state_pipeline_rolls_back_before_failure_trace():
    class _Session:
        def __init__(self):
            self.rollback_calls = 0

        async def rollback(self):
            self.rollback_calls += 1

    class _TraceRepo:
        def __init__(self):
            self.events = []

        async def append_event(self, **kwargs):
            self.events.append(kwargs)
            return kwargs

    service = FinnV2ToolExecutionService(session=_Session())
    service.runs = _FakeRunRepo()
    service.traces = _TraceRepo()

    async def _explode(**_kwargs):
        raise TypeError("Object of type datetime is not JSON serializable")

    service.snapshots.assemble_for_run = _explode

    snapshot, validation = asyncio.run(service.run_state_pipeline(run_id="run-1", user_id=7))

    assert snapshot is None
    assert validation is None
    assert service.session.rollback_calls == 1
    assert [event["event_type"] for event in service.traces.events] == [
        "state_assembly_started",
        "state_assembly_failed",
    ]


def test_asset_catalog_fallback_rolls_back_failed_session():
    service = AssetCatalogService(AsyncMock())

    class _Repo:
        async def get_assets(self, _symbols):
            raise RuntimeError("extended read failed")

    service.repository = _Repo()

    result = asyncio.run(service.get_assets(["BTC"]))

    service.session.rollback.assert_awaited_once()
    assert result["BTC"]["symbol"] == "BTC"


def test_freshness_service_accepts_date_values_for_daily_tools():
    service = FinnV2FreshnessService()

    freshness = service.freshness_for("read_asset_scores", datetime.now(timezone.utc).date())

    assert freshness == "fresh"


def test_tool_execution_rolls_back_failed_session_before_tool_call_completion(monkeypatch):
    session = _FakeSession()
    service = FinnV2ToolExecutionService(session=session)
    service.runs = _FakeRunRepo()
    service.calls = _FakeCallRepo()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)

    async def _explode(**_kwargs):
        session.sync_session.is_active = False
        session.get_transaction().is_active = False
        raise RuntimeError("db_read_failed")

    service.profile_adapter.execute = _explode

    result = asyncio.run(service.execute_tool(run_id="run-1", user_id=7, tool_name="read_profile", selector={}))

    assert result.success is False
    assert result.error_codes == ["tool_internal_error"]
    assert session.rollback_calls == 1


def test_tool_timeout_rolls_back_before_evidence_reuses_session(monkeypatch):
    session = _FakeSession()
    service = FinnV2ToolExecutionService(session=session)
    service.runs = _FakeRunRepo()
    service.calls = _FakeCallRepo()
    service.traces = _FakeTraceRepo()
    service.evidence.ingest_tool_result = AsyncMock(side_effect=AssertionError("timeout must skip evidence ingestion"))
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "should_run_block3_shadow", lambda _user_id: True)

    async def _hang(**_kwargs):
        await asyncio.sleep(0.01)

    service.profile_adapter.execute = _hang

    result = asyncio.run(
        service.execute_tool(
            run_id="run-1",
            user_id=7,
            tool_name="read_profile",
            selector={},
            timeout_seconds=0.001,
        )
    )

    assert result.success is False
    assert result.error_codes == ["tool_timeout"]
    assert session.rollback_calls == 1
    assert service.evidence.ingest_tool_result.await_count == 0


def test_tool_execution_rolls_back_poisoned_session_before_next_tool_call(monkeypatch):
    session = _FakeSession()
    session.sync_session.is_active = False
    session.get_transaction().is_active = False
    service = FinnV2ToolExecutionService(session=session)
    service.runs = _FakeRunRepo()
    service.calls = _FakeCallRepo()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)
    service.profile_adapter.execute = lambda **_kwargs: asyncio.sleep(
        0,
        result={"data": {"ok": True}, "summary": {"title": "profile"}, "as_of": None},
    )

    result = asyncio.run(service.execute_tool(run_id="run-1", user_id=7, tool_name="read_profile", selector={}))

    assert result.success is True
    assert session.rollback_calls == 1
    assert service.calls.rows[-1].status == "completed"


def test_evidence_ingestion_rolls_back_poisoned_session(monkeypatch):
    session = _FakeSession()
    service = FinnV2ToolExecutionService(session=session)
    service.runs = _FakeRunRepo()
    service.traces = _FakeTraceRepo()
    monkeypatch.setattr(service.flags, "should_run_block3_shadow", lambda _user_id: True)

    async def _explode(**_kwargs):
        session.sync_session.is_active = False
        session.get_transaction().is_active = False
        raise RuntimeError("artifact_flush_failed")

    service.evidence.ingest_tool_result = _explode

    result = SimpleNamespace(
        tool_name="read_profile",
        status="completed",
        success=True,
        selector={},
        result={"ok": True},
        result_summary={"title": "profile"},
        resolution_source=None,
        freshness_status="fresh",
        error_codes=[],
        source="internal",
        schema_name="read_profile",
        schema_version="2026-08-17.block2",
        availability="available",
        entity_type="profile",
        entity_id=None,
        asset=None,
        tool_call_id=12,
    )

    asyncio.run(service._ingest_evidence(run_id="run-1", user_id=7, trace_id="trace-1", result=result))

    assert session.rollback_calls == 1


def test_tool_execution_skips_evidence_ingestion_after_tool_call_completion_rollback(monkeypatch):
    class _PoisoningUpdateCallRepo(_FakeCallRepo):
        def __init__(self, session):
            super().__init__()
            self.session = session

        async def update(self, row, **kwargs):
            self.session.sync_session.is_active = False
            self.session.get_transaction().is_active = False
            raise RuntimeError("tool_call_flush_failed")

    session = _FakeSession()
    service = FinnV2ToolExecutionService(session=session)
    service.runs = _FakeRunRepo()
    service.calls = _PoisoningUpdateCallRepo(session)
    service.traces = _CollectingTraceRepo()
    service.evidence.ingest_tool_result = AsyncMock(side_effect=AssertionError("evidence ingestion should be skipped"))
    monkeypatch.setattr(service.flags, "is_tool_registry_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_registry_readonly", lambda: True)
    monkeypatch.setattr(service.flags, "is_tool_call_logging_enabled", lambda: True)
    monkeypatch.setattr(service.flags, "should_run_block3_shadow", lambda _user_id: True)
    service.profile_adapter.execute = lambda **_kwargs: asyncio.sleep(
        0,
        result={"data": {"ok": True}, "summary": {"title": "profile"}, "as_of": None},
    )

    result = asyncio.run(service.execute_tool(run_id="run-1", user_id=7, tool_name="read_profile", selector={}))

    assert result.success is True
    assert session.rollback_calls == 1
    assert service.evidence.ingest_tool_result.await_count == 0
    assert service.traces.events == []


@pytest.mark.parametrize('asset,quote', [('BTC','USDT'),('SOL','EUR')])
@pytest.mark.parametrize('source', ['matching','wrong_asset','wrong_quote','missing','boolean_id'])
def test_selected_setup_score_scope_requires_canonical_market_identity(asset,quote,source):
    market=SimpleNamespace(id=43,asset_symbol=asset,quote_currency=quote)
    if source=='wrong_asset':market.asset_symbol='ETH'
    if source=='wrong_quote':market.quote_currency='EUR' if quote=='USDT' else 'USDT'
    if source=='missing':market=None
    result=SimpleNamespace(scalars=lambda:SimpleNamespace(first=lambda:market))
    session=SimpleNamespace(execute=AsyncMock(return_value=result))
    service=FinnV2ToolExecutionService(session=session)
    setup=dict(symbol=asset,market_id=True if source=='boolean_id' else 43,quote_currency=quote)
    async def run():
        return await service._resolve_read_market_scope(user_id=7,asset=asset,
            selector={'asset':f'{asset}/{quote}'},run=SimpleNamespace(workspace_hints_json={},client_context_json={}),
            shared_state={'setup':setup})
    if source=='matching':
        assert asyncio.run(run())=={'market_id':43,'quote_currency':quote}
    else:
        with pytest.raises(LookupError,match='market_pair_not_supported'):asyncio.run(run())


def test_direct_market_scope_decomposes_pair_and_rejects_conflicting_quote():
    market = SimpleNamespace(id=43, asset_symbol="BTC", quote_currency="EUR")
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(
        scalars=lambda: SimpleNamespace(first=lambda: market))))
    service = FinnV2ToolExecutionService(session=session)
    setup = {"symbol": "BTC", "market_id": 43, "quote_currency": "EUR"}
    run = SimpleNamespace(workspace_hints_json={}, client_context_json={})
    selected = asyncio.run(service._resolve_read_market_scope(
        user_id=7, asset="BTC/EUR", selector={"asset": "BTC/EUR", "quote_currency": "EUR"},
        run=run, shared_state={"setup": setup}))
    assert selected == {"market_id": 43, "quote_currency": "EUR"}
    with pytest.raises(LookupError, match="portfolio_pair_conflict"):
        asyncio.run(service._resolve_read_market_scope(
            user_id=7, asset="BTC/EUR", selector={"asset": "BTC/EUR", "quote_currency": "USDT"},
            run=run, shared_state={"setup": setup}))
    assert session.execute.await_count == 1


def test_linked_bot_never_combines_bot_base_with_parent_or_catalog_quote():
    from backend.services.finn_v2_tool_adapters.bot_tool_adapter import BotToolAdapter
    adapter = BotToolAdapter()
    row = {"id": 71, "symbol": "AAPL", "setup_symbol": "AAPL",
           "setup_quote_currency": "USD", "strategy_id": 31, "setup_id": 21,
           "is_active": False, "is_live": False, "market_id": None,
           "strategy_market_id": None, "setup_market_id": None}
    unknown = asyncio.run(adapter.execute_linked_bot(bot=row, resolution_source="owner"))["data"]
    assert unknown.symbol == "AAPL" and unknown.pair is None
    assert unknown.quote_currency is None and unknown.market_id is None
    assert unknown.pair_identity == "unknown" and unknown.linked_plan_pair_status == "unknown"
    row.update(symbol="BTC", bot_saved_symbol=None, setup_symbol="BTC")
    missing_own_base = asyncio.run(adapter.execute_linked_bot(
        bot=row, resolution_source="owner"))["data"]
    assert missing_own_base.symbol is None and missing_own_base.pair is None
    row.pop("bot_saved_symbol")
    row.update(symbol="BTC", market_id=91, market_asset_symbol="BTC", quote_currency="EUR",
               market_venue="BINANCE", market_active=True, setup_symbol="BTC",
               strategy_market_id=91, setup_market_id=91)
    matched = asyncio.run(adapter.execute_linked_bot(bot=row, resolution_source="owner"))["data"]
    assert matched.pair == "BTC/EUR" and matched.linked_plan_pair_status == "verified"
    row.update(bot_saved_symbol=None)
    market_bound_without_redundant_symbol = asyncio.run(adapter.execute_linked_bot(
        bot=row, resolution_source="owner"))["data"]
    assert market_bound_without_redundant_symbol.symbol == "BTC"
    assert market_bound_without_redundant_symbol.pair == "BTC/EUR"
    row.pop("bot_saved_symbol")
    row.update(bot_saved_symbol="BTCEUR", strategy_saved_symbol="BTC/EUR")
    equivalent = asyncio.run(adapter.execute_linked_bot(bot=row, resolution_source="owner"))["data"]
    assert equivalent.symbol == "BTC" and equivalent.pair == "BTC/EUR"
    assert equivalent.linked_plan_pair_status == "verified"
    row["strategy_saved_symbol"] = "ETH"
    wrong_strategy = asyncio.run(adapter.execute_linked_bot(
        bot=row, resolution_source="owner"))["data"]
    assert wrong_strategy.pair == "BTC/EUR" and wrong_strategy.linked_plan_pair_status == "conflict"
    row.pop("bot_saved_symbol")
    row.pop("strategy_saved_symbol")
    row["setup_market_id"] = 92
    conflict = asyncio.run(adapter.execute_linked_bot(bot=row, resolution_source="owner"))["data"]
    assert conflict.pair == "BTC/EUR" and conflict.linked_plan_pair_status == "conflict"
    row["market_asset_symbol"] = "ETH"
    wrong_market = asyncio.run(adapter.execute_linked_bot(bot=row, resolution_source="owner"))["data"]
    assert wrong_market.pair is None and wrong_market.pair_identity == "unknown"


def test_selected_setup_and_strategy_preserve_base_facts_without_catalog_trade_pair():
    from backend.services.finn_v2_tool_adapters.setup_tool_adapter import SetupToolAdapter
    from backend.services.finn_v2_tool_adapters.strategy_tool_adapter import StrategyToolAdapter
    setup = {"id": 9, "symbol": "AAPL", "name": "Base plan", "market_id": None,
             "setup_type": "custom", "timeframe": "4H"}
    selected = asyncio.run(SetupToolAdapter().execute(
        setup=setup, resolution_source="owner"))["data"]
    assert selected.symbol == "AAPL" and selected.setup_type == "custom"
    assert selected.pair is None and selected.quote_currency is None
    assert selected.pair_identity == "unknown"
    strategy = {"id": 11, "setup_id": 9, "setup_symbol": "AAPL", "symbol": "AAPL",
                "setup_market_id": None, "market_id": None, "name": "Base strategy"}
    linked = asyncio.run(StrategyToolAdapter().execute(
        strategy=strategy, resolution_source="owner"))["data"]
    assert linked.name == "Base strategy" and linked.symbol == "AAPL"
    assert linked.pair is None and linked.quote_currency is None
    assert linked.pair_identity == "unknown"
    strategy.update(symbol="BTC", setup_symbol="BTC", market_id=72, setup_market_id=71,
                    market_asset_symbol="BTC", market_quote_currency="EUR",
                    market_active=True, market_venue="BINANCE")
    conflicting = asyncio.run(StrategyToolAdapter().execute(
        strategy=strategy, resolution_source="owner"))["data"]
    assert conflicting.market_id == 72 and conflicting.pair is None
    assert conflicting.quote_currency is None and conflicting.pair_identity == "unknown"


def test_stored_slash_and_concatenated_symbols_project_canonical_base_only_with_market_proof():
    from backend.services.finn_v2_tool_adapters.setup_tool_adapter import SetupToolAdapter
    from backend.services.finn_v2_tool_adapters.strategy_tool_adapter import StrategyToolAdapter
    setup = {"id": 9, "symbol": "BTC/EUR", "market_id": 19,
             "market_asset_symbol": "BTC", "quote_currency": "EUR",
             "market_active": True, "venue": "BINANCE"}
    data = asyncio.run(SetupToolAdapter().execute(
        setup=setup, resolution_source="owner"))["data"]
    assert data.symbol == "BTC" and data.pair == "BTC/EUR"
    strategy = {"id": 11, "setup_id": 9, "symbol": "BTCEUR", "setup_symbol": "BTC/EUR",
                "market_id": 19, "setup_market_id": 19,
                "market_asset_symbol": "BTC", "market_quote_currency": "EUR",
                "market_active": True, "market_venue": "BINANCE"}
    linked = asyncio.run(StrategyToolAdapter().execute(
        strategy=strategy, resolution_source="owner"))["data"]
    assert linked.symbol == "BTC" and linked.pair == "BTC/EUR"


def test_marketless_selected_plan_does_not_use_catalog_price_unit_as_trade_quote():
    setup = {"id": 9, "symbol": "AAPL", "market_id": None,
             "quote_currency": None}
    for quote in ("USD", "EUR"):
        FinnV2ToolExecutionService._verify_setup_pair(
            setup, {"asset": f"AAPL/{quote}", "quote_currency": quote})
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        FinnV2ToolExecutionService._verify_setup_pair(
            setup, {"asset": "AAPL/USD", "quote_currency": "EUR"})
    setup["quote_currency"] = "USD"
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        FinnV2ToolExecutionService._verify_setup_pair(
            setup, {"asset": "AAPL/EUR", "quote_currency": "EUR"})
