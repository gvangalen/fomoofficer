import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from backend.services import order_cash_context_service as service

GOAL = "Gewenste verdeling: 20% cash, 50% aandelen/ETF’s, 30% crypto."
PORTFOLIO = {"environment": "paper", "valuation_available": True, "global": {"cash_balance": 300, "total_equity": 1000}, "valuation_as_of": "2026-12-15T12:00:00Z", "bots": [{"bot_id": 9, "position_qty": 10, "position_value_eur": 700}], "broker_holdings": [{"asset": "BTC", "quantity": 10, "value_eur": 700}]}
PREVIEW = {"ok": True, "is_live": False, "side": "buy", "gross_eur": 150, "fee_eur": 1, "quantity": 149 / 70, "bot_id": 9}


def test_purchase_shows_cash_after_order_and_fee_loss_in_equity():
    result = service.cash_consequence(PORTFOLIO, PREVIEW, {"portfolio_goal": GOAL, "paper_cash_alert_below_pct": 10})
    assert result["current_cash_pct"] == 30
    assert result["projected_cash_pct"] == round(150 / 999 * 100, 2)
    assert result["below_target"] is True
    assert result["below_alert"] is False
    assert result["fees_included"] is True


def test_sale_increases_cash_net_of_fees():
    result = service.cash_consequence(PORTFOLIO, {**PREVIEW, "side": "sell", "quantity": 2}, {"portfolio_goal": GOAL})
    assert result["projected_cash_pct"] == round(449 / 1009 * 100, 2)
    assert not result["below_target"]


@pytest.mark.parametrize("goal, expected", [(GOAL, 20), ("Desired allocation: 0% cash, 70% stocks/ETFs, 30% crypto.", 0), ("Gewünschte Verteilung: 20% Geldbestand, 50% Aktien/ETFs, 30% Krypto.", 20), ("Maybe 20% cash?", None), (GOAL + " Example only", None), (GOAL.replace("20%", "99%"), None)])
def test_only_confirmed_canonical_allocations_are_interpreted(goal, expected):
    assert service.confirmed_cash_target(goal) == expected


@pytest.mark.parametrize("change", [{"valuation_available": False}, {"environment": "live"}, {"global": {"cash_balance": None, "total_equity": 1000}}, {"global": {"cash_balance": 300, "total_equity": float("nan")}}, {"global": {"cash_balance": 300, "total_equity": 0}}])
def test_unknown_or_wrong_environment_has_no_invented_percentage(change):
    assert service.cash_consequence({**PORTFOLIO, **change}, PREVIEW, {})["status"] == "unavailable"


def test_live_projection_requires_eur_and_discloses_missing_fees():
    portfolio = {**PORTFOLIO, "environment": "live"}
    preview = {"is_live": True, "side": "buy", "notional_eur": 150, "exchange_pair": "BTC/USDT", "quantity": 150 / 70}
    assert service.cash_consequence(portfolio, preview, {})["status"] == "unavailable"
    assert service.cash_consequence(portfolio, {**preview, "price_currency": "EUR"}, {})["status"] == "unavailable"
    result = service.cash_consequence(portfolio, {**preview, "exchange_pair": "BTC/EUR"}, {"paper_cash_alert_below_pct": 80, "live_cash_alert_below_pct": 20})
    assert result["projected_cash_pct"] == 15
    assert result["below_alert"]
    assert result["fees_included"] is False


def test_owner_scoped_reads_and_existing_preview_are_preserved(monkeypatch):
    async def user(_self, owner):
        assert owner == 7
        return SimpleNamespace(ai_preferences={"portfolio_goal": GOAL})
    async def portfolio(_self, **kwargs):
        assert kwargs == {"user_id": 7, "environment": "paper"}
        return {"data": PORTFOLIO}
    monkeypatch.setattr(service.UserRepository, "get_by_id", user)
    monkeypatch.setattr(service.PortfolioToolAdapter, "execute", portfolio)
    result = asyncio.run(service.add_order_cash_context(object(), 7, PREVIEW))
    assert all(result[key] == value for key, value in PREVIEW.items())
    assert result["portfolio_cash_context"]["below_target"]


