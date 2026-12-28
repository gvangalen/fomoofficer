"""Selected account exposure and owner-wide ceilings remain separate controls."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from backend.schemas.bot_schema import BotManualOrderSchema
from backend.services import bot_service as module
from backend.services.bot_service import BotService


def service(monkeypatch,orders):
    monkeypatch.setattr(module,'LIVE_PORTFOLIO_DAILY_LIMIT_EUR',0)
    instance=BotService(SimpleNamespace())
    instance.repository=SimpleNamespace(
        get_live_daily_spend=AsyncMock(return_value=0),
        get_live_pending_order_exposure=AsyncMock(return_value=orders))
    instance._live_exchange_portfolio_context=AsyncMock(return_value={
        'total_equity':100,'current_position_value':0,'asset_values':{'BTC':0},'exchange':'bitvavo'})
    return instance


def bot():
    return {'id':21,'is_live':True,'symbol':'BTC','broker_connection_id':1,
            'broker_credential_version':1,'max_asset_exposure_pct':100}


def payload():
    return BotManualOrderSchema(bot_id=21,symbol='BTC',side='buy',quantity=0.1,price=100)


def test_other_account_pending_notional_does_not_inflate_selected_account_exposure(monkeypatch):
    instance=service(monkeypatch,[{'side':'buy','symbol':'BTC','notional_eur':90,'broker_connection_id':2,'broker_credential_version':1}])
    result=asyncio.run(instance.require_live_order_risk_context(11,bot(),payload(),10))
    checks={check['code']:check for check in result['checks']}
    # Owner admission reserves the 10% fee ceiling, but the second
    # broker's exposure must not be added to the selected account.
    assert checks['portfolio_daily_spend']['pending_eur']==99
    assert checks['portfolio_exposure']['projected_pct']==10


def test_same_account_pending_exposure_remains_enforced(monkeypatch):
    instance=service(monkeypatch,[{'side':'buy','symbol':'BTC','notional_eur':90,'broker_connection_id':1,'broker_credential_version':1}])
    with pytest.raises(HTTPException) as exc:
        asyncio.run(instance.require_live_order_risk_context(11,bot(),payload(),10))
    assert exc.value.detail['code']=='LIVE_PORTFOLIO_EXPOSURE_LIMIT'


def test_owner_wide_daily_ceiling_still_includes_other_account_pending(monkeypatch):
    instance=service(monkeypatch,[{'side':'buy','symbol':'BTC','notional_eur':90,'broker_connection_id':2,'broker_credential_version':1}])
    monkeypatch.setattr(module,'LIVE_PORTFOLIO_DAILY_LIMIT_EUR',95)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(instance.require_live_order_risk_context(11,bot(),payload(),10))
    assert exc.value.detail['code']=='LIVE_PORTFOLIO_DAILY_LIMIT'
    instance._live_exchange_portfolio_context.assert_not_awaited()


def test_unbound_legacy_pending_order_remains_a_visible_blocker(monkeypatch):
    instance=service(monkeypatch,[{'side':'buy','symbol':'BTC','notional_eur':5,'broker_connection_id':None}])
    with pytest.raises(HTTPException) as exc:
        asyncio.run(instance.require_live_order_risk_context(11,bot(),payload(),10))
    assert exc.value.detail['code']=='LIVE_PENDING_ACCOUNT_UNVERIFIED'
