"""Locked SDK with local HTTP responses only; no real key or broker request."""
import asyncio
import json
from uuid import UUID

import ccxt
import ccxt.async_support as sdk
import pytest

from backend.services.bybit_eu_spot_adapter import require_spot_trade_permission,lookup_by_client_order_id
from backend.services.exchange_service import ExchangeService

CLIENT_ID='5bc60601-d849-46f8-b497-86cd8bac9d74'


def market():
    return {'id':'BTCEUR','symbol':'BTC/EUR','base':'BTC','quote':'EUR','baseId':'BTC',
            'quoteId':'EUR','type':'spot','spot':True,'margin':False,'swap':False,
            'future':False,'option':False,'contract':False,'active':True,
            'precision':{'amount':0.000001,'price':0.01},
            'limits':{'amount':{'min':0.000001,'max':100},'price':{'min':0.01,'max':1000000},
                      'cost':{'min':1,'max':1000000}},'info':{}}


@pytest.mark.parametrize('bad',[{'readOnly':1},{'readOnly':'0'}, {'permissions':{'Spot':['SpotTrade'],'Wallet':['AccountTransfer']}},
    {'permissions':{'Spot':['SpotTrade'],'ContractTrade':['Order']}},
    {'permissions':{'Spot':[]}}, {'permissions':{'Spot':['SpotTrade','UnknownWrite']}}])
def test_spot_trade_permission_rejects_readonly_unknown_or_broad_write_keys(bad):
    good={'readOnly':0,'permissions':{'Spot':['SpotTrade'],'Wallet':[],'ContractTrade':[]}}
    require_spot_trade_permission({'retCode':0,'result':good})
    with pytest.raises(ValueError):
        require_spot_trade_permission({'retCode':0,'result':{**good,**bad}})


def test_actual_locked_eu_sdk_sends_only_spot_identity_to_eu_host(monkeypatch):
    assert ccxt.__version__=='4.5.98'
    requests=[]
    async def run():
        client=sdk.bybiteu({'apiKey':'local-synthetic-key','secret':'local-synthetic-secret','enableRateLimit':False})
        client.set_markets([market()])
        async def fetch(url,method='GET',headers=None,body=None):
            from backend.services.bybit_eu_transport import require_eu_request
            require_eu_request(url,method,body)
            assert url.startswith('https://api.bybit.eu/')
            requests.append((url,method,json.loads(body) if body else None))
            if '/v5/user/query-api' in url:
                return {'retCode':0,'result':{'readOnly':0,'permissions':{'Spot':['SpotTrade']},
                    'unified':0,'uta':1}}
            if '/v5/account/info' in url:
                return {'retCode':0,'result':{'unifiedMarginStatus':6,'marginMode':'REGULAR_MARGIN'}}
            if '/v5/order/create' in url:
                return {'retCode':0,'retMsg':'OK','result':{'orderId':'synthetic-order-b',
                    'orderLinkId':CLIENT_ID},'time':1798290000000}
            raise AssertionError('unexpected SDK route')
        client.fetch=fetch
        pair=await ExchangeService.require_exact_spot_order_market(client,'BTC','EUR',0.001,50000)
        assert pair=='BTC/EUR'
        order=await ExchangeService.create_order(client,pair,'buy',0.001,50000,
            order_type='limit',client_order_id=CLIENT_ID,operator_id=11)
        assert order['id']=='synthetic-order-b'
        assert order['clientOrderId']==CLIENT_ID
        assert order['symbol']=='BTC/EUR'
    asyncio.run(run())
    writes=[r for r in requests if r[1]=='POST']
    assert len(writes)==1 and '/v5/order/create' in writes[0][0]
    body=writes[0][2]
    assert body['category']=='spot' and body['isLeverage']==0 and body['orderFilter']=='Order'
    assert body['orderType']=='Limit' and body['orderLinkId']==str(UUID(CLIENT_ID))
    assert body['symbol']=='BTCEUR' and body['qty']=='0.001' and body['price']=='50000'
    assert all(not any(forbidden in r[0] for forbidden in ('withdraw','transfer','convert','position/trading')) for r in requests)


@pytest.mark.parametrize('response',[
    {'retCode':0,'result':{'list':[]}},
    {'retCode':0,'result':{'list':[{'symbol':'BTCUSDT','orderLinkId':CLIENT_ID}]}},
    {'retCode':10001,'result':{'list':[]}},
])
def test_unknown_or_wrong_order_lookup_never_means_missing_or_resubmit(response):
    class Client:
        id='bybiteu';hostname='bybit.eu'
        async def private_get_v5_order_realtime(self,params):
            assert params=={'category':'spot','symbol':'BTCEUR','orderLinkId':CLIENT_ID,'limit':1}
            return response
    with pytest.raises(ValueError):
        asyncio.run(lookup_by_client_order_id(Client(),'BTC/EUR',CLIENT_ID))


@pytest.mark.parametrize('bad',[{'borrowAmount':'1'},{'spotBorrow':'0.01'}, {'borrowAmount':None}, {'spotBorrow':'NaN'}])
def test_spot_balance_never_counts_unproved_borrowed_wallet_assets(bad):
    from backend.services.bybit_eu_spot_adapter import require_spot_balance_coverage
    coin={'borrowAmount':'0','spotBorrow':'0'}
    balance={'info':{'retCode':0,'result':{'list':[{'accountType':'UNIFIED','totalPerpUPL':'0',
        'totalInitialMargin':'0','coin':[coin]}]}}}
    require_spot_balance_coverage(balance)
    coin.update(bad)
    with pytest.raises(ValueError):require_spot_balance_coverage(balance)