def test_blocked_preview_does_not_read_account(monkeypatch):
    read = AsyncMock()
    monkeypatch.setattr(service.UserRepository, "get_by_id", read)
    preview = {"ok": False, "blocked": True, "code": "existing_guard"}
    assert asyncio.run(service.add_order_cash_context(object(), 7, preview)) == preview
    read.assert_not_awaited()


def test_paper_assessment_without_verified_preview_amounts_is_unavailable():
    assessment = {"is_live": False, "side": "buy", "notional_eur": 100, "quantity": 1}
    assert service.cash_consequence(PORTFOLIO, assessment, {})["status"] == "unavailable"


def test_cannot_dispose_more_than_the_valued_snapshot_holding():
    sale = {**PREVIEW, "side": "sell", "quantity": 11}
    assert service.cash_consequence(PORTFOLIO, sale, {})["status"] == "unavailable"


def test_buy_uses_snapshot_mark_when_execution_price_differs():
    # Spend 141 including fee 1 for two units valued at 70 each in the snapshot.
    result = service.cash_consequence(PORTFOLIO, {**PREVIEW, "gross_eur": 141, "quantity": 2}, {})
    assert result["projected_cash_pct"] == round(159 / 999 * 100, 2)


@pytest.mark.parametrize("preflight", [False, True])
def test_api_enrichment_keeps_authenticated_owner_and_validated_bot(monkeypatch, preflight):
    from backend.api import bot_api as api
    session = object()
    payload = SimpleNamespace(bot_id=9)
    worker = SimpleNamespace(session=session, preview_manual_order=AsyncMock(return_value=PREVIEW), preflight_manual_order=AsyncMock(return_value=PREVIEW))
    add_context = AsyncMock(return_value={**PREVIEW, "portfolio_cash_context": {"status": "available"}})
    monkeypatch.setattr(api, "add_order_cash_context", add_context)
    if preflight:
        monkeypatch.setattr(api, "_apply_sensitive_order_rate_limit", lambda **kwargs: None)
        request = SimpleNamespace(state=SimpleNamespace(trace_id="trace"))
        result = asyncio.run(api.preflight_manual_order(payload, request, current_user={"id": 7}, service=worker))
        worker.preflight_manual_order.assert_awaited_once_with(payload, 7, trace_id="trace")
    else:
        monkeypatch.setattr(api, "BotService", lambda db: worker)
        result = asyncio.run(api.preview_manual_order(payload, current_user={"id": 7}, db=session))
        worker.preview_manual_order.assert_awaited_once_with(payload, 7)
    add_context.assert_awaited_once_with(session, 7, PREVIEW, bot_id=9)
    assert result["portfolio_cash_context"]["status"] == "available"


def test_live_consequence_uses_only_selected_account_even_if_combined_is_partial():
    binding={'broker_connection_id':1,'broker_credential_version':2,'broker_name':'bitvavo','broker_region':'eu'}
    account={**binding,'status':'complete','cash_eur':300,'equity_eur':1000,
        'holdings':[{'asset':'BTC','quantity':10,'value_eur':700}],'as_of':'2026-12-15T12:00:00Z'}
    portfolio={**PORTFOLIO,'environment':'live','valuation_available':False,'global':{'cash_balance':None,'total_equity':None},
        'broker_accounts':[account,{'broker_connection_id':2,'broker_credential_version':1,'broker_name':'bybit','broker_region':'eu','status':'incomplete','cash_eur':None,'equity_eur':None,'holdings':[]}]}
    preview={'is_live':True,'side':'buy','notional_eur':150,'exchange_pair':'BTC/EUR','quantity':150/70,'broker_binding':binding}
    result=service.cash_consequence(portfolio,preview,{})
    assert result['status']=='available' and result['current_cash_pct']==30 and result['projected_cash_pct']==15
    for changed in [{'broker_connection_id':2},{'broker_credential_version':1},{'broker_region':'global'},{'broker_connection_id':None}]:
        assert service.cash_consequence(portfolio,{**preview,'broker_binding':{**binding,**changed}}, {})['status']=='unavailable'
    assert service.cash_consequence(portfolio,{key:value for key,value in preview.items() if key!='broker_binding'}, {})['status']=='unavailable'
