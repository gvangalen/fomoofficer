"""Pure, complete-coverage account aggregation. Bot ledgers are not account equity."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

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
            'equity_eur':None,'holdings':[], 'as_of':None}
    point=verified_point(account)
    if point is None or point['connection_id'] != identity.connection_id:
        return result
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError('aware_clock_required')
    observed_age=(now-point['captured_at']).total_seconds()
    if observed_age < -60 or observed_age > 300:
        return result
    if account.get('broker_credential_version') != identity.credential_version:
        return result
    if account.get('broker_name') != identity.broker_name or account.get('broker_region') != identity.region:
        return result
    result.update(status='complete',cash_eur=point['cash_total_eur'],
        position_value_eur=point['position_value_eur'],equity_eur=point['equity_eur'],
        as_of=point['source_as_of'],holdings=[{'asset':asset,'quantity':quantity,
            'value_eur':quantity*account['prices_eur'][asset]}
            for asset,quantity in sorted(account['positions'].items())])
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
    except (KeyError,TypeError,ValueError,InvalidOperation):
        return result
    result.update(status='complete',total_equity=float(equity),cash_balance=float(cash),
        current_position_value=float(positions),as_of=min(times),holdings=[
            {'asset':v['asset'],'quantity':float(v['quantity']),'value_eur':float(v['value_eur'])}
            for _,v in sorted(holdings.items())])
    # Account-wide result is never synthesized from bot P&L or unmatched periods.
    return result
