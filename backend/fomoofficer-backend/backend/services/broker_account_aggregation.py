"""Pure, complete-coverage account aggregation. Bot ledgers are not account equity."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from math import isfinite

from backend.domain.broker_account_identity import BrokerAccountIdentity, BrokerIdentityError
from backend.services.live_portfolio_history_service import verified_point


def _decimal(value):
    if value is None or isinstance(value, bool):
        raise ValueError('incomplete_account_amount')
    result=Decimal(str(value))
    if not result.is_finite():
        raise ValueError('incomplete_account_amount')
    return result


def account_reading(identity: BrokerAccountIdentity, account: dict | None, *, now=None) -> dict:
    """An unavailable account remains a member, with unknown—not zero—value."""
    result={**identity.public_binding(), 'environment':'live', 'currency':'EUR',
            'status':'incomplete','cash_eur':None,'position_value_eur':None,
            'equity_eur':None,'holdings':[], 'as_of':None,
            'available_cash_eur':None,'reserved_cash_eur':None}
    if not isinstance(account,dict) or account.get('connection_id') != identity.connection_id:
        return result
    if account.get('broker_credential_version') != identity.credential_version:
        return result
    if account.get('broker_name') != identity.broker_name or account.get('broker_region') != identity.region:
        return result
    now=now or datetime.now(timezone.utc)
    observed=account.get('observed_at');source=account.get('as_of')
    if now.tzinfo is None:raise ValueError('aware_clock_required')
    if any(not isinstance(value,datetime) or value.tzinfo is None for value in (observed,source)):
        return result
    if not -60 <= (now-observed).total_seconds() <= 300 or not -60 <= (observed-source).total_seconds() <= 300:
        return result
    try:
        cash=None if account.get('total_eur') is None else _decimal(account['total_eur'])
        free=None if account.get('cash_eur') is None else _decimal(account['cash_eur'])
        if cash is not None and (cash<0 or not isfinite(float(cash))):return result
        if free is not None and (free<0 or not isfinite(float(free)) or (cash is not None and free>cash+Decimal('0.005'))):return result
        positions=account['positions'];prices=account['prices_eur']
        if not isinstance(positions,dict) or not isinstance(prices,dict) or len(positions)>40:return result
        holdings=[]
        for asset,quantity in sorted(positions.items()):
            quantity=_decimal(quantity)
            if not isinstance(asset,str) or not asset or quantity<=0 or not isfinite(float(quantity)):return result
            price=None if asset not in prices else _decimal(prices[asset])
            if price is not None and price<=0:return result
            value=None if price is None else float(quantity*price)
            if value is not None and not isfinite(value):return result
            holdings.append({'asset':asset,'quantity':float(quantity),'value_eur':value})
    except (KeyError,ValueError,TypeError,InvalidOperation,OverflowError):
        return result
    # A missing quote does not erase a verified token quantity or known cash.
    result.update(cash_eur=float(cash) if cash is not None else None,holdings=holdings,as_of=source,
        available_cash_eur=float(free) if free is not None else None,
        reserved_cash_eur=max(0.0,float(cash-free)) if cash is not None and free is not None else None)
    point=verified_point(account)
    if point is None or not all(isfinite(point[name]) for name in ('cash_total_eur','position_value_eur','equity_eur')):
        return result
    result.update(status='complete',position_value_eur=point['position_value_eur'],equity_eur=point['equity_eur'])
    return result


def aggregate_accounts(*, user_id: int, identities: list[BrokerAccountIdentity], readings: list[dict]) -> dict:
    """Every configured account must be represented exactly once at its pinned epoch."""
    expected={identity.connection_id:identity for identity in identities}
    if (len(expected)!=len(identities)
            or any(identity.user_id != user_id for identity in identities)):
        raise BrokerIdentityError('broker_aggregate_identity_mismatch')
    found={reading.get('broker_connection_id'):reading for reading in readings}
    if len(found)!=len(readings) or set(found)!=set(expected):
        raise BrokerIdentityError('broker_aggregate_identity_mismatch')
    result={'environment':'live','currency':'EUR','status':'incomplete',
            'account_count':len(expected),'complete_account_count':0,
            'total_equity':None,'cash_balance':None,'current_position_value':None,
            'result_eur':None,'as_of':None,'holdings':[]}
    for connection_id, reading in found.items():
        binding=expected[connection_id].public_binding()
        if any(reading.get(name)!=value for name,value in binding.items()):
            raise BrokerIdentityError('broker_aggregate_identity_mismatch')
        if reading.get('environment')!='live' or reading.get('currency')!='EUR':
            raise BrokerIdentityError('broker_aggregate_scope_mismatch')
    complete=[r for r in readings if r.get('status')=='complete']
    result['complete_account_count']=len(complete)
    if not readings or len(complete)!=len(readings):
        return result
    try:
        for reading in readings:
            item_cash=_decimal(reading['cash_eur'])
            item_positions=_decimal(reading['position_value_eur'])
            item_equity=_decimal(reading['equity_eur'])
            if (item_cash<0 or item_positions<0 or item_equity<0
                    or abs(item_equity-item_cash-item_positions)>Decimal('0.01')):
                return result
        cash=sum((_decimal(r['cash_eur']) for r in readings),Decimal(0))
        positions=sum((_decimal(r['position_value_eur']) for r in readings),Decimal(0))
        equity=sum((_decimal(r['equity_eur']) for r in readings),Decimal(0))
        if cash<0 or positions<0 or abs(equity-cash-positions)>Decimal('0.01'):
            return result
        times=[r['as_of'] for r in readings]
        if any(not isinstance(value,datetime) or value.tzinfo is None for value in times):
            return result
        holdings={}
        for reading in readings:
            for item in reading['holdings']:
                asset=item['asset']
                quantity=_decimal(item['quantity']);value=_decimal(item['value_eur'])
                if quantity<0 or value<0:return result
                previous=holdings.setdefault(asset,{'asset':asset,'quantity':Decimal(0),'value_eur':Decimal(0)})
                previous['quantity']+=quantity;previous['value_eur']+=value
        holding_value=sum((item['value_eur'] for item in holdings.values()),Decimal(0))
        if abs(holding_value-positions)>Decimal('0.01'):return result
        converted=(float(cash),float(positions),float(equity))
        converted_holdings=[{'asset':v['asset'],'quantity':float(v['quantity']),'value_eur':float(v['value_eur'])}
                            for _,v in sorted(holdings.items())]
        if not all(isfinite(value) for value in converted):return result
        if any(not isfinite(item['quantity']) or not isfinite(item['value_eur']) for item in converted_holdings):return result
    except (KeyError,TypeError,ValueError,InvalidOperation,OverflowError):
        return result
    result.update(status='complete',total_equity=converted[2],cash_balance=converted[0],
        current_position_value=converted[1],as_of=min(times),holdings=converted_holdings)
    # Account-wide result is never synthesized from bot P&L or unmatched periods.
    return result
