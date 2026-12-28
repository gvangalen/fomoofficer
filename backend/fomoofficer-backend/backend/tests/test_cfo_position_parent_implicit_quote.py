"""Implicit instruments come from the owner position's saved graph, never a page quote."""
import asyncio
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace
import pytest
from backend.services.finn_v2_bot_position_coach_answer import current_position_plan_request
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.tests.test_cfo_position_plan_parent import parent_reads


@pytest.mark.parametrize('asset,quote,market', [('BTC','EUR',2), ('BTC','USDT',3), ('SOL','EUR',4), ('AAPL','USD',None)])
@pytest.mark.parametrize('bad', [None, 'inventory', 'instrument', 'multiple', 'duplicate_child'])
def test_implicit_position_instrument_is_verified_before_parent_reads(asset, quote, market, bad):
    question = f'Ik heb meerdere {asset}-plannen en mijn positie staat rood. Welk plan hoort bij mijn positie en wat zou jij nu met mijn bot doen? Lees alleen.'
    assert current_position_plan_request(question)
    source = parent_reads(asset, quote, market)
    instrument, inventory, portfolio = [row['data'] for row in source['results']]
    inventory['quote_currency_filter'] = None
    if bad == 'inventory': inventory['complete'] = False
    if bad == 'instrument': instrument['market_id'] = 999
    if bad == 'multiple': portfolio['bots'].append(dict(portfolio['bots'][0], bot_id=32))
    parent = inventory['setups'][1]
    if bad == 'duplicate_child': inventory['setups'][0]['linked_bots'] = deepcopy(parent['linked_bots'])
    common = {key: parent[key] for key in ('symbol','pair','quote_currency','market_id')}
    projections = {row['scope']: row['data'] for row in source['results']}
    projections.update(read_active_setup=parent,
        read_linked_strategy=dict(common,setup_id=77,strategy_id=12),
        read_linked_bot=dict(common,setup_id=77,strategy_id=12,bot_id=31,is_live=False),
        read_bot_status=dict(bot_id=31,is_live=False),
        read_asset_scores=dict(common,benchmark_score=50),
        read_market_snapshot=dict(common,price=80))
    calls=[]
    async def execute_tool(**kwargs):
        calls.append(kwargs)
        # A model-selected sibling ID is a different owner query. This fake
        # must not return parent 77 for that selector just to make a source
        # graph look coherent after the fact.
        if kwargs['selector'].get('setup_id') == 78:
            return SimpleNamespace(result={},success=False,as_of=None,
                selector=kwargs['selector'],availability='unavailable',
                freshness_status='unknown',source='public_owner_fixture',
                asset=asset,error_codes=['setup_not_found'])
        return SimpleNamespace(result=deepcopy(projections.get(kwargs['tool_name'], {})),
            success=True,as_of=None,selector=kwargs['selector'],availability='available',
            freshness_status='fresh',source='public_owner_fixture',asset=asset,error_codes=[])
    executor = FinnResponsesReadExecutor(session=object(),user_id=7,run_id='implicit-position')
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    executor.named_personal_asset=asset
    executor.named_personal_pair=None
    executor.position_plan_request=dict(asset=asset,quote=None,message=question)
    call = FinnResponsesToolCatalog().validate('get_active_plan_and_strategy',dict(asset=asset))
    # Main's explicit sibling stays a separate owner read. A missing sibling
    # cannot be laundered into the position's parent or a verified answer.
    sibling = replace(call,inputs=dict(asset=asset,setup_id=78,quote_currency='USDT'))
    wrong = asyncio.run(executor(sibling))
    assert 'position_plan_resolution' not in wrong
    assert any(row['selector'].get('setup_id') == 78 for row in calls
               if row['tool_name'] == 'read_active_setup')
    assert not any(row['scope'] == 'read_active_setup' and row['status'] == 'completed'
                   for row in wrong['results'])
    calls.clear()
    # When Main leaves the parent unspecified, only complete owner graph
    # evidence may bind it; all malformed/ambiguous negatives below remain.
    result=asyncio.run(executor(call))
    assert all(row['user_id']==7 for row in calls)
    assert [row['tool_name'] for row in calls[:2]]==['read_saved_setup_inventory','read_portfolio']
    dependent=[row for row in calls if row['tool_name'] in {'read_active_setup','read_linked_strategy','read_linked_bot','read_bot_status'}]
    if bad:
        assert result['position_plan_resolution']['status']=='unresolved'
        assert not dependent
        assert not result.get('turn_request')
    else:
        assert result['position_plan_resolution']['status']=='resolved_current_parent'
        assert result['turn_request']['focused_setup_id']==77
        assert dependent
        assert all(row['selector']['setup_id']==77 and row['selector']['strategy_id']==12
                   and row['selector']['bot_id']==31 and row['selector']['quote_currency']==quote for row in dependent)
        instrument_read=next(row for row in calls if row['tool_name']=='read_active_asset')
        assert instrument_read['selector']['setup_id']==77
        assert 'quote_currency' not in instrument_read['selector']


