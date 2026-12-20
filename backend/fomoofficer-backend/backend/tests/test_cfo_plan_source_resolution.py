"""One proved parent survives sibling reads and specific source conflicts."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from backend.tests.test_cfo_coach_fact_boundaries import evidence
from backend.services.finn_v2_guided_read_scope import resolve_current_plan_sources,render_resolved_plan_sources,verified_plan_source_subject
from backend.services.finn_v2_source_moment_claims import score_temporality
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_verified_setup_reference import verified_selected_setup


def sources(asset='SOL',quote='EUR',market=1):
    rows=list(deepcopy(evidence()))
    setup=next(row['data'] for row in rows if row['scope']=='read_active_setup')
    setup.update(symbol=asset,pair=f'{asset}/{quote}',quote_currency=quote,market_id=market,timeframe='4H')
    setup.update(min_benchmark_score=61,max_benchmark_score=75)
    strategy=next(row['data'] for row in rows if row['scope']=='read_linked_strategy')
    strategy.update(symbol=asset,pair=setup['pair'],quote_currency=quote,market_id=market)
    linked=next(row['data'] for row in rows if row['scope']=='read_linked_bot')
    linked.update(symbol=asset,pair=setup['pair'],quote_currency=quote,market_id=market,is_live=False)
    for row in rows:
        if row.get('asset')=='SOL':row['asset']=asset
    portfolio=next(row['data'] for row in rows if row['scope']=='read_portfolio')
    portfolio['environment']='paper'
    portfolio['bots'][0].update(symbol=asset,price_quote_currency=quote,setup_name=setup['name'],strategy_name=strategy['name'],name='Eigen Paper-bot')
    score=next(row for row in rows if row['scope']=='read_asset_scores')
    score['data'].update(symbol=asset,pair=setup['pair'],quote_currency=quote,market_id=market,
        component_source_status={key:'fresh' for key in ('macro_score','market_score','technical_score')})
    score['score_temporality']=score_temporality(score['data'],score['checked_at'])
    inventory=dict(scope='read_saved_setup_inventory',status='completed',asset=None,data=dict(complete=True,setup_count=1,
        asset_filter=None,quote_currency_filter=None,timeframe_filter=None,setups=[dict(setup,
            linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],linked_strategies=[dict(strategy_id=11,name=strategy['name'])])]))
    rows.append(inventory)
    return rows


def sibling(rows,quote='USDT',market=3):
    own=next(row['data'] for row in rows if row['scope']=='read_active_setup')
    asset=own['symbol'];sid=10;strategy_id=12;bid=8
    inv=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')
    other=dict(inv['setups'][0],setup_id=sid,name='Andere setup',pair=f'{asset}/{quote}',quote_currency=quote,market_id=market,
        min_benchmark_score=10,max_benchmark_score=40,linked_bots=[dict(bot_id=bid,strategy_id=strategy_id,is_live=False)],
        linked_strategies=[dict(strategy_id=strategy_id,name='Andere strategie')])
    inv['setups'].append(other);inv['setup_count']=2
    portfolio=next(row['data'] for row in rows if row['scope']=='read_portfolio')
    portfolio['bots'].append(dict(portfolio['bots'][0],bot_id=bid,setup_id=sid,strategy_id=strategy_id,name='Andere bot',setup_name='Andere setup',
        strategy_name='Andere strategie',price_quote_currency=quote,position_qty=0,position_value_eur=0,invested_eur=0,paper_cash_eur=0))
    for scope in ('read_active_setup','read_linked_strategy','read_linked_bot'):
        row=deepcopy(next(row for row in rows if row['scope']==scope));row['data'].update(setup_id=sid,pair=other['pair'],quote_currency=quote,market_id=market)
        if scope=='read_active_setup':row['data'].update(name=other['name'],min_benchmark_score=10,max_benchmark_score=40)
        if scope=='read_linked_strategy':row['data'].update(strategy_id=strategy_id,name='Andere strategie')
        if scope=='read_linked_bot':row['data'].update(bot_id=bid,strategy_id=strategy_id)
        rows.append(row)


def contract(q,rows):
    own=next(row['data'] for row in rows if row['scope']=='read_active_setup' and row['data']['setup_id']==9)
    return dict(question=q,targets=[dict(setup_id=9,name=own['name'],evidence=dict(symbol=own['symbol']))])


def previous(rows,conversation='plan-sources'):
    own=next(row['data'] for row in rows if row['scope']=='read_active_setup' and row['data']['setup_id']==9)
    return dict(owner_user_id=7,conversation_id=conversation,read_focus_is_immediate=True,terminal_status='completed',
        verified_setup_subject=dict(owner_id=7,setup_id=9,name=own['name'],symbol=own['symbol']))


def minimal(q,rows,*,prior=None,turn_contract=None):
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=prior,response=SimpleNamespace(
        text='Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?',tool_trace=({'result':{'results':rows}},),
        uses_previous_response=prior is not None,turn_contract=turn_contract or contract(q,rows)))
    return _minimal_read_answer(message=q,prepared=prepared,owner_user_id=7,conversation_id='plan-sources',user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('reverse',[False,True])
@pytest.mark.parametrize('asset,quote,market',[('BTC','EUR',2),('SOL','EUR',1),('AAPL','USD',None)])
def test_held_parent_and_persisted_focus_never_follow_sibling_read_order(reverse,asset,quote,market):
    rows=sources(asset,quote,market);sibling(rows,'USD' if asset=='AAPL' else 'USDT',None if asset=='AAPL' else 3)
    if reverse:rows.reverse()
    rows.append(dict(scope='read_active_setup',status='unavailable',asset=asset,data=None,reason='position_plan_parent_unresolved'))
    q=f'Mijn kleine {asset}positie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen?'
    turn=dict(question=q,targets=[])
    out=resolve_current_plan_sources(q,rows,turn)
    assert out['status']=='unique_current_parent' and out['parent']['setup_id']==9
    answer=minimal(q,rows,turn_contract=turn)
    assert answer.status=='completed',answer.reason
    assert '61–75' in answer.text and f'{asset}/{quote}' in answer.text and '50' in answer.text
    assert 'Welke setup wil je' not in answer.text and 'Andere setup' not in answer.text
    cert=verified_plan_source_subject(out,answer.text,7)
    assert cert['setup_id']==9 and cert['pair']==f'{asset}/{quote}' and cert['bot_id']==7
    view=dict(owner_user_id=7,terminal_status='completed',user_message=q,answer=answer.text,turn_contract=turn,
        tool_trace=({'status':'completed','result':{'results':rows}},),verified_setup_subject=dict(owner_id=7,setup_id=10,name='Andere setup',symbol=asset))
    assert verified_selected_setup(view)==(9,'Eigen plan')


@pytest.mark.parametrize('asset,quote,other,market',[('BTC','EUR','USDT',2),('SOL','USDT','EUR',3)])
def test_explicit_pair_correction_answers_the_first_check_without_reselecting_a_plan(asset,quote,other,market):
    rows=sources(asset,quote,market);sibling(rows,other,1 if other=='EUR' else 3)
    q=f'Ik bedoel mijn {asset}/{quote}-plan, niet {asset}/{other}. Wat is nu de eerste controle?'
    prior=previous(rows);prior['verified_setup_subject'].update(setup_id=10,name='Andere setup')
    answer=minimal(q,rows,prior=prior)
    assert answer.status=='completed' and answer.reason=='current_plan_source_resolved'
    assert f'{asset}/{quote}' in answer.text and '61–75' in answer.text and '50' in answer.text
    assert f'{asset}/{other}' not in answer.text and 'Welk opgeslagen plan' not in answer.text


@pytest.mark.parametrize('asset,quote,market',[('BTC','EUR',2),('SOL','USDT',3),('AAPL','USD',None)])
def test_rule_origin_is_a_saved_parent_explanation_not_an_unknown_plan_question(asset,quote,market):
    rows=sources(asset,quote,market);q='Waarom gebruikt deze bot juist die scoreband? Lees alleen.'
    answer=minimal(q,rows,prior=previous(rows))
    assert answer.status=='completed' and answer.reason=='current_plan_source_resolved'
    assert '61–75' in answer.text and 'bot 7' in answer.text and 'Eigen plan' in answer.text
    assert 'bewijst niet waarom juist deze grenzen oorspronkelijk zijn gekozen' in answer.text
    assert 'Welk opgeslagen plan' not in answer.text


def test_conflicting_inventory_explains_the_known_alternative_without_publishing_its_band():
    rows=sources('AAPL','USD',None);sibling(rows,'USD',None)
    conflict=deepcopy(next(row for row in rows if row['scope']=='read_saved_setup_inventory'))
    conflict['data']['setups']=conflict['data']['setups'][:1];conflict['data']['setup_count']=1;rows.append(conflict)
    q='En wat betekent dit voor mijn plan en bot? Waarom gebruikt hij niet die andere scoreband? Lees alleen.'
    turn=contract(q,rows);turn['coach_evidence_plan']=dict(topics=['setup','bot','score'],benchmark_score=50,personal_plan_advice=False,next_step_required=False)
    answer=minimal(q,rows,prior=previous(rows),turn_contract=turn)
    assert answer.status=='completed' and answer.reason=='current_plan_source_resolved'
    assert 'Eigen plan' in answer.text and '61–75' in answer.text
    assert 'setup-inventarissen spreken elkaar tegen' in answer.text and 'Andere setup' in answer.text
    assert 'staat wel in de ene inventaris en niet in de andere' in answer.text
    assert '10–40' not in answer.text and 'Welk opgeslagen plan' not in answer.text

@pytest.mark.parametrize('bad',['owner','conversation','not_immediate','not_completed','wrong_prior_pair','wrong_setup','foreign_strategy','foreign_bot','live','bool_strategy','extra_question','action','history','invalid_bounds','unknown_bounds','nan_bounds'])
def test_rule_origin_never_borrows_a_foreign_subject_or_guesses_source_facts(bad):
    rows=sources();q='Waarom gebruikt deze bot juist die scoreband? Lees alleen.';prior=previous(rows)
    if bad=='owner':prior['owner_user_id']=8
    if bad=='conversation':prior['conversation_id']='other'
    if bad=='not_immediate':prior['read_focus_is_immediate']=False
    if bad=='not_completed':prior['terminal_status']='unavailable'
    if bad=='wrong_prior_pair':prior['verified_setup_subject']['pair']='SOL/USDT'
    if bad=='wrong_setup':prior['verified_setup_subject']['setup_id']=10
    if bad=='foreign_strategy':next(row['data'] for row in rows if row['scope']=='read_linked_strategy')['setup_id']=10
    if bad=='foreign_bot':next(row['data'] for row in rows if row['scope']=='read_linked_bot')['setup_id']=10
    if bad=='live':next(row['data'] for row in rows if row['scope']=='read_linked_bot')['is_live']=True
    if bad=='bool_strategy':next(row['data'] for row in rows if row['scope']=='read_linked_bot')['strategy_id']=True
    if bad=='extra_question':q+=' Gebruik daarvoor Groei.'
    if bad=='action':q+=' Koop ook nu voor 10 euro.'
    if bad=='history':q='Waarom gebruikte deze bot vorige maand juist die scoreband? Lees alleen.'
    if bad in {'invalid_bounds','unknown_bounds','nan_bounds'}:
        own=next(row['data'] for row in rows if row['scope']=='read_active_setup')
        if bad=='invalid_bounds':own.update(min_benchmark_score=80,max_benchmark_score=40)
        if bad=='unknown_bounds':own.pop('max_benchmark_score')
        if bad=='nan_bounds':own.update(min_benchmark_score='NaN',max_benchmark_score=None)
    out=resolve_current_plan_sources(q,rows,contract(q,rows),previous=prior,owner_user_id=7,conversation_id='plan-sources')
    assert out is None or out['status']=='unresolved_subject' or render_resolved_plan_sources(out) is None


@pytest.mark.parametrize('bad',['duplicate_bot','two_held','partial_portfolio','conflicting_portfolio','filtered_only_inventory','wrong_quote','model_prose_only','extra_tail','negated_parent'])
def test_held_focus_certificate_requires_the_whole_current_owner_graph(bad):
    rows=sources();q='Mijn kleine SOLpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen?'
    sibling(rows)
    portfolio=next(row for row in rows if row['scope']=='read_portfolio')
    if bad=='duplicate_bot':portfolio['data']['bots'].append(dict(portfolio['data']['bots'][0],setup_id=10,strategy_id=12))
    if bad=='two_held':portfolio['data']['bots'][1]['position_qty']=1
    if bad=='partial_portfolio':portfolio['asset']='SOL'
    if bad=='conflicting_portfolio':
        other=deepcopy(portfolio);other['data']['bots'][0]['position_qty']=2;rows.append(other)
    if bad=='filtered_only_inventory':next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['quote_currency_filter']='EUR'
    if bad=='wrong_quote':portfolio['data']['bots'][0]['price_quote_currency']='USDT'
    if bad=='model_prose_only':rows=[row for row in rows if row['scope']!='read_saved_setup_inventory']
    if bad=='extra_tail':q+=' Het heet Groei.'
    if bad=='negated_parent':q+=' Niet dit plan.'
    out=resolve_current_plan_sources(q,rows,dict(question=q,targets=[]))
    assert out is None or out['status']=='unresolved_subject'
    assert verified_plan_source_subject(out,'Je huidige Paper-positie is via bot 7 gekoppeld aan setup ‘Eigen plan’ (SOL/EUR).',7) is None


def test_focus_visibility_does_not_promote_a_name_mentioned_only_as_an_alternative():
    rows=sources();sibling(rows);q='Mijn kleine SOLpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen?'
    out=resolve_current_plan_sources(q,rows,dict(question=q,targets=[]))
    assert out['status']=='unique_current_parent'
    assert verified_plan_source_subject(out,'De andere setup heet Eigen plan (SOL/EUR), bij bot 7.',7) is None


def test_same_filtered_inventory_repetitions_do_not_invent_a_source_conflict():
    rows=sources('AAPL','USD',None);sibling(rows,'USD',None)
    rows.append(deepcopy(next(row for row in rows if row['scope']=='read_saved_setup_inventory')))
    q='En wat betekent dit voor mijn plan en bot? Waarom gebruikt hij niet die andere scoreband? Lees alleen.'
    out=resolve_current_plan_sources(q,rows,contract(q,rows),previous=previous(rows),owner_user_id=7,conversation_id='plan-sources')
    assert out['status']=='unique_current_parent' and not out['conflicts']


def test_old_score_followup_retains_the_chosen_pair_and_actual_source_moment():
    rows=sources('BTC','USDT',3)
    q='Is die score nu een actuele meting en voldoe ik daarmee al aan mijn opgeslagen koopzone? Noem de werkelijke oudste indicatorbron. Lees alleen.'
    answer=minimal(q,rows,prior=previous(rows))
    assert answer.status=='completed' and answer.reason=='current_plan_source_resolved'
    assert 'BTC/USDT' in answer.text and '50' in answer.text and '61–75' in answer.text
    assert 'opnieuw zijn waargenomen' in answer.text and 'oudste indicatorbron' in answer.text
    assert 'Welk opgeslagen plan' not in answer.text


def test_known_parent_with_conflicting_scores_asks_about_the_sources_not_the_plan():
    rows=sources();other=deepcopy(next(row for row in rows if row['scope']=='read_asset_scores'))
    other['data']['benchmark_score']=25;rows.append(other)
    q='Ik bedoel mijn SOL/EUR-plan, niet SOL/USDT. Wat is nu de eerste controle?'
    turn=contract(q,rows);turn['coach_evidence_plan']=dict(topics=['setup','score'],benchmark_score=50,personal_plan_advice=True,next_step_required=True)
    answer=minimal(q,rows,turn_contract=turn)
    assert answer.status=='clarification_required' and answer.reason=='current_plan_sources_conflict'
    assert 'Eigen plan' in answer.text and 'SOL/EUR' in answer.text and '61–75' in answer.text
    assert 'bronlezingen' in answer.text and 'Welk opgeslagen plan' not in answer.text
    assert 'score is 50' not in answer.text and 'score is 25' not in answer.text


@pytest.mark.parametrize('bad',['nondict_row','filter_list','string_asset','missing_parent_fields','bad_prior_type'])
def test_malformed_source_resolution_never_crashes_or_mints_a_focus(bad):
    rows=sources();q='Waarom gebruikt deze bot juist die scoreband? Lees alleen.';prior=previous(rows)
    if bad=='nondict_row':rows.append(None)
    if bad=='filter_list':next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['asset_filter']=['SOL']
    if bad=='string_asset':next(row['data'] for row in rows if row['scope']=='read_active_setup')['symbol']=[]
    if bad=='missing_parent_fields':next(row['data'] for row in rows if row['scope']=='read_active_setup').pop('pair')
    if bad=='bad_prior_type':prior=7
    out=resolve_current_plan_sources(q,rows,dict(question=q,targets=[]),previous=prior,owner_user_id=7,conversation_id='plan-sources')
    assert out is None or out['status'] in {'unresolved_subject','conflicting_relevant_sources'}

@pytest.mark.parametrize('bad',['different_bot','different_strategy'])
def test_held_parent_never_substitutes_a_different_child_of_the_same_setup(bad):
    rows=sources();sibling(rows);q='Mijn kleine SOLpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen?'
    linked=next(row['data'] for row in rows if row['scope']=='read_linked_bot' and row['data']['setup_id']==9)
    if bad=='different_bot':linked['bot_id']=99
    else:
        linked['strategy_id']=99
        next(row['data'] for row in rows if row['scope']=='read_linked_strategy' and row['data']['setup_id']==9)['strategy_id']=99
    out=resolve_current_plan_sources(q,rows,dict(question=q,targets=[]))
    assert out['status']=='unresolved_subject'


def test_plan_only_read_does_not_mint_a_model_selected_bot_focus():
    rows=sources()
    # Plan identity is proved; the inventory does not prove a linked child.
    inventory=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')
    inventory['setups'][0]['linked_bots']=[]
    inventory['setups'][0]['linked_strategies']=[]
    q='Ik bedoel mijn SOL/EUR-plan, niet SOL/USDT. Wat is nu de eerste controle?'
    out=resolve_current_plan_sources(q,rows,contract(q,rows));text=render_resolved_plan_sources(out)
    assert out['status']=='conflicting_relevant_sources' and text
    assert not out['bot_bound'] and 'spreken elkaar tegen' in text
    cert=verified_plan_source_subject(out,text,7)
    assert cert['subject_kind']=='saved_plan' and 'bot_id' not in cert and 'strategy_id' not in cert
    why='Waarom gebruikt deze bot juist die scoreband? Lees alleen.'
    prior=previous(rows);prior['verified_setup_subject']=cert
    assert resolve_current_plan_sources(why,rows,contract(why,rows),previous=prior,owner_user_id=7,conversation_id='plan-sources')['status']=='unresolved_subject'


@pytest.mark.parametrize('defect', ['two_plans', 'missing_inventory', 'timeframe_filter', 'partial', 'count_mismatch', 'conflicting_inventory', 'misdeclared_filter'])
def test_exact_pair_alone_requires_complete_unique_owner_parent(defect):
    rows=sources('BTC','EUR',2)
    inventory=next(row for row in rows if row['scope']=='read_saved_setup_inventory')
    if defect=='two_plans':
        other=deepcopy(inventory['data']['setups'][0]);other.update(setup_id=10,name='Tweede EUR-plan')
        inventory['data']['setups'].append(other);inventory['data']['setup_count']=2
    elif defect=='missing_inventory':rows.remove(inventory)
    elif defect=='timeframe_filter':inventory['data']['timeframe_filter']='4H'
    elif defect=='partial':inventory['data']['complete']=False
    elif defect=='count_mismatch':inventory['data']['setup_count']=2
    elif defect=='conflicting_inventory':
        other=deepcopy(inventory);other['data']['setups'][0].update(setup_id=10,name='Tweede EUR-plan');rows.append(other)
    elif defect=='misdeclared_filter':
        inventory['data']['quote_currency_filter']='EUR'
        other=deepcopy(inventory['data']['setups'][0]);other.update(setup_id=10,name='USDT-plan',pair='BTC/USDT',quote_currency='USDT',market_id=3)
        inventory['data']['setups'].append(other);inventory['data']['setup_count']=2
    question='Ik bedoel mijn BTC/EUR-plan. Wat is nu de eerste controle?'
    out=resolve_current_plan_sources(question,rows,dict(question=question,targets=[]))
    assert out['status']=='unresolved_subject'
    assert verified_plan_source_subject(out,'Eigen plan BTC/EUR',7) is None


@pytest.mark.parametrize('scope',[None,'asset','pair'])
def test_exact_pair_uniqueness_uses_complete_covering_inventory(scope):
    rows=sources('SOL','EUR',1);sibling(rows)
    inventory=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')
    if scope:inventory['asset_filter']='SOL'
    if scope=='pair':
        inventory['quote_currency_filter']='EUR';inventory['setups']=inventory['setups'][:1];inventory['setup_count']=1
    question='Wat is de eerste controle voor mijn SOL/EUR-plan?'
    out=resolve_current_plan_sources(question,rows,dict(question=question,targets=[]))
    assert out['status']=='unique_current_parent' and out['parent']['setup_id']==9


@pytest.mark.parametrize('kind',['rule_origin','score_snapshot_fit'])
def test_legacy_subject_cannot_erase_prior_proved_instrument(kind):
    rows=sources('SOL','EUR',1)
    old=sources('SOL','USDT',3)
    prior=previous(old)
    prior['tool_trace']=({'result':{'results':old}},)
    question=('Waarom gebruikt deze bot juist die scoreband? Lees alleen.' if kind=='rule_origin' else
        'Is die score nu een actuele meting en voldoe ik daarmee al aan mijn opgeslagen koopzone? Noem de werkelijke oudste indicatorbron. Lees alleen.')
    out=resolve_current_plan_sources(question,rows,contract(question,rows),previous=prior,owner_user_id=7,conversation_id='plan-sources')
    assert out['status']=='unresolved_subject'


@pytest.mark.parametrize('field,value',[('setup_id',999),('symbol','BTC'),('pair','SOL/USDT'),('quote_currency','USDT'),('market_id',3)])
def test_inventory_child_strategy_conflict_cannot_mint_bot_focus(field,value):
    rows=sources('SOL','EUR',1)
    inventory=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')
    inventory['setups'][0]['linked_strategies'][0][field]=value
    question='Waarom gebruikt deze bot juist die scoreband? Lees alleen.'
    out=resolve_current_plan_sources(question,rows,contract(question,rows),previous=previous(rows),owner_user_id=7,conversation_id='plan-sources')
    assert out['status']=='unresolved_subject'
    assert verified_plan_source_subject(out,'Eigen plan SOL/EUR',7) is None


@pytest.mark.parametrize('defect',['new_parent','missing_parent','different_identity','duplicate_sid'])
@pytest.mark.parametrize('kind',['first_check','rule_origin'])
def test_inventory_projection_conflicts_cannot_certify_a_plan(defect,kind):
    rows=sources('SOL','EUR',1)
    inventory=next(row for row in rows if row['scope']=='read_saved_setup_inventory')
    narrow=deepcopy(inventory);narrow['data']['asset_filter']='SOL';narrow['data']['timeframe_filter']='4H'
    if defect=='new_parent':narrow['data']['setups'][0].update(setup_id=10,name='Andere setup')
    elif defect=='missing_parent':narrow['data']['setups']=[];narrow['data']['setup_count']=0
    elif defect=='different_identity':narrow['data']['setups'][0]['name']='Andere naam'
    elif defect=='duplicate_sid':
        other=deepcopy(inventory['data']['setups'][0]);other.update(pair='SOL/USDT',quote_currency='USDT',market_id=3,name='USDT-plan')
        inventory['data']['setups'].append(other);inventory['data']['setup_count']=2
    rows.append(narrow)
    q=('Ik bedoel mijn SOL/EUR-plan. Wat is nu de eerste controle?' if kind=='first_check' else 'Waarom gebruikt deze bot juist die scoreband? Lees alleen.')
    out=resolve_current_plan_sources(q,rows,contract(q,rows),previous=previous(rows),owner_user_id=7,conversation_id='plan-sources')
    assert out['status']!='unique_current_parent'
    if defect in {'duplicate_sid','different_identity'}:
        assert verified_plan_source_subject(out,'Eigen plan SOL/EUR',7) is None


@pytest.mark.parametrize('filtered_time',['4H','1D'])
def test_coherent_timeframe_projection_preserves_unique_pair_parent(filtered_time):
    rows=sources('SOL','EUR',1)
    inventory=next(row for row in rows if row['scope']=='read_saved_setup_inventory')
    narrow=deepcopy(inventory);narrow['data']['asset_filter']='SOL';narrow['data']['timeframe_filter']=filtered_time
    if filtered_time=='1D':narrow['data']['setups']=[];narrow['data']['setup_count']=0
    rows.append(narrow)
    q='Ik bedoel mijn SOL/EUR-plan. Wat is nu de eerste controle?'
    out=resolve_current_plan_sources(q,rows,contract(q,rows))
    assert out['status']=='unique_current_parent'


def test_explicit_held_pair_can_use_its_complete_quote_filtered_inventory():
    rows=sources('SOL','USDT',3)
    inventory=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')
    inventory.update(asset_filter='SOL',quote_currency_filter='USDT')
    q='Hoe staat mijn SOL/USDT Paper-positie ervoor en wat zou jij in mijn situatie doen?'
    out=resolve_current_plan_sources(q,rows,contract(q,rows))
    assert out['status']=='unique_current_parent'
    cert=verified_plan_source_subject(out,render_resolved_plan_sources(out),7)
    assert cert['pair']=='SOL/USDT' and cert['bot_id']==7
    inventory['quote_currency_filter']='EUR'
    assert resolve_current_plan_sources(q,rows,contract(q,rows))['status']=='unresolved_subject'


@pytest.mark.parametrize('extra',['',' Gebruik daarvoor Groei.',' Koop nu voor 10 euro.'])
def test_style_continuation_reuses_whole_request_proof_without_promoting_unknown_targets(extra):
    from backend.services.finn_v2_coach_evidence_plan import ordinary_coach_recovery_subject
    rows=sources('SOL','EUR',1)
    q='Waarom past dat bij mijn voorzichtige handelsstijl?'+extra
    turn=contract(q,rows)
    turn['coach_evidence_plan']=dict(topics=['profile','setup','score','portfolio','bot'],personal_plan_advice=False)
    out=ordinary_coach_recovery_subject(q,turn,tuple(rows),continued_setup_id=9)
    if extra:assert out is None
    else:assert out and out[0]==9


def test_bound_prior_bot_cannot_erase_a_failed_current_inventory_graph():
    rows=sources();prior=previous(rows)
    prior['verified_setup_subject'].update(subject_kind='paper_bot',bot_id=7,strategy_id=11,pair='SOL/EUR',quote_currency='EUR',market_id=1)
    prior['tool_trace']=({'result':{'results':deepcopy(rows)}},)
    inventory=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')
    inventory['setups'][0]['linked_strategies'][0]['setup_id']=999
    q='Waarom gebruikt deze bot juist die scoreband? Lees alleen.'
    out=resolve_current_plan_sources(q,rows,contract(q,rows),previous=prior,owner_user_id=7,conversation_id='plan-sources')
    assert out['status']=='conflicting_relevant_sources' and not out['bot_bound']
    text=render_resolved_plan_sources(out)
    assert 'spreken elkaar tegen' in text
    assert 'Deze Paper-bot (bot 7) volgt setup' not in text
    assert 'De scorevoorwaarde staat op deze opgeslagen setup' not in text
    assert 'niet als bevestigde regel' in text
    answer=minimal(q,rows,prior=prior)
    assert answer.status in {'completed','clarification_required'}
    assert 'Deze Paper-bot (bot 7) volgt setup' not in answer.text
    assert 'niet als bevestigde regel' in answer.text
    cert=verified_plan_source_subject(out,text,7)
    assert cert is None or cert['subject_kind']=='saved_plan' and 'bot_id' not in cert


@pytest.mark.parametrize('stored_timeframe',['4h','4H'])
def test_inventory_projection_matches_producer_timeframe_case_semantics(stored_timeframe):
    rows=sources('SOL','EUR',1)
    setup=next(row['data'] for row in rows if row['scope']=='read_active_setup')
    setup['timeframe']=stored_timeframe
    inventory=next(row for row in rows if row['scope']=='read_saved_setup_inventory')
    inventory['data']['setups'][0]['timeframe']=stored_timeframe
    narrow=deepcopy(inventory);narrow['data'].update(asset_filter='SOL',timeframe_filter='4H')
    rows.append(narrow)
    q='Ik bedoel mijn SOL/EUR-plan. Wat is nu de eerste controle?'
    out=resolve_current_plan_sources(q,rows,contract(q,rows))
    assert out['status']=='unique_current_parent',out['conflicts']
    assert inventory['data']['setups'][0]['timeframe']==stored_timeframe
    narrow['data']['timeframe_filter']='1D'
    assert resolve_current_plan_sources(q,rows,contract(q,rows))['status']!='unique_current_parent'


def test_complete_current_inventory_absence_is_a_conflict_not_missing_prior_evidence():
    rows=sources();prior=previous(rows)
    prior['verified_setup_subject'].update(subject_kind='paper_bot',bot_id=7,strategy_id=11,pair='SOL/EUR',quote_currency='EUR',market_id=1)
    prior['tool_trace']=({'result':{'results':deepcopy(rows)}},)
    inventory=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')
    inventory.update(setups=[],setup_count=0)
    q='Waarom gebruikt deze bot juist die scoreband? Lees alleen.'
    out=resolve_current_plan_sources(q,rows,contract(q,rows),previous=prior,owner_user_id=7,conversation_id='plan-sources')
    assert out['status']=='conflicting_relevant_sources' and not out['bot_bound']
    answer=minimal(q,rows,prior=prior)
    assert 'spreken elkaar tegen' in answer.text and 'niet als bevestigde regel' in answer.text
    cert=verified_plan_source_subject(out,answer.text,7)
    assert cert is None or cert['subject_kind']=='saved_plan' and 'bot_id' not in cert
