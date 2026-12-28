from datetime import datetime,timezone

from backend.domain.broker_account_identity import BrokerAccountIdentity
from backend.services.broker_account_aggregation import account_reading,aggregate_accounts
from backend.services.portfolio_overview_service import project_portfolio

NOW=datetime(2026,12,26,12,tzinfo=timezone.utc)


def context(partial=False):
    identities=[BrokerAccountIdentity(11,21,31,1,'bitvavo','eu'),BrokerAccountIdentity(11,22,32,1,'bybit','eu')]
    raw={};readings=[]
    for i,identity in enumerate(identities):
        qty=2+i;price=100*(i+1);cash=10*(i+1)
        account={**identity.public_binding(),'connection_id':identity.connection_id,
            'connection_fingerprint':('a' if i==0 else 'b')*64,'exchange_name':identity.broker_name,
            'positions':{'BTC':qty},'prices_eur':{} if partial and i==1 else {'BTC':price},
            'position_value_eur':None if partial and i==1 else qty*price,
            'total_eur':cash,'cash_eur':cash,'observed_at':NOW,'as_of':NOW,'balance_time_basis':'provider'}
        raw[identity.connection_id]=account
        reading=account_reading(identity,account,now=NOW);reading['display_label']=identity.broker_name
        readings.append(reading)
    return {'accounts':readings,'combined':aggregate_accounts(user_id=11,identities=identities,readings=readings),'_raw_accounts':raw}


def payload(partial=False):
    return {'read_at':NOW,'broker_context':context(partial),'account_allocations':{21:{101:5},22:{102:6}},
        'bots':[{'bot_id':101+i,'broker_connection_id':21+i,'broker_credential_version':1,
                 'symbol':'BTC','is_live':True,'portfolio_initialized':True,'qty':1,'cash':None,
                 'invested':50,'realized_pnl':0,'budget_total':100} for i in range(2)]}


def test_shared_read_dto_values_each_bot_on_its_account_without_adding_bot_equity():
    result=project_portfolio(payload(),environment='live')
    assert result.global_.total_equity==830
    assert result.global_.cash_balance==30
    assert result.global_.current_position_value==800
    assert [bot.position_value_eur for bot in result.bots]==[100,200]
    assert [bot.cash_eur for bot in result.bots]==[5,6]
    assert [bot.broker_binding_status for bot in result.bots]==['bound','bound']
    assert [account.equity_eur for account in result.broker_accounts]==[210,620]
    assert result.global_.realized_pnl is None and result.global_.unrealized_pnl is None


def test_partial_other_account_preserves_known_quantities_cash_source_and_first_account():
    result=project_portfolio(payload(partial=True),environment='live')
    assert result.global_.total_equity is None and result.valuation_available is False
    assert result.broker_accounts[0].equity_eur==210
    other=result.broker_accounts[1]
    assert other.cash_eur==20 and other.equity_eur is None and other.as_of==NOW
    assert other.holdings[0].quantity==3 and other.holdings[0].value_eur is None
    assert result.bots[0].position_value_eur==100 and result.bots[1].position_value_eur is None
    assert result.bots[1].broker_binding_status=='bound'


def test_available_cash_scope_requires_a_finite_returned_owner_broker_total():
    data = payload()
    data['broker_context']['accounts'][1]['available_cash_eur'] = None
    result = project_portfolio(data, environment='live')
    assert result.available_cash_eur is None
    assert result.available_cash_scope == 'unavailable'
    assert result.aggregate_scope == 'owner_environment'
    filtered = project_portfolio(payload(), asset='BTC', environment='live')
    assert filtered.available_cash_eur is None
    assert filtered.available_cash_scope == 'unavailable'
    assert filtered.aggregate_scope == 'asset_filtered'


def test_broker_holdings_do_not_cover_another_accounts_bot_position():
    data=payload();data['bots'][0]['qty']=3
    result=project_portfolio(data,environment='live')
    assert result.bots[0].position_value_eur is None
    assert result.bots[1].position_value_eur==200
    assert result.global_.total_equity==830


def test_paper_projection_ignores_all_live_accounts():
    data=payload();data['bots'].append({'bot_id':201,'symbol':'BTC','is_live':False,
        'portfolio_initialized':True,'price_available':True,'cash':50,'qty':1,
        'position_value':100,'invested':70,'realized_pnl':0,'budget_total':100})
    result=project_portfolio(data,environment='paper')
    assert result.global_.total_equity==150
    assert [bot.bot_id for bot in result.bots]==[201] and result.broker_accounts==[]


def test_shared_public_dto_does_not_publish_overflowing_combined_free_cash():
    import json
    data=payload()
    for reading in data['broker_context']['accounts']:
        reading['available_cash_eur']=1e308
        reading['reserved_cash_eur']=1e308
    data['broker_context']['combined'].update(status='incomplete',total_equity=None)
    result=project_portfolio(data,environment='live')
    assert result.available_cash_eur is None and result.reserved_cash_eur is None
    public=json.loads(result.model_dump_json(by_alias=True))
    assert public['available_cash_eur'] is None and public['reserved_cash_eur'] is None
    assert public['broker_accounts'][0]['available_cash_eur']==1e308
