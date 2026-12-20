"""Account advice completes the uniquely held owner's existing source reads."""
import asyncio
from copy import deepcopy
from types import SimpleNamespace
import pytest
from backend.tests.test_cfo_account_held_plan_context import fixture
from backend.services.finn_v2_coach_source_fallback import account_held_plan_read_target
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
DEPENDENT={'read_active_asset','read_active_setup','read_linked_strategy','read_asset_scores','read_linked_bot','read_bot_status','read_review_history'}


def test_required_account_target_uses_base_context_not_dependent_sources_or_page():
    f,rows=fixture();base=tuple(r for r in rows if r['scope'] in {'read_portfolio','read_saved_setup_inventory'})
    target=account_held_plan_read_target(f['question'],base)
    assert target and target['asset']=='ETH' and target['quote_currency']=='EUR' and target['market_id']==1
    held=next(r['data']['bots'][0] for r in base if r['scope']=='read_portfolio')
    assert all(target[k]==held[k] for k in ('bot_id','setup_id','strategy_id'))
    assert target['environment']=='paper'


@pytest.mark.parametrize('instrument',[('ETH','EUR',1),('AAPL','USD',None),('SPY','USD',None)])
@pytest.mark.parametrize('bad',[None,'two_positions','unknown_quantity','incomplete_inventory','live_portfolio','extra_subject','changed_parent','changed_market','changed_band','changed_strategy','budget','slow'])
def test_existing_read_executor_finishes_owner_held_plan_reads(bad,monkeypatch,instrument):
    f,rows=fixture();rows=deepcopy(list(rows))
    asset,quote,market=instrument
    def scope_instrument(value):
        if isinstance(value,dict):
            if value.get('symbol')=='ETH':
                value['symbol']=asset
                if 'pair' in value:value['pair']=f'{asset}/{quote}'
                if 'quote_currency' in value:value['quote_currency']=quote
                if 'market_id' in value:value['market_id']=market
                if 'price_quote_currency' in value:value['price_quote_currency']=quote
            for child in value.values():scope_instrument(child)
        elif isinstance(value,list):
            for child in value:scope_instrument(child)
    if asset!='ETH':
        for row in rows:
            scope_instrument(row['data'])
            if row.get('asset')=='ETH':row['asset']=asset
            if row['scope']=='read_linked_bot':row['data'].update(pair=None,quote_currency=None)
    projections={r['scope']:r['data'] for r in rows}
    parent=next(r['data'] for r in rows if r['scope']=='read_active_setup')
    projections['read_active_asset']={k:parent[k] for k in ('symbol','pair','quote_currency','market_id')}
    if market is None:projections['read_active_asset']['pair']=None
    if bad=='two_positions':projections['read_portfolio']['bots'][1]['position_qty']=.1
    if bad=='unknown_quantity':projections['read_portfolio']['bots'][1]['position_qty']=None
    if bad=='incomplete_inventory':projections['read_saved_setup_inventory']['complete']=False
    if bad=='live_portfolio':projections['read_portfolio']['environment']='live'
    if bad=='changed_parent':projections['read_linked_strategy']['setup_id']=999
    if bad=='changed_market':projections['read_asset_scores']['market_id']=999
    if bad=='changed_band':projections['read_active_setup']['min_benchmark_score']=45
    if bad=='changed_strategy':projections['read_linked_strategy']['base_amount']=20
    if bad=='budget':
        clocks=iter([0.,17.1]);monkeypatch.setattr('backend.services.finn_v2_responses_read_executor.monotonic',lambda:next(clocks))
    if bad=='slow':
        clocks=iter([0.,16.99,0.]);monkeypatch.setattr('backend.services.finn_v2_responses_read_executor.monotonic',lambda:next(clocks,0.))
    calls=[]
    async def execute_tool(**kwargs):
        calls.append(kwargs);scope=kwargs['tool_name']
        if bad=='slow' and scope=='read_active_asset':await asyncio.sleep(.05)
        return SimpleNamespace(result=deepcopy(projections.get(scope,{})),success=True,as_of=None,
            selector=kwargs['selector'],availability='available',freshness_status='fresh',
            source='public_owner_fixture',asset=asset if scope in DEPENDENT else None,error_codes=[])
    executor=FinnResponsesReadExecutor(session=object(),user_id=7,run_id='account-required-read')
    executor.reads=SimpleNamespace(execute_tool=execute_tool)
    executor.account_plan_question=f['question']+(' Gebruik plan Rustr.' if bad=='extra_subject' else '')
    call=FinnResponsesToolCatalog().validate('get_personal_coaching_context',{})
    result=asyncio.run(executor(call))
    assert all(c['user_id']==7 and c['run_id']=='account-required-read' for c in calls)
    dependent=[c for c in calls if c['tool_name'] in DEPENDENT]
    if bad not in (None,'changed_parent','changed_market','changed_band','changed_strategy'):
        if bad=='slow':assert [c['tool_name'] for c in dependent]==['read_active_asset']
        else:assert not dependent
        if bad in {'budget','slow'}:
            assert any(r['scope']=='read_portfolio' and r['status']=='completed' for r in result['results'])
            assert len([r for r in result['results'] if r.get('reason')=='account_plan_read_budget_exhausted'])==7
    else:
        assert {c['tool_name'] for c in dependent}==DEPENDENT
        target=account_held_plan_read_target(f['question'],tuple(r for r in rows if r['scope'] in {'read_portfolio','read_saved_setup_inventory'}))
        assert all(all(c['selector'].get(k)==target[k] for k in ('setup_id','strategy_id','bot_id','quote_currency','market_id')) for c in dependent)
        changed=[r for r in result['results'] if r.get('reason')=='account_held_plan_parent_changed']
        assert bool(changed)==(bad in {'changed_parent','changed_market','changed_band','changed_strategy'})
        if changed:assert changed[0]['data'] is None