@pytest.mark.parametrize('tail', ['Mijn bot heet Onbekend.', 'Ik bedoel een ander plan.', 'Koop nu 0,1 BTC.', 'Gebruik het plan van vorig jaar.'])
def test_position_parent_intent_does_not_consume_unknown_names_history_or_actions(tail):
    question='Ik heb meerdere Bitcoin-plannen en mijn positie staat rood. Welk plan hoort bij mijn positie en wat zou jij nu met mijn bot doen? Lees alleen.'
    assert not current_position_plan_request(question+' '+tail)


@pytest.mark.parametrize('quantity', [None, 0])
def test_explicit_pair_read_executor_binds_unique_owner_parent_without_holding_claim(quantity):
    question = 'Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.'
    assert current_position_plan_request(question)
    source = parent_reads('BTC', 'EUR', 2)
    portfolio = source['results'][2]['data']
    portfolio['bots'][0]['position_qty'] = quantity
    rows = {row['scope']: row['data'] for row in source['results']}
    parent = rows['read_saved_setup_inventory']['setups'][1]
    common = {key: parent[key] for key in ('symbol', 'pair', 'quote_currency', 'market_id')}
    rows.update(read_active_setup=parent,
        read_linked_strategy=dict(common, setup_id=77, strategy_id=12),
        read_linked_bot=dict(common, setup_id=77, strategy_id=12, bot_id=31, is_live=False),
        read_bot_status=dict(bot_id=31, is_live=False),
        read_asset_scores=dict(common, benchmark_score=50),
        read_market_snapshot=dict(common, price=80))
    calls = []
    async def execute_tool(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(result=deepcopy(rows.get(kwargs['tool_name'], {})),
            success=True, as_of=None, selector=kwargs['selector'], availability='available',
            freshness_status='fresh', source='public_owner_fixture', asset='BTC', error_codes=[])
    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id='explicit-pair-read')
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    executor.named_personal_asset = 'BTC'
    executor.named_personal_pair = 'BTC/EUR'
    executor.position_plan_request = dict(asset='BTC', quote='EUR', message=question)
    call = FinnResponsesToolCatalog().validate('get_active_plan_and_strategy', {'asset':'BTC'})
    result = asyncio.run(executor(call))
    assert result['position_plan_resolution']['status'] == 'resolved_current_parent'
    bound = [row for row in calls if row['tool_name'] in {'read_active_setup','read_linked_strategy','read_linked_bot'}]
    assert bound and all(row['selector']['setup_id'] == 77 and row['selector']['bot_id'] == 31
                         and row['selector']['quote_currency'] == 'EUR' for row in bound)
    assert portfolio['bots'][0]['position_qty'] == quantity
    portfolio['covered_scopes'] = ['paper_bot_portfolio_valuation']
    portfolio['bots'].append(dict(bot_id=32, setup_id=78, strategy_id=13,
        symbol='BTC', pair='BTC/EUR', is_live=False, position_qty='NaN'))
    calls.clear()
    ambiguous = asyncio.run(executor(call))
    assert ambiguous['position_plan_resolution']['status'] == 'unresolved'
    assert not [row for row in calls if row['tool_name'] in {'read_active_setup','read_linked_strategy','read_linked_bot'}]
    portfolio['bots'].pop()
    # A contradictory portfolio instrument cannot become the read target.
    portfolio['bots'][0].update(symbol='BTC/USDT', pair='BTC/EUR', quote_currency='EUR')
    calls.clear()
    rejected = asyncio.run(executor(call))
    assert rejected['position_plan_resolution']['status'] == 'unresolved'
    assert not [row for row in calls if row['tool_name'] in {'read_active_setup','read_linked_strategy','read_linked_bot'}]
    # A model/page quote alone is not the user's explicit pair selection.
    portfolio['bots'][0].update(symbol='BTC', pair=None, quote_currency=None)
    implicit_message = ('Mijn Bitcoinpositie staat rood en ik heb meerdere plannen. '
                        'Wat zou jij in mijn situatie doen? Lees alleen.')
    assert current_position_plan_request(implicit_message)
    executor.position_plan_request = dict(asset='BTC', quote='EUR', message=implicit_message)
    calls.clear()
    no_user_pair = asyncio.run(executor(call))
    assert no_user_pair['position_plan_resolution']['status'] == 'unresolved'
    assert not [row for row in calls if row['tool_name'] in {'read_active_setup','read_linked_strategy','read_linked_bot'}]


@pytest.mark.parametrize('amount,display', [(9.88,'€9,88'), (10.5,'€10,50')])
def test_separate_fill_keeps_fractional_amount_and_its_own_date(amount, display):
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    from backend.tests.test_cfo_runtime_parent_regressions import history_calls
    from backend.tests.test_cfo_live_partial_context_regressions import B26
    rows=[]
    for call in history_calls():
        for row in call['result']['results']:
            if row['scope']=='read_review_history':
                row['data']['paper_fills'][0]['filled_amount_eur']=amount
            rows.append(row)
    facts=known_read_facts(B26,tuple(rows),'nl','Europe/Amsterdam')
    fill=next(line for line in facts if 'afzonderlijke Paper-uitvoering' in line)
    assert display in fill and '€None' not in fill
    assert '2026-12-20' in fill and '27 november' not in fill
    assert 'zonder vastgelegde besliskoppeling' in fill and 'zonder vastgelegd orderpaar' in fill
