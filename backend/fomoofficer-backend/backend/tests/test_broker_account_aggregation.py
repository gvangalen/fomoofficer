from datetime import datetime,timezone,timedelta

import pytest

from backend.domain.broker_account_identity import BrokerAccountIdentity,BrokerIdentityError
from backend.services.broker_account_aggregation import account_reading,aggregate_accounts

NOW=datetime(2026,12,26,12,tzinfo=timezone.utc)


def account(identity,qty,cash):
    return {'connection_id':identity.connection_id,'connection_fingerprint':'a'*64,
            'exchange_name':identity.broker_name,'broker_name':identity.broker_name,
            'broker_region':identity.region,'broker_credential_version':identity.credential_version,
            'positions':{'BTC':qty} if qty else {},'prices_eur':{'BTC':100} if qty else {},'position_value_eur':qty*100,
            'total_eur':cash,'cash_eur':cash,'observed_at':NOW,'as_of':NOW,
            'balance_time_basis':'provider'}


def inputs():
    ids=[BrokerAccountIdentity(11,21,31,1,'bitvavo','eu'),
         BrokerAccountIdentity(11,22,32,1,'bybit','eu')]
    return ids,[account_reading(ids[0],account(ids[0],2,10),now=NOW),
                account_reading(ids[1],account(ids[1],3,20),now=NOW)]


def test_two_brokers_same_asset_are_aggregated_once_without_bot_equity():
    ids,readings=inputs()
    result=aggregate_accounts(user_id=11,identities=ids,readings=readings)
    assert result['status']=='complete'
    assert result['total_equity']==530
    assert result['cash_balance']==30
    assert result['current_position_value']==500
    assert result['holdings']==[{'asset':'BTC','quantity':5,'value_eur':500}]
    assert result['result_eur'] is None


@pytest.mark.parametrize('bad',['unreachable','stale','wrong_epoch','wrong_region','partial_quotes'])
def test_one_unavailable_account_leaves_global_amounts_unknown(bad):
    ids,readings=inputs();raw=account(ids[1],3,20)
    if bad=='unreachable':raw=None
    elif bad=='stale':raw['observed_at']=NOW-timedelta(seconds=400);raw['as_of']=raw['observed_at']
    elif bad=='wrong_epoch':raw['broker_credential_version']=2
    elif bad=='wrong_region':raw['broker_region']='global'
    else:raw['prices_eur']={}
    readings[1]=account_reading(ids[1],raw,now=NOW)
    result=aggregate_accounts(user_id=11,identities=ids,readings=readings)
    assert result['status']=='incomplete'
    assert result['account_count']==2 and result['complete_account_count']==1
    assert result['total_equity'] is None and result['cash_balance'] is None
    assert result['result_eur'] is None and result['holdings']==[]
    assert readings[0]['equity_eur']==210


def test_paper_other_owner_missing_member_and_duplicate_member_never_enter_live_total():
    ids,readings=inputs()
    for owner,identities,values in [(12,ids,readings),(11,ids,readings[:1]),
                                   (11,ids+[ids[0]],readings+[readings[0]]),
                                   (11,ids,[{**readings[0],'environment':'paper'},readings[1]])]:
        with pytest.raises(BrokerIdentityError):
            aggregate_accounts(user_id=owner,identities=identities,readings=values)


def test_single_bitvavo_valuation_is_preserved_and_zero_is_not_missing():
    ids,_=inputs();reading=account_reading(ids[0],account(ids[0],0,0),now=NOW)
    result=aggregate_accounts(user_id=11,identities=ids[:1],readings=[reading])
    assert result['status']=='complete' and result['total_equity']==0


def test_finite_individual_accounts_cannot_overflow_combined_json_numbers():
    ids,readings=inputs()
    for reading in readings:
        reading.update(cash_eur=1e308,position_value_eur=0,equity_eur=1e308,holdings=[])
    result=aggregate_accounts(user_id=11,identities=ids,readings=readings)
    assert result['status']=='incomplete' and result['total_equity'] is None


def test_known_free_cash_and_token_quantity_survive_unknown_total_cash():
    from backend.domain.broker_account_identity import BrokerAccountIdentity
    now=datetime.now(timezone.utc)
    identity=BrokerAccountIdentity(11,1,1,1,'bitvavo','eu')
    raw={**identity.public_binding(),'connection_id':1,'observed_at':now,'as_of':now,
        'cash_eur':50,'total_eur':None,'positions':{'BTC':2},'prices_eur':{},
        'position_value_eur':None,'balance_time_basis':'provider'}
    reading=account_reading(identity,raw,now=now)
    assert reading['status']=='incomplete' and reading['cash_eur'] is None
    assert reading['available_cash_eur']==50 and reading['reserved_cash_eur'] is None
    assert reading['holdings']==[{'asset':'BTC','quantity':2,'value_eur':None}]
    assert reading['as_of']==now and reading['equity_eur'] is None
