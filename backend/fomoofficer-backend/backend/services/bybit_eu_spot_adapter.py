"""Bounded Bybit EU spot READ/preflight helpers. No transfers or wallet writes."""
from uuid import UUID
from decimal import Decimal,InvalidOperation


def require_spot_trade_permission(response):
    if not isinstance(response,dict) or response.get('retCode') != 0:
        raise ValueError('bybit_eu_spot_permission_unverified')
    result=response.get('result')
    if not isinstance(result,dict) or type(result.get('readOnly')) is not int or result['readOnly'] != 0:
        raise ValueError('bybit_eu_spot_permission_unverified')
    permissions=result.get('permissions')
    if not isinstance(permissions,dict) or permissions.get('Spot') != ['SpotTrade']:
        raise ValueError('bybit_eu_spot_permission_unverified')
    if any(value for name,value in permissions.items() if name!='Spot'):
        raise ValueError('bybit_eu_key_permissions_too_broad')


async def verify_spot_trade_access(client,pair):
    if client.id!='bybiteu' or client.hostname!='bybit.eu' or pair.count('/')!=1 or not pair.endswith('/EUR'):
        raise ValueError('bybit_eu_spot_route_unverified')
    response=await client.private_get_v5_user_query_api({})
    require_spot_trade_permission(response)
    response=await client.private_get_v5_order_history({'category':'spot','symbol':pair.replace('/',''),'limit':1})
    if not isinstance(response,dict) or response.get('retCode')!=0 or not isinstance(response.get('result',{}).get('list'),list):
        raise ValueError('bybit_eu_order_history_unverified')


async def lookup_by_client_order_id(client,pair,client_order_id):
    """An empty response or error never proves absence and never triggers resend."""
    if client.id!='bybiteu' or client.hostname!='bybit.eu' or pair.count('/')!=1 or not pair.endswith('/EUR'):
        raise ValueError('bybit_eu_spot_route_unverified')
    response=await client.private_get_v5_order_realtime({'category':'spot','symbol':pair.replace('/',''),
        'orderLinkId':str(UUID(str(client_order_id))),'limit':1})
    if not isinstance(response,dict) or response.get('retCode')!=0:
        raise ValueError('bybit_eu_order_state_unknown')
    orders=response.get('result',{}).get('list')
    if not isinstance(orders,list) or len(orders)!=1 or not isinstance(orders[0],dict):
        raise ValueError('bybit_eu_order_state_unknown')
    order=orders[0]
    if order.get('symbol')!=pair.replace('/','') or order.get('orderLinkId')!=str(client_order_id):
        raise ValueError('bybit_eu_order_identity_mismatch')
    return {'clientOrderId':order['orderLinkId'],'market':pair.replace('/','-'),
            'side':str(order.get('side','')).lower(),'orderType':str(order.get('orderType','')).lower(),
            'orderId':order.get('orderId'),'amount':order.get('qty'),'price':order.get('price')}


def require_spot_balance_coverage(balance):
    """A spot-only valuation cannot silently include loans or derivatives."""
    try:
        info=balance['info']
        if type(info.get('retCode')) is not int or info['retCode']!=0:raise ValueError('unverified balance')
        accounts=info['result']['list']
        if not isinstance(accounts,list) or len(accounts)!=1 or accounts[0].get('accountType')!='UNIFIED':
            raise ValueError('unverified balance scope')
        account=accounts[0]
        for name in ('totalPerpUPL','totalInitialMargin'):
            value=Decimal(account[name])
            if not value.is_finite() or value!=0:raise ValueError('non-spot balance')
        coins=account['coin']
        if not isinstance(coins,list) or len(coins)>200:raise ValueError('unverified balance coverage')
        for coin in coins:
            for name in ('borrowAmount','spotBorrow'):
                value=Decimal(coin[name])
                if not value.is_finite() or value!=0:raise ValueError('borrowed balance')
    except (KeyError,TypeError,ValueError,InvalidOperation):
        raise ValueError('bybit_eu_spot_balance_unverified') from None


