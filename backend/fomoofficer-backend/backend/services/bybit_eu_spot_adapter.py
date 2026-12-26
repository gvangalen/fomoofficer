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
