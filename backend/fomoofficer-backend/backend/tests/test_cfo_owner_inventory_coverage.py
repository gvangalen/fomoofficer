"""A compatible subset corroborates a covering owner collection, not a default."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from backend.services.finn_v2_coach_evidence_plan import _ordinary_inventory_rows, ordinary_coach_recovery_subject
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor


def inventories(asset='AAPL',quote='USD',market=None):
    parent=dict(setup_id=7,name='Eigen plan',symbol=asset,pair=f'{asset}/{quote}',quote_currency=quote,
        market_id=market,timeframe='4H',min_benchmark_score=90,max_benchmark_score=100,
        linked_bots=[dict(bot_id=31,strategy_id=12,is_live=False)],
        linked_strategies=[dict(strategy_id=12,name='Eigen strategie')])
    global_row=dict(scope='read_saved_setup_inventory',status='completed',data=dict(complete=True,
        setup_count=1,asset_filter=None,quote_currency_filter=None,timeframe_filter=None,setups=[parent]))
    subset=deepcopy(global_row);subset['data'].update(asset_filter=asset,quote_currency_filter=quote)
    return [global_row,subset]


@pytest.mark.parametrize('asset,quote,market',[('AAPL','USD',None),('BTC','EUR',2),('BTC','USDT',3),('SOL','EUR',4)])
def test_implicit_asset_uniqueness_comes_from_covering_not_equal_quote_subset(asset,quote,market):
    rows=inventories(asset,quote,market)
    assert _ordinary_inventory_rows(tuple(rows),asset=asset,pair=None)==rows[0]['data']['setups']
    assert _ordinary_inventory_rows(tuple(rows[1:]),asset=asset,pair=None) is None


@pytest.mark.parametrize('bad',['empty_subset','extra_id','duplicate_id','name','pair','band',
    'membership','incomplete','count','missing_selector','bot_edge','strategy_edge','empty_edges'])
def test_every_subset_must_agree_with_the_complete_owner_cover(bad):
    rows=inventories();part=rows[1]['data'];parent=part['setups'][0]
    if bad=='empty_subset':part.update(setups=[],setup_count=0)
    if bad=='extra_id':part['setups'].append({**parent,'setup_id':8});part['setup_count']=2
    if bad=='duplicate_id':part['setups'].append(deepcopy(parent));part['setup_count']=2
    if bad=='name':parent['name']='Ander plan'
    if bad=='pair':parent['pair']='AAPL/EUR'
    if bad=='band':parent['min_benchmark_score']=45
    if bad=='membership':part['quote_currency_filter']='EUR'
    if bad=='incomplete':rows[0]['data']['complete']=False
    if bad=='count':part['setup_count']=2
    if bad=='missing_selector':part.pop('timeframe_filter')
    if bad=='bot_edge':parent['linked_bots'][0]['bot_id']=999
    if bad=='strategy_edge':parent['linked_strategies'][0]['strategy_id']=999
    if bad=='empty_edges':parent['linked_bots']=[]
    assert _ordinary_inventory_rows(tuple(rows),asset='AAPL',pair=None) is None


def test_covering_keeps_other_quote_parent_visible_and_timeframe_subset_has_no_authority():
    rows=inventories('BTC','EUR',2)
    rows[0]['data']['setups'].append({**rows[0]['data']['setups'][0],'setup_id':8,'name':'Ander paar',
        'pair':'BTC/USDT','quote_currency':'USDT','market_id':3})
    rows[0]['data']['setup_count']=2
    result=_ordinary_inventory_rows(tuple(rows),asset='BTC',pair=None)
    assert result is not None and len(result)==2
    rows=inventories();rows[1]['data']['timeframe_filter']='4H'
    assert _ordinary_inventory_rows(tuple(rows),asset='AAPL',pair=None)==rows[0]['data']['setups']
    assert _ordinary_inventory_rows(tuple(rows[1:]),asset='AAPL',pair=None) is None


@pytest.mark.parametrize('fixture_name',['cfo_generic_owner_covering_read_context.json','cfo_current_score_owner_read_context.json'])
def test_generic_owner_bot_recovery_uses_complete_sources_while_page_is_ineligible(fixture_name):
    f=json.loads((Path(__file__).parent/'fixtures'/fixture_name).read_text())
    assert f['synthetic_local_only'] is True
    q=f['question'];trace=tuple(f['tool_trace']);rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    assert not FinnResponsesFrontDoor._page_bot_reference_is_unqualified(q)
    assert not FinnResponsesFrontDoor._has_explicit_bot_name(q)
    subject=ordinary_coach_recovery_subject(q,f['turn_contract'],rows,tool_trace=trace)
    assert subject is not None
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=trace,turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=q,prepared=prepared,owner_user_id=7,
        conversation_id='generic-proved-owner',user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',(answer.reason,answer.text)
    assert '90–100' in answer.text and '50' in answer.text and ('AAPL/USD' if 'Apple' in q else 'SOL/EUR') in answer.text
    assert 'wacht' in answer.text.casefold() and 'welke opgeslagen bot' not in answer.text.casefold()
    for suffix in (' Gebruik plan Rustr.',' En mijn andere bot?',' Koop nu voor mij.',' Vorige maandag dan?'):
        assert ordinary_coach_recovery_subject(q+suffix,f['turn_contract'],rows,tool_trace=trace) is None


@pytest.mark.parametrize('edge',['linked_bots','linked_strategies'])
def test_generic_owner_recovery_rejects_subset_child_conflict(edge):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    narrow=next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory' and r['data']['quote_currency_filter']=='USD')
    child=narrow['setups'][0][edge][0]
    child['bot_id' if edge=='linked_bots' else 'strategy_id']=999
    assert ordinary_coach_recovery_subject(f['question'],f['turn_contract'],rows,tool_trace=tuple(trace)) is None


@pytest.mark.parametrize('unknown_mode',[False,True])
@pytest.mark.parametrize('separate_strategy',[False,True])
@pytest.mark.parametrize('projection',['both','portfolio','inventory'])
def test_generic_bot_never_uses_selected_child_to_hide_owner_sibling(separate_strategy,projection,unknown_mode):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        data=row.get('data') or {}
        if row['scope']=='read_portfolio' and projection in {'both','portfolio'}:
            other=deepcopy(data['bots'][0]);other.update(bot_id=999,position_qty=0)
            if separate_strategy:other['strategy_id']=777
            if unknown_mode:other['is_live']=None
            data['bots'].append(other)
        if row['scope']=='read_saved_setup_inventory' and projection in {'both','inventory'}:
            parent=data['setups'][0];other=deepcopy(parent['linked_bots'][0]);other['bot_id']=999
            if separate_strategy:
                other['strategy_id']=777
                parent['linked_strategies'].append({**parent['linked_strategies'][0],'strategy_id':777})
            if unknown_mode:other['is_live']=None
            parent['linked_bots'].append(other)
    assert ordinary_coach_recovery_subject(f['question'],f['turn_contract'],rows,tool_trace=tuple(trace)) is None


@pytest.mark.parametrize('bad',[None,{},'unknown'])
def test_generic_owner_uniqueness_requires_valid_portfolio_items(bad):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        if row['scope']=='read_portfolio':row['data']['bots'].append(bad)
    assert ordinary_coach_recovery_subject(f['question'],f['turn_contract'],rows,tool_trace=tuple(trace)) is None


@pytest.mark.parametrize('paper_explicit',[False,True])
def test_generic_bot_needs_environment_or_owner_uniqueness(paper_explicit):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_current_score_owner_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        data=row.get('data') or {}
        if row['scope']=='read_portfolio':
            other=deepcopy(data['bots'][0]);other.update(bot_id=999,is_live=True,position_qty=0)
            data['bots'].append(other)
        if row['scope']=='read_saved_setup_inventory':
            parent=data['setups'][0];other=deepcopy(parent['linked_bots'][0]);other.update(bot_id=999,is_live=True)
            parent['linked_bots'].append(other)
    question=f['question'].replace('mijn bot','mijn Paper-bot') if paper_explicit else f['question']
    result=ordinary_coach_recovery_subject(question,f['turn_contract'],rows,tool_trace=tuple(trace))
    assert (result is not None)==paper_explicit


@pytest.mark.parametrize('environment',['paper',None,'missing'])
def test_legacy_missing_child_list_needs_unfiltered_owner_portfolio(environment):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_current_score_owner_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        if row['scope']=='read_saved_setup_inventory':row['data']['setups'][0].pop('linked_bots')
        if row['scope']=='read_portfolio':
            if environment=='missing':row['data'].pop('environment',None)
            else:row['data']['environment']=environment
    result=ordinary_coach_recovery_subject(f['question'],f['turn_contract'],rows,tool_trace=tuple(trace))
    assert (result is not None)==(environment is None)


@pytest.mark.parametrize('bad',['unknown_mode','other_bot','empty','duplicate','malformed'])
def test_legacy_cover_cannot_hide_supplied_subset_children(bad):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        if row['scope']=='read_saved_setup_inventory':
            parent=row['data']['setups'][0]
            if row['data']['quote_currency_filter'] is None:parent.pop('linked_bots')
            elif bad=='unknown_mode':parent['linked_bots'][0]['is_live']=None
            elif bad=='other_bot':parent['linked_bots'][0]['bot_id']=999
            elif bad=='empty':parent['linked_bots']=[]
            elif bad=='duplicate':parent['linked_bots'].append(deepcopy(parent['linked_bots'][0]))
            elif bad=='malformed':parent['linked_bots'].append(None)
    assert ordinary_coach_recovery_subject(f['question'],f['turn_contract'],rows,tool_trace=tuple(trace)) is None


def test_legacy_cover_uses_supplied_equal_subset_children_without_inventing_them():
    rows=inventories()
    rows[0]['data']['setups'][0].pop('linked_bots')
    projected=_ordinary_inventory_rows(tuple(rows),asset='AAPL',pair=None)
    assert projected is not None
    assert projected[0]['linked_bots']==rows[1]['data']['setups'][0]['linked_bots']
    assert 'linked_bots' not in rows[0]['data']['setups'][0]


@pytest.mark.parametrize('kind,field,value',[
    ('linked_bots','setup_id',999),('linked_bots','pair','AAPL/EUR'),
    ('linked_bots','symbol','BTC'),('linked_bots','quote_currency','EUR'),
    ('linked_bots','market_id',2),('linked_bots','mode','automatic'),
    ('linked_bots','bot_id',8283.0),('linked_bots','strategy_id',12602.0),
    ('linked_strategies','setup_id',999),('linked_strategies','pair','AAPL/EUR'),
    ('linked_strategies','symbol','BTC'),('linked_strategies','quote_currency','EUR'),
])
def test_equal_nested_views_do_not_authorize_false_parent_edges(kind,field,value):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        if row['scope']=='read_saved_setup_inventory':row['data']['setups'][0][kind][0][field]=value
    assert ordinary_coach_recovery_subject(f['question'],f['turn_contract'],rows,tool_trace=tuple(trace)) is None


@pytest.mark.parametrize('environment',['live','unknown',False])
def test_explicit_incompatible_portfolio_declaration_is_not_paper_authority(environment):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        if row['scope']=='read_portfolio':row['data']['environment']=environment
    assert ordinary_coach_recovery_subject(f['question'],f['turn_contract'],rows,tool_trace=tuple(trace)) is None


@pytest.mark.parametrize('bad',[None,'bot_parent','bot_pair','strategy_parent','float_id','mode','live','unknown'])
def test_source_conflict_survives_every_full_controller_recovery(bad):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        data=row.get('data') or {}
        if row['scope']=='read_saved_setup_inventory':
            parent=data['setups'][0]
            if bad=='bot_parent':parent['linked_bots'][0]['setup_id']=999
            if bad=='bot_pair':parent['linked_bots'][0]['pair']='AAPL/EUR'
            if bad=='strategy_parent':parent['linked_strategies'][0]['setup_id']=999
            if bad=='float_id':parent['linked_bots'][0]['bot_id']=float(parent['linked_bots'][0]['bot_id'])
            if bad=='mode':parent['linked_bots'][0]['mode']='automatic'
        if row['scope']=='read_portfolio' and bad in {'live','unknown'}:data['environment']=bad
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(trace),turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
        conversation_id='public-full-controller-conflict',user_time_zone='Europe/Amsterdam')
    if bad:
        assert answer.status=='clarification_required',answer.text
        assert answer.reason=='current_owner_sources_conflict'
        assert '90–100' not in answer.text
        if bad in {'live','unknown'}:assert '€8' not in answer.text
        else:assert '€8' in answer.text
        assert 'AAPL/USD' in answer.text and '50' in answer.text
    else:assert answer.status=='completed',answer.text


@pytest.mark.parametrize('bad',['wrong_market','unrelated_asset','direct_symbol'])
def test_final_conflict_facts_are_market_bound_and_question_scoped(bad):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        data=row.get('data') or {}
        if bad=='wrong_market':
            if row['scope']=='read_saved_setup_inventory':data['setups'][0]['linked_bots'][0]['setup_id']=999
            if row['scope']=='read_asset_scores':data['market_id']=999
        if bad=='unrelated_asset' and row['scope']=='read_saved_setup_inventory' and data['asset_filter'] is None:
            other=deepcopy(data['setups'][0]);other.update(setup_id=999,name='Eigen BTC plan',symbol='BTC',pair='BTC/EUR',quote_currency='EUR',market_id=2)
            other['linked_bots']=[dict(bot_id=999,strategy_id=777,is_live=False,setup_id=888)]
            other['linked_strategies']=[];data['setups'].append(other);data['setup_count']+=1
        if bad=='direct_symbol' and row['scope']=='read_portfolio':data['bots'][0]['symbol']='BTC'
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(trace),turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
        conversation_id='public-scoped-source-conflict',user_time_zone='Europe/Amsterdam')
    if bad=='unrelated_asset':assert answer.status=='completed',answer.text
    else:
        assert answer.status=='clarification_required',answer.text
        assert answer.reason=='current_owner_sources_conflict'
        if bad=='wrong_market':assert '50/100' not in answer.text



def test_exact_bot_question_does_not_inherit_unrelated_owner_conflict():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    rows=inventories()
    other=deepcopy(rows[0]['data']['setups'][0]);other.update(setup_id=8,name='Ander plan')
    other['linked_bots']=[dict(bot_id=999,strategy_id=777,is_live=False,setup_id=888)]
    other['linked_strategies']=[dict(strategy_id=777,name='Andere strategie')]
    rows[0]['data']['setups'].append(other);rows[0]['data']['setup_count']=2
    assert not current_owner_source_conflicts(tuple(rows),question='Waarom koopt bot 31 niet?')
    assert current_owner_source_conflicts(tuple(rows),question='Waarom koopt bot 999 niet?')


@pytest.mark.parametrize('bad',['portfolio_float','portfolio_parent','linked_parent','linked_pair','shared_actor_parent','bot_extra_asset'])
def test_full_conflict_boundary_keeps_typed_actor_edges_and_bot_fact_scope(bad):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=tuple(r for call in trace for r in (call.get('result')or{}).get('results',[]))
    for row in rows:
        data=row.get('data') or {}
        if bad=='portfolio_float' and row['scope']=='read_portfolio':data['bots'][0]['bot_id']=float(data['bots'][0]['bot_id'])
        if bad=='portfolio_parent' and row['scope']=='read_portfolio':data['bots'][0]['setup_id']=999
        if bad=='linked_parent' and row['scope']=='read_linked_bot':data['setup_id']=999
        if bad=='linked_pair' and row['scope']=='read_linked_bot':data['pair']='AAPL/EUR'
        if bad=='shared_actor_parent' and row['scope']=='read_saved_setup_inventory' and data['asset_filter'] is None:
            other=deepcopy(data['setups'][0]);other.update(setup_id=999,name='Tweede BTC plan',symbol='BTC',pair='BTC/EUR',quote_currency='EUR',market_id=2)
            data['setups'].append(other);data['setup_count']+=1
        if bad=='bot_extra_asset' and row['scope']=='read_saved_setup_inventory':data['setups'][0]['linked_bots'][0]['setup_id']=999
    if bad=='bot_extra_asset':
        sol=json.loads((Path(__file__).parent/'fixtures/cfo_current_score_owner_read_context.json').read_text())
        for scope in ('read_active_asset','read_active_setup','read_asset_scores'):
            extra=next(r for c in sol['tool_trace'] for r in c.get('result',{}).get('results',[]) if r['scope']==scope)
            trace[0]['result']['results'].append(extra)
        f['question']='Waarom koopt bot 8283 niet? Lees alleen.';f['turn_contract']['question']=f['question']
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(trace),turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
        conversation_id='public-final-actor-scope',user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required',answer.text
    assert 'Wacht met bijkopen volgens dit plan' not in answer.text
    assert '90–100' not in answer.text
    if bad=='bot_extra_asset':assert 'SOL/EUR' not in answer.text



@pytest.mark.parametrize('scope,field,value',[
    ('read_linked_strategy','setup_id',999),('read_linked_strategy','strategy_id',999),
    ('read_linked_strategy','pair','AAPL/EUR'),('read_linked_strategy','market_id',999),
    ('read_active_setup','setup_id',999),('read_active_setup','min_benchmark_score',45),
    ('read_linked_strategy','base_amount',20)])
def test_direct_plan_nodes_cannot_bypass_the_final_owner_graph(scope,field,value):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    for c in f['tool_trace']:
        for row in c.get('result',{}).get('results',[]):
            if row['scope']==scope:row['data'][field]=value
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(f['tool_trace']),turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
        conversation_id='public-direct-node-conflict',user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required',answer.text
    assert 'Wacht met bijkopen volgens dit plan' not in answer.text
    assert '90–100' not in answer.text


@pytest.mark.parametrize('same_strategy',[False,True])
@pytest.mark.parametrize('reuse_completed_draft',[False,True])
def test_generic_bot_needs_owner_choice_before_any_completing_renderer(same_strategy,reuse_completed_draft):
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    def prepared(text):return SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text=text,tool_trace=tuple(f['tool_trace']),turn_contract=f['turn_contract'],uses_previous_response=False))
    draft='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.'
    if reuse_completed_draft:
        baseline=_minimal_read_answer(message=f['question'],prepared=prepared(draft),owner_user_id=7,
            conversation_id='public-generic-bot-baseline',user_time_zone='Europe/Amsterdam')
        assert baseline.status=='completed';draft=baseline.text
    for c in f['tool_trace']:
        for row in c.get('result',{}).get('results',[]):
            data=row.get('data') or {}
            if row['scope']=='read_portfolio':
                other=deepcopy(data['bots'][0]);other.update(bot_id=999,position_qty=0)
                if not same_strategy:other['strategy_id']=777
                data['bots'].append(other)
            if row['scope']=='read_saved_setup_inventory':
                parent=data['setups'][0];other=deepcopy(parent['linked_bots'][0]);other['bot_id']=999
                if not same_strategy:
                    other['strategy_id']=777;parent['linked_strategies'].append({**parent['linked_strategies'][0],'strategy_id':777})
                parent['linked_bots'].append(other)
    answer=_minimal_read_answer(message=f['question'],prepared=prepared(draft),owner_user_id=7,
        conversation_id='public-generic-bot-choice',user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required',answer.text
    assert 'welke' in answer.text.casefold() and 'bot' in answer.text.casefold()


@pytest.mark.parametrize('bad',['incomplete_parent','invalid_count_parent','dca_day','market_condition','strategy_amount'])
def test_complete_owner_inventory_authority_survives_direct_and_repeat_conflicts(bad):
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    inventories=[row for call in f['tool_trace'] for row in call.get('result',{}).get('results',[])
                 if row.get('scope')=='read_saved_setup_inventory']
    covering=next(row for row in inventories if row['data']['asset_filter'] is None)
    if bad in {'incomplete_parent','invalid_count_parent'}:
        # A nonauthoritative row cannot restore an ID excluded by the
        # complete covering owner inventory.
        extra=deepcopy(covering)
        extra['data']['setups'][0]['setup_id']=999
        extra['data']['setups'][0]['linked_bots']=[]
        extra['data']['setups'][0]['linked_strategies']=[]
        extra['data']['complete']=bad!='incomplete_parent'
        if bad=='invalid_count_parent':extra['data']['setup_count']=2
        f['tool_trace'][0]['result']['results'].append(extra)
        for call in f['tool_trace']:
            for row in call.get('result',{}).get('results',[]):
                if row.get('scope')=='read_active_setup':row['data']['setup_id']=999
    elif bad=='dca_day':
        covering['data']['setups'][0]['dca_day']=1
    elif bad=='market_condition':
        covering['data']['setups'][0]['saved_market_condition']['purchase_guaranteed']=True
    else:
        covering['data']['setups'][0]['linked_strategies'][0]['base_amount']='20'
    rows=tuple(row for call in f['tool_trace'] for row in call.get('result',{}).get('results',[]))
    conflicts=current_owner_source_conflicts(rows,question=f['question'])
    assert ('direct_setup_absent_from_inventory' if bad in {'incomplete_parent','invalid_count_parent'}
            else 'inventory_configuration') in conflicts, conflicts
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(f['tool_trace']),turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
        conversation_id='public-complete-inventory-authority',user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required',answer.text
    assert answer.reason=='current_owner_sources_conflict'
    assert 'Wacht met bijkopen volgens dit plan' not in answer.text


def test_repeated_complete_inventory_numeric_equivalence_is_not_a_source_conflict():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    rows=inventories()
    rows[0]['data']['setups'][0]['min_benchmark_score']='90.0'
    rows[0]['data']['setups'][0]['linked_strategies'][0]['base_amount']='10.00'
    rows[1]['data']['setups'][0]['min_benchmark_score']=90
    rows[1]['data']['setups'][0]['linked_strategies'][0]['base_amount']=10
    assert not current_owner_source_conflicts(tuple(rows),question='Wat betekent mijn AAPL/USD-plan? Lees alleen.')


def test_complete_owner_inventory_rejects_foreign_direct_strategy_with_both_ids_changed():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    rows=tuple(row for call in f['tool_trace'] for row in call.get('result',{}).get('results',[]))
    for row in rows:
        if row.get('scope')=='read_linked_strategy':
            row['data'].update(setup_id=999,strategy_id=999)
    assert 'direct_strategy_absent_from_inventory' in current_owner_source_conflicts(rows,question=f['question'])
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(f['tool_trace']),turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
        conversation_id='public-foreign-direct-strategy',user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required',answer.text
    assert answer.reason=='current_owner_sources_conflict'
    assert 'Wacht met bijkopen volgens dit plan' not in answer.text


@pytest.mark.parametrize('bad',['missing_bot','missing_strategy','bot_mode','bot_active','bot_strategy'])
def test_repeated_complete_owner_child_views_cannot_rejoin_missing_or_changed_actor(bad):
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    inventories=[row for call in f['tool_trace'] for row in call.get('result',{}).get('results',[])
                 if row.get('scope')=='read_saved_setup_inventory']
    covering=next(row for row in inventories if row['data']['asset_filter'] is None)
    narrow=next(row for row in inventories if row['data']['asset_filter']=='AAPL')
    parent=narrow['data']['setups'][0]
    if bad=='missing_bot':parent['linked_bots']=[]
    elif bad=='missing_strategy':parent['linked_strategies']=[]
    elif bad=='bot_mode':parent['linked_bots'][0]['mode']='automatic'
    elif bad=='bot_active':
        covering['data']['setups'][0]['linked_bots'][0]['is_active']=False
        parent['linked_bots'][0]['is_active']=True
    else:parent['linked_bots'][0]['strategy_id']=999
    rows=tuple(row for call in f['tool_trace'] for row in call.get('result',{}).get('results',[]))
    assert 'inventory_child_configuration' in current_owner_source_conflicts(rows,question=f['question'])
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(f['tool_trace']),turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
        conversation_id='public-child-membership',user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required',answer.text
    assert answer.reason=='current_owner_sources_conflict'
    assert 'Wacht met bijkopen volgens dit plan' not in answer.text


def test_reordered_complete_owner_child_views_are_equivalent():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    rows=inventories()
    for row in rows:
        parent=row['data']['setups'][0]
        extra_bot={**parent['linked_bots'][0],'bot_id':32,'strategy_id':13}
        extra_strategy={**parent['linked_strategies'][0],'strategy_id':13}
        parent['linked_bots'].append(extra_bot)
        parent['linked_strategies'].append(extra_strategy)
    rows[1]['data']['setups'][0]['linked_bots'].reverse()
    rows[1]['data']['setups'][0]['linked_strategies'].reverse()
    assert not current_owner_source_conflicts(tuple(rows),question='Wat zegt mijn AAPL/USD-plan? Lees alleen.')


@pytest.mark.parametrize('bad',['other_bot_id','bot_name','bot_quote','status_mode','status_active',
    'status_operational','direct_setup_day','direct_strategy_amount','direct_bot_name',
    'decision_action','third_parent_day','third_child_mode','third_child_active',
    'third_strategy_amount','third_strategy_currency','third_strategy_name'])
def test_repeated_completed_owner_graph_observations_cannot_rejoin_conflicting_actor(bad):
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=[row for call in trace for row in call.get('result',{}).get('results',[])]
    inventories=[row for row in rows if row['scope']=='read_saved_setup_inventory']
    covering=next(row for row in inventories if row['data']['asset_filter'] is None)
    narrow=next(row for row in inventories if row['data']['asset_filter']=='AAPL')
    bot=narrow['data']['setups'][0]['linked_bots'][0]
    if bad=='other_bot_id':bot['bot_id']=999
    elif bad=='bot_name':bot['name']='Other Bot'
    elif bad=='bot_quote':bot['price_quote_currency']='USDT'
    elif bad in {'status_mode','status_active','status_operational'}:
        field={'status_mode':'mode','status_active':'is_active','status_operational':'operational_status'}[bad]
        for inventory in inventories:inventory['data']['setups'][0]['linked_bots'][0].pop(field,None)
        original=next(row for row in rows if row['scope']=='read_bot_status')
        duplicate=deepcopy(original)
        duplicate['data'][field]={'mode':'automatic','is_active':True,'operational_status':'active'}[field]
        trace[0]['result']['results'].append(duplicate)
    elif bad in {'direct_setup_day','direct_strategy_amount','direct_bot_name','decision_action'}:
        field={'direct_setup_day':'dca_day','direct_strategy_amount':'base_amount',
               'direct_bot_name':'name','decision_action':'action'}[bad]
        scope={'direct_setup_day':'read_active_setup','direct_strategy_amount':'read_linked_strategy',
               'direct_bot_name':'read_linked_bot','decision_action':'read_review_history'}[bad]
        if bad=='direct_setup_day':
            for inventory in inventories:inventory['data']['setups'][0].pop(field,None)
        elif bad=='direct_strategy_amount':
            for inventory in inventories:inventory['data']['setups'][0]['linked_strategies'][0].pop(field,None)
        elif bad=='direct_bot_name':
            for inventory in inventories:inventory['data']['setups'][0]['linked_bots'][0].pop(field,None)
        original=next(row for row in rows if row['scope']==scope)
        duplicate=deepcopy(original)
        target=duplicate['data']['latest_bot_decisions'][0] if bad=='decision_action' else duplicate['data']
        target[field]={'direct_setup_day':3,'direct_strategy_amount':'20',
                       'direct_bot_name':'Other Bot','decision_action':'buy'}[bad]
        trace[0]['result']['results'].append(duplicate)
    else:
        extra=deepcopy(narrow)
        if bad=='third_parent_day':
            covering['data']['setups'][0].pop('dca_day',None)
            narrow['data']['setups'][0]['dca_day']=10
            extra['data']['setups'][0]['dca_day']=20
        elif bad=='third_child_mode':
            covering['data']['setups'][0]['linked_bots'][0].pop('mode',None)
            narrow['data']['setups'][0]['linked_bots'][0]['mode']='manual'
            extra['data']['setups'][0]['linked_bots'][0]['mode']='automatic'
        elif bad=='third_child_active':
            narrow['data']['setups'][0]['linked_bots'][0]['is_active']=False
            extra['data']['setups'][0]['linked_bots'][0]['is_active']=True
        else:
            key={'third_strategy_amount':'base_amount','third_strategy_currency':'currency',
                 'third_strategy_name':'name'}[bad]
            first={'base_amount':'10','currency':'EUR','name':'Strategie A'}[key]
            second={'base_amount':'20','currency':'USD','name':'Strategie B'}[key]
            covering['data']['setups'][0]['linked_strategies'][0].pop(key,None)
            narrow['data']['setups'][0]['linked_strategies'][0][key]=first
            extra['data']['setups'][0]['linked_strategies'][0][key]=second
        trace[0]['result']['results'].append(extra)
    current=tuple(row for call in trace for row in call.get('result',{}).get('results',[]))
    assert current_owner_source_conflicts(current,question=f['question']),bad
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(trace),turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
        conversation_id='public-repeated-owner-graph',user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required',answer.text
    assert answer.reason=='current_owner_sources_conflict'
    assert 'Wacht met bijkopen volgens dit plan' not in answer.text


def test_legacy_missing_child_state_with_consistent_false_read_is_not_a_conflict():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    rows=[row for call in f['tool_trace'] for row in call.get('result',{}).get('results',[])]
    subset=next(row for row in rows if row['scope']=='read_saved_setup_inventory'
                and row['data']['asset_filter']=='AAPL')
    subset['data']['setups'][0]['linked_bots'][0]['is_active']=False
    assert not current_owner_source_conflicts(tuple(rows),question=f['question'])


def test_omitted_then_equal_supplied_child_and_setup_values_do_not_conflict():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    rows=inventories()
    third=deepcopy(rows[1])
    for row in (rows[1],third):
        parent=row['data']['setups'][0]
        parent['dca_day']=3
        parent['linked_bots'][0]['mode']='manual'
        parent['linked_strategies'][0]['base_amount']='10.0'
    rows[0]['data']['setups'][0].pop('dca_day',None)
    rows[0]['data']['setups'][0]['linked_bots'][0].pop('mode',None)
    rows[0]['data']['setups'][0]['linked_strategies'][0].pop('base_amount',None)
    assert not current_owner_source_conflicts(tuple([*rows,third]),question='Wat zegt mijn AAPL/USD-plan? Lees alleen.')


def test_distinct_saved_decision_ids_are_not_one_conflicting_event():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    rows=[row for call in f['tool_trace'] for row in call.get('result',{}).get('results',[])]
    history=next(row for row in rows if row['scope']=='read_review_history')
    other=deepcopy(history)
    other['data']['latest_bot_decisions'][0].update(decision_id=9999,action='buy')
    assert not current_owner_source_conflicts(tuple([*rows,other]),question=f['question'])


def test_unrelated_repeated_direct_setup_cannot_block_a_bound_apple_answer():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=[row for call in trace for row in call.get('result',{}).get('results',[])]
    def prepared(text):return SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text=text,tool_trace=tuple(trace),turn_contract=f['turn_contract'],uses_previous_response=False))
    baseline=_minimal_read_answer(message=f['question'],prepared=prepared('Ik kan dit nog niet onderbouwen met betrouwbare gegevens.'),
        owner_user_id=7,conversation_id='public-apple-baseline',user_time_zone='Europe/Amsterdam')
    assert baseline.status=='completed'
    source=next(row for row in rows if row['scope']=='read_active_setup')
    for day in (1,2):
        unrelated=deepcopy(source)
        unrelated['data'].update(setup_id=999,name='Ander SOL-plan',symbol='SOL',
            pair='SOL/EUR',quote_currency='EUR',market_id=77,dca_day=day)
        trace[0]['result']['results'].append(unrelated)
    current=tuple(row for call in trace for row in call.get('result',{}).get('results',[]))
    assert not current_owner_source_conflicts(current,question=f['question'])
    answer=_minimal_read_answer(message=f['question'],prepared=prepared(baseline.text),owner_user_id=7,
        conversation_id='public-unrelated-direct-plan',user_time_zone='Europe/Amsterdam')
    assert answer.reason!='current_owner_sources_conflict',answer.text
    assert 'AAPL/USD' in answer.text and 'SOL/EUR' not in answer.text


def test_excluded_asset_cannot_add_an_unrelated_source_conflict_or_fact():
    from backend.services.asset_catalog_service import positive_catalog_symbol_mentions
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=[row for call in trace for row in call.get('result',{}).get('results',[])]
    source=next(row for row in rows if row['scope']=='read_active_setup')
    for day in (1,2):
        unrelated=deepcopy(source)
        unrelated['data'].update(setup_id=999,name='Uitgesloten BTC-plan',symbol='BTC',
            pair='BTC/EUR',quote_currency='EUR',market_id=77,dca_day=day)
        trace[0]['result']['results'].append(unrelated)
    question=f['question']+' Niet BTC/EUR, lees alleen.'
    assert positive_catalog_symbol_mentions(question)=={'AAPL'}
    current=tuple(row for call in trace for row in call.get('result',{}).get('results',[]))
    assert not current_owner_source_conflicts(current,question=question)
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(trace),turn_contract=f['turn_contract'],uses_previous_response=False))
    answer=_minimal_read_answer(message=question,prepared=prepared,owner_user_id=7,
        conversation_id='public-excluded-direct-plan',user_time_zone='Europe/Amsterdam')
    assert answer.reason!='current_owner_sources_conflict',answer.text
    assert 'BTC/EUR' not in answer.text


@pytest.mark.parametrize('case,conflict',[('producer_precision',False),('z_equivalent',False),
    ('offset_equivalent',False),('real_hour',True),('real_date',True),
    ('fine_history_disagreement',True),('changed_action',True),('changed_reason',True)])
def test_same_saved_decision_compares_supported_source_instant_precision(case,conflict):
    from datetime import datetime, timezone
    from backend.services.finn_v2_tool_adapters.display_source_moment import display_source_moment
    from backend.services.finn_v2_tool_adapters.review_tool_adapter import ReviewToolAdapter
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    f=json.loads((Path(__file__).parent/'fixtures/cfo_generic_owner_covering_read_context.json').read_text())
    trace=f['tool_trace'];rows=[row for call in trace for row in call.get('result',{}).get('results',[])]
    raw=datetime(2026,12,20,12,1,32,123456,tzinfo=timezone.utc)
    status=display_source_moment(raw).isoformat()
    history=ReviewToolAdapter._utc_instant(raw).isoformat()
    for row in rows:
        if row['scope']=='read_bot_status':row['data']['latest_decision']['decision_at']=status
        if row['scope']=='read_review_history':row['data']['latest_bot_decisions'][0]['decision_at']=history
    if case=='z_equivalent':
        for row in rows:
            if row['scope']=='read_review_history':row['data']['latest_bot_decisions'][0]['decision_at']='2026-12-20T12:01:32Z'
    elif case=='offset_equivalent':
        for row in rows:
            if row['scope']=='read_review_history':row['data']['latest_bot_decisions'][0]['decision_at']='2026-12-20T13:01:32+01:00'
    elif case=='real_hour':
        for row in rows:
            if row['scope']=='read_review_history':row['data']['latest_bot_decisions'][0]['decision_at']='2026-12-20T13:01:32+00:00'
    elif case=='real_date':
        for row in rows:
            if row['scope']=='read_review_history':row['data']['latest_bot_decisions'][0]['decision_at']='2026-12-21T12:01:32+00:00'
    elif case=='fine_history_disagreement':
        extra=deepcopy(next(row for row in rows if row['scope']=='read_review_history'))
        extra['data']['latest_bot_decisions'][0]['decision_at']='2026-12-20T12:01:32.654321+00:00'
        trace[0]['result']['results'].append(extra)
    elif case in {'changed_action','changed_reason'}:
        for row in rows:
            if row['scope']!='read_review_history':continue
            decision=row['data']['latest_bot_decisions'][0]
            if case=='changed_action':decision['action']='buy'
            else:decision['decision_reason']='Andere opgeslagen reden.'
    current=tuple(row for call in trace for row in call.get('result',{}).get('results',[]))
    assert ('saved_decision_state' in current_owner_source_conflicts(current,question=f['question'])) is conflict
    if case=='producer_precision':
        prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
            response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
                tool_trace=tuple(trace),turn_contract=f['turn_contract'],uses_previous_response=False))
        answer=_minimal_read_answer(message=f['question'],prepared=prepared,owner_user_id=7,
            conversation_id='public-decision-producer-precision',user_time_zone='Europe/Amsterdam')
        assert answer.status=='completed',answer.text