def verified_spot_fill_totals(order,base,side,filled_qty,gross_cost,limit_price):
    """Use explicit V5 execution and cumulative fee facts, never inferred fees.

    Accounts returning only a legacy cumulative fee without currency remain
    unresolved. Normalized CCXT fee guesses are not a substitute for feeCoin.
    """
    import time
    from backend.domain.live_order_fee_policy import LIVE_MAX_FEE_RATE
    info=order.get('info');trades=order.get('trades')
    def amount(value):
        if isinstance(value,bool) or value is None:raise ValueError('missing_execution_amount')
        result=Decimal(str(value))
        if not result.is_finite():raise ValueError('invalid_execution_amount')
        return result
    try:
        if not isinstance(info,dict) or not isinstance(trades,list) or not 1<=len(trades)<200:
            raise ValueError('incomplete_execution_coverage')
        limit=amount(limit_price)
        if limit <= 0 or side not in ('buy','sell') or (side=='buy' and gross_cost>filled_qty*limit):
            raise ValueError('unverified_committed_limit')
        pair=f'{base}/EUR';symbol=f'{base}EUR'
        if (order.get('symbol')!=pair or order.get('side')!=side
                or str(info.get('orderId'))!=str(order.get('id'))
                or info.get('symbol')!=symbol or str(info.get('side') or '').lower()!=side
                or info.get('orderType')!='Limit'
                or info.get('orderStatus') not in ('New','PartiallyFilled','Filled','Cancelled','PartiallyFilledCanceled')
                or amount(info.get('cumExecQty'))!=filled_qty
                or amount(info.get('cumExecValue'))!=gross_cost):
            raise ValueError('execution_identity_mismatch')
        cumulative=info.get('cumFeeDetail')
        if not isinstance(cumulative,dict) or not cumulative or any(code not in ('EUR',base) for code in cumulative):
            raise ValueError('cumulative_fee_currency_unverified')
        reported={code:amount(value) for code,value in cumulative.items()}
        seen=set();fills=[];fees={};quantity=Decimal(0);cost=Decimal(0)
        for trade in trades:
            raw=trade.get('info') if isinstance(trade,dict) else None
            if not isinstance(raw,dict):raise ValueError('execution_provenance_missing')
            identifier=str(raw.get('execId') or '')
            if (not identifier or identifier in seen or raw.get('execType')!='Trade'
                    or str(raw.get('orderId'))!=str(order.get('id')) or raw.get('symbol')!=symbol
                    or str(raw.get('side') or '').lower()!=side or trade.get('symbol')!=pair
                    or trade.get('side')!=side or str(trade.get('order'))!=str(order.get('id'))
                    or str(trade.get('id'))!=identifier):
                raise ValueError('execution_identity_mismatch')
            seen.add(identifier)
            qty=amount(raw.get('execQty'));price=amount(raw.get('execPrice'));value=amount(raw.get('execValue'))
            fee=amount(raw.get('execFee'));currency=raw.get('feeCoin');timestamp=int(raw.get('execTime'))
            if (qty<=0 or price<=0 or value<=0 or currency not in ('EUR',base)
                    or abs(qty*price-value)>max(Decimal('0.00000001'),value*Decimal('0.000001'))
                    or timestamp<1262304000000 or timestamp>int(time.time()*1000)+60000
                    or amount(trade.get('amount'))!=qty or amount(trade.get('price'))!=price
                    or amount(trade.get('cost'))!=value or trade.get('timestamp')!=timestamp):
                raise ValueError('execution_value_unverified')
            if (side=='buy' and price>limit) or (side=='sell' and price<limit):
                raise ValueError('execution_outside_committed_limit')
            quantity+=qty;cost+=value;fees[currency]=fees.get(currency,Decimal(0))+fee
            fills.append({'id':identifier,'amount':str(qty),'price':str(price),'fee':str(fee),
                          'fee_currency':currency,'timestamp':timestamp})
        if (quantity!=filled_qty or abs(cost-gross_cost)>max(Decimal('0.00000001'),gross_cost*Decimal('0.000001'))
                or any(fees.get(code,Decimal(0))!=reported.get(code,Decimal(0)) for code in set(fees)|set(reported))):
            raise ValueError('incomplete_execution_coverage')
        fee_eur=fees.get('EUR',Decimal(0));fee_base=fees.get(base,Decimal(0))
        if abs(fee_eur)>gross_cost*LIVE_MAX_FEE_RATE or abs(fee_base)>filled_qty*LIVE_MAX_FEE_RATE:
            raise ValueError('execution_fee_out_of_bounds')
        cash=gross_cost+fee_eur if side=='buy' else gross_cost-fee_eur
        qty=filled_qty-fee_base if side=='buy' else -(filled_qty+fee_base)
        if cash<=0 or (side=='buy' and qty<=0) or (side=='sell' and qty>=0):raise ValueError('invalid_net_execution')
        return cash,qty,{'fee_eur':fee_eur,'fee_base':fee_base,'fills':sorted(fills,key=lambda item:item['id'])}
    except (KeyError,TypeError,ValueError,InvalidOperation,OverflowError):
        raise RuntimeError('Bybit EU complete spot execution provenance unavailable') from None