def test_explicit_paper_account_read_does_not_mix_same_owner_live_bots():
    f,rows=fixture();projections={r['scope']:deepcopy(r['data']) for r in rows}
    parent=projections['read_active_setup'];projections['read_active_asset']={k:parent[k] for k in ('symbol','pair','quote_currency','market_id')}
    paper=deepcopy(projections['read_portfolio']);paper['environment']='paper'
    mixed=deepcopy(paper);mixed['environment']=None
    mixed['bots'].append({**mixed['bots'][0],'bot_id':999,'is_live':True})
    calls=[]
    async def execute_tool(**kwargs):
        calls.append(kwargs);scope=kwargs['tool_name']
        data=(paper if kwargs['selector'].get('environment')=='paper' else mixed) if scope=='read_portfolio' else projections.get(scope,{})
        return SimpleNamespace(result=deepcopy(data),success=True,as_of=None,selector=kwargs['selector'],
            availability='available',freshness_status='fresh',source='public_owner_fixture',
            asset='ETH' if scope in DEPENDENT else None,error_codes=[])
    executor=FinnResponsesReadExecutor(session=object(),user_id=7,run_id='mixed-owner-paper')
    executor.reads=SimpleNamespace(execute_tool=execute_tool);executor.account_plan_question=f['question']
    result=asyncio.run(executor(FinnResponsesToolCatalog().validate('get_personal_coaching_context',{})))
    portfolio=next(c for c in calls if c['tool_name']=='read_portfolio')
    assert portfolio['selector']=={'environment':'paper'}
    assert {c['tool_name'] for c in calls if c['tool_name'] in DEPENDENT}==DEPENDENT
    assert all(c['user_id']==7 for c in calls)
    assert not any(bot.get('is_live') is True for r in result['results'] if r['scope']=='read_portfolio' for bot in r['data']['bots'])
