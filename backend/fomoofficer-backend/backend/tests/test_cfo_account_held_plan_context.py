"""An account-wide Paper summary retains a uniquely proved held-plan source."""
import json
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import pytest
from backend.services.finn_v2_coach_source_fallback import _account_held_plan_context, account_portfolio_coaching_gap
from backend.services.finn_v2_run_service import _minimal_read_answer


def fixture():
    f=json.loads((Path(__file__).parent/'fixtures/cfo_account_multibot_read_context.json').read_text())
    assert f['synthetic_local_only'] is True
    rows=tuple(row for call in f['tool_trace'] for row in (call.get('result')or{}).get('results',[]))
    return f,rows


def test_multibot_account_requires_the_available_unique_held_parent():
    f,rows=fixture()
    portfolio=next(r['data'] for r in rows if r['scope']=='read_portfolio')
    parent,bot,_,decision=_account_held_plan_context(rows,portfolio['bots'],question=f['question'])
    assert parent['pair']=='ETH/EUR' and decision['action']=='hold'
    assert account_portfolio_coaching_gap(question=f['question'],evidence=rows,answer=f['previous_bad_answer'])=='account_held_plan_interpretation_missing'
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text=f['previous_bad_answer'],tool_trace=tuple(f['tool_trace']),
            turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
        conversation_id='public-account-held-plan',user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed', (answer.reason,answer.text)
    assert all(value in answer.text for value in ('€498,00','€490,00','€8,00','€10,00','90–100','50','ETH/EUR',parent['name']))
    assert str(bot['bot_id']) in answer.text and 'hold' in answer.text
    assert '12:21:01 CET' in answer.text and '12:29:01 CET' in answer.text
    assert 'voorzichtige risicostijl' in answer.text and 'wacht' in answer.text.casefold()
    assert 'gepauzeerd in handmatige modus' in answer.text
    assert 'voor één Paper-bot' not in answer.text and 'welke' not in answer.text.casefold()
    assert 'historisch orderpaar' in answer.text and 'geen uitgevoerde order' in answer.text


@pytest.mark.parametrize('bad',['two_held','unknown_qty','cross_asset_duplicate','bad_id','inventory_incomplete',
    'inventory_bounds','wrong_strategy','wrong_setup','missing_score','conflicting_decision','live_status','status_conflict'])
def test_account_held_parent_refuses_ambiguous_or_conflicting_sources(bad):
    f,rows=fixture();portfolios=[r['data'] for r in rows if r['scope']=='read_portfolio'];held=portfolios[0]['bots'][0]
    for portfolio in portfolios:
        bots=portfolio['bots']
        if bad=='two_held':bots[1]['position_qty']=.1
        if bad=='unknown_qty':bots[1]['position_qty']=None
        if bad=='cross_asset_duplicate':bots.append({**bots[0],'symbol':'BTC','position_qty':0})
        if bad=='bad_id':bots[1]['bot_id']=True
    for row in rows:
        data=row.get('data') or {}
        if bad=='inventory_incomplete' and row['scope']=='read_saved_setup_inventory':data['complete']=False
        if bad=='wrong_strategy' and row['scope']=='read_linked_strategy':data['setup_id']=999
        if bad=='wrong_setup' and row['scope']=='read_active_setup':data['setup_id']=999
        if bad=='missing_score' and row['scope']=='read_asset_scores':data['source_status']='unavailable'
        if bad=='live_status' and row['scope']=='read_bot_status':data['is_live']=True
        if bad=='status_conflict' and row['scope']=='read_bot_status':data['operational_status']='active'
    expanded=list(rows)
    if bad=='inventory_bounds':
        row=deepcopy(next(r for r in rows if r['scope']=='read_saved_setup_inventory'))
        next(p for p in row['data']['setups'] if p['setup_id']==held['setup_id'])['min_benchmark_score']=45
        expanded.append(row)
    if bad=='conflicting_decision':
        row=deepcopy(next(r for r in rows if r['scope']=='read_bot_status'))
        row['data']['latest_decision']['action']='buy';expanded.append(row)
    assert _account_held_plan_context(tuple(expanded),portfolios[0]['bots'],question=f['question']) is None


@pytest.mark.parametrize('scope',['status_outer','status_decision','history'])
@pytest.mark.parametrize('field',[None,'setup_id','strategy_id','symbol','pair','quote_currency','market_id','bool_market','bot_pair_bound'])
def test_every_same_bot_decision_observation_keeps_its_declared_identity(scope,field):
    f,rows=fixture();rows=list(rows)
    portfolio=next(r['data'] for r in rows if r['scope']=='read_portfolio')
    held=portfolio['bots'][0]
    row=deepcopy(next(r for r in rows if r['scope']=='read_bot_status'))
    expected=dict(bot_id=held['bot_id'],setup_id=held['setup_id'],strategy_id=held['strategy_id'],
        symbol='ETH',pair='ETH/EUR',quote_currency='EUR',market_id=1,bot_pair_bound=True)
    if scope=='history':
        decision={**row['data']['latest_decision'],**expected,'is_live':False}
        row=dict(scope='read_review_history',status='completed',data=dict(latest_bot_decisions=[decision]))
        observed=decision
    elif scope=='status_decision':
        observed=row['data']['latest_decision'];observed.update(expected)
    else:
        observed=row['data'];observed.update(expected)
    wrong=dict(setup_id=999,strategy_id=999,symbol='BTC',pair='ETH/USDT',quote_currency='USDT',market_id=9,bot_pair_bound=False)
    if field=='bool_market':observed['market_id']=True
    elif field:observed[field]=wrong[field]
    rows.append(row)
    context=_account_held_plan_context(tuple(rows),portfolio['bots'],question=f['question'])
    assert (context is not None) is (field is None)


@pytest.mark.parametrize('suffix',[' Gebruik plan Rustr.',' Ik bedoel Groei.',' Koop nu voor mij.',
    ' Vergelijk met mijn andere plan.',' En mijn bot Rustr?',' Vorige maandag dan?'])
def test_held_account_plan_does_not_authorize_an_extra_unresolved_subject(suffix):
    f,rows=fixture();portfolio=next(r['data'] for r in rows if r['scope']=='read_portfolio')
    assert _account_held_plan_context(rows,portfolio['bots'],question=f['question']+suffix) is None


@pytest.mark.parametrize('scope,field,value',[
    ('read_active_setup','name','Ander plan'),('read_active_setup','min_benchmark_score',45),
    ('read_active_setup','max_benchmark_score',70),('read_active_setup','timeframe','1W'),
    ('read_active_setup','saved_market_condition',{'kind':'none'}),
    ('read_linked_strategy','base_amount',20),('read_linked_strategy','currency','USDT'),
    ('read_linked_strategy','execution_mode','score'),('read_linked_strategy','name','Andere strategie')])
def test_held_account_plan_rejects_same_id_saved_configuration_drift(scope,field,value):
    f,rows=fixture()
    portfolio=next(r['data'] for r in rows if r['scope']=='read_portfolio')
    for row in rows:
        if row['scope']==scope:row['data'][field]=value
    assert _account_held_plan_context(rows,portfolio['bots'],question=f['question']) is None
