"""Pinned V5 spot execution facts, including fees, are required before booking."""
from copy import deepcopy
from decimal import Decimal
from time import time

import ccxt.async_support as ccxt
import pytest

from backend.services.bot_live_reconciliation import _exact_eur_net_fill_totals


def order(side='buy',currency='BTC',fee='0.000002'):
    timestamp=int(time()*1000)
    market={'id':'BTCEUR','symbol':'BTC/EUR','base':'BTC','quote':'EUR','baseId':'BTC','quoteId':'EUR',
            'type':'spot','spot':True,'swap':False,'future':False,'contract':False,'linear':False,'inverse':False,
            'precision':{'amount':1e-8,'price':.01},'limits':{}}
    client=ccxt.bybiteu();client.set_markets([market])
    info={'orderId':'synthetic-order','orderLinkId':'5a297e82-bb6c-402b-8b5a-8be3d119fa72','symbol':'BTCEUR',
          'side':side.title(),'orderType':'Limit','orderStatus':'Filled','qty':'0.001',
          'cumExecQty':'0.001','cumExecValue':'50','avgPrice':'50000','price':'50000',
          'cumFeeDetail':{currency:fee}}
    trade={'orderId':info['orderId'],'execId':'synthetic-fill','symbol':'BTCEUR','side':side.title(),
           'execType':'Trade','execQty':'.001','execPrice':'50000','execValue':'50',
           'execFee':fee,'feeCoin':currency,'execTime':str(timestamp),'isMaker':False}
    parsed=client.parse_order(info,market)
    parsed['trades']=[client.parse_trade(trade,market)]
    return parsed


@pytest.mark.parametrize('side,currency,fee,net_cash,net_qty',[
    ('buy','BTC','0.000002','50','.000998'),('buy','EUR','.1','50.1','.001'),
    ('sell','EUR','.1','49.9','-.001'),('buy','EUR','-.01','49.99','.001')])
def test_pinned_eu_sdk_fills_book_actual_fee_currency(side,currency,fee,net_cash,net_qty):
    cash,qty,meta=_exact_eur_net_fill_totals(order(side,currency,fee),'bybit','BTC',side,Decimal('.001'),Decimal('50'),Decimal('50000'))
    assert cash==Decimal(net_cash) and qty==Decimal(net_qty)
    assert meta['fills'][0]['id']=='synthetic-fill'


@pytest.mark.parametrize('change',[
    'missing_trades','duplicate_fill','missing_fee_coin','foreign_order','wrong_symbol','missing_cumulative_fees',
    'partial_trades','wrong_fee','derivative_execution','future_time','guessed_fee_currency','wrong_client_cost'])
def test_unproved_execution_never_becomes_a_fill(change):
    value=deepcopy(order())
    if change=='missing_trades':value.pop('trades')
    elif change=='duplicate_fill':value['trades']*=2
    elif change=='missing_fee_coin':value['trades'][0]['info'].pop('feeCoin')
    elif change=='foreign_order':value['trades'][0]['info']['orderId']='other'
    elif change=='wrong_symbol':value['trades'][0]['info']['symbol']='BTCUSDT'
    elif change=='missing_cumulative_fees':value['info'].pop('cumFeeDetail')
    elif change=='partial_trades':value['info']['cumExecQty']='.002'
    elif change=='wrong_fee':value['info']['cumFeeDetail']['BTC']='.000003'
    elif change=='derivative_execution':value['trades'][0]['info']['execType']='Funding'
    elif change=='future_time':value['trades'][0]['info']['execTime']=str(int(time()*1000)+120000)
    elif change=='guessed_fee_currency':value['trades'][0]['info'].pop('feeCoin');value['trades'][0]['fee']={'currency':'BTC','cost':.000002}
    elif change=='wrong_client_cost':value['trades'][0]['cost']=60
    with pytest.raises(RuntimeError):_exact_eur_net_fill_totals(value,'bybit','BTC','buy',Decimal('.001'),Decimal('50'),Decimal('50000'))


@pytest.mark.parametrize("side,limit", [("buy", "49999"), ("sell", "50001")])
def test_execution_outside_committed_limit_is_not_booked(side, limit):
    with pytest.raises(RuntimeError):
        _exact_eur_net_fill_totals(order(side), "bybit", "BTC", side,
                                   Decimal(".001"), Decimal("50"), Decimal(limit))


def test_unknown_ack_is_not_execution_evidence():
    with pytest.raises(RuntimeError):_exact_eur_net_fill_totals({'id':'synthetic-order','symbol':'BTC/EUR'},'bybit','BTC','buy',Decimal('.001'),Decimal('50'),Decimal('50000'))
