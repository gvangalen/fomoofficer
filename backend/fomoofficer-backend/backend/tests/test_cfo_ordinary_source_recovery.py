"""A rejected score clause does not erase a proved current personal plan."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from backend.tests.test_cfo_coach_fact_boundaries import evidence
from backend.services.finn_v2_coach_evidence_plan import ordinary_coach_recovery_subject
from backend.services.finn_v2_run_service import _minimal_read_answer


def current_rows():
    rows=list(deepcopy(evidence()))
    setup=next(r['data'] for r in rows if r['scope']=='read_active_setup')
    rows.append(dict(scope='read_saved_setup_inventory',status='completed',data=dict(
        complete=True,asset_filter='SOL',timeframe_filter=None,quote_currency_filter='EUR',
        setup_count=1,setups=[deepcopy(setup)])))
    rows.append(dict(scope='read_active_asset',status='completed',asset='SOL',data=dict(
        symbol='SOL',pair='SOL/EUR',quote_currency='EUR',market_id=1,asset_class='crypto')))
    return rows


def contract(question):
    return dict(question=question,targets=[dict(setup_id=9,name='Eigen plan',evidence=dict(symbol='SOL'))],
        coach_evidence_plan=dict(topics=['setup','score'],personal_plan_advice=True))


def test_ordinary_current_question_rebuilds_existing_typed_answer_after_bad_model_score_clause():
    q='Wat zou jij doen met mijn SOL/EUR-plan? Lees alleen.'
    rows=current_rows();c=contract(q)
    assert ordinary_coach_recovery_subject(q,c,tuple(rows))
    bad='Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.'
    prepared=SimpleNamespace(response=SimpleNamespace(text=bad,tool_trace=({'result':{'results':rows}},),
        uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
    result=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result.reason
    assert result.reason=='coach_score_condition_source_recovered'
    assert bad not in result.text
    assert '90–100' in result.text and '50' in result.text and 'Eigen plan' in result.text


@pytest.mark.parametrize('q',[
    'Wat betekent mijn SOL/EUR-score voor mijn plan? Gebruik niet het huidige plan.',
    'Wat betekent mijn SOL/EUR-score voor mijn andere plan?',
    'Wat betekent mijn SOL/EUR-score voor mijn andere SOL/EUR-plan?',
    'Wat betekent mijn SOL/EUR-score voor mijn plan Onbekend?',
    'Wat betekent mijn SOL/EUR-score voor mijn plan: Groei?',
    'Wat betekent mijn SOL/EUR-score voor mijn plan, Groei?',
    'Wat betekent mijn SOL/EUR-score voor setup X?',
    'Wat betekent mijn SOL/EUR-score voor plan Groei?',
    'Wat betekent mijn SOL/EUR-score voor mijn plan in 2025?',
    'Wat betekent mijn SOL/EUR-score voor mijn plan van vorige maand?',
    'Wat betekent mijn SOL/USDT-score voor mijn SOL/EUR-plan?',
    'Wat betekent mijn SOL/EUR-score voor mijn Live-plan?',
    'Wat betekent mijn SOL/EUR-score voor mijn strategie Onbekend?',
    'Wat betekent mijn SOL/EUR-score voor mijn plan? Ik bedoel een ander.',
    'Wat betekent mijn SOL/EUR-score voor mijn plan? Niet deze.',
    'Wat betekent mijn SOL/EUR-score voor mijn plan of dat?',
    'Koop nu SOL/EUR volgens mijn plan.',
    'Is de SOL/EUR-score 70 genoeg voor mijn plan en waarom?',
    'Als de SOL/EUR-score 70 is, past die dan bij mijn plan en wat doe ik?',
])
def test_ordinary_recovery_never_promotes_an_unknown_other_or_historical_target(q):
    assert ordinary_coach_recovery_subject(q,contract(q),tuple(current_rows())) is None


@pytest.mark.parametrize('bad',['other_parent','other_market','other_strategy','missing_inventory','two_plans','filtered_ids','timeframe','other_target','empty_score'])
def test_ordinary_recovery_requires_current_complete_parent_evidence(bad):
    q='Wat zou jij doen met mijn SOL/EUR-plan? Lees alleen.'
    rows=current_rows();c=contract(q);trace=()
    if bad=='other_parent':next(r['data'] for r in rows if r['scope']=='read_linked_strategy')['setup_id']=99
    if bad=='other_market':next(r['data'] for r in rows if r['scope']=='read_active_asset')['market_id']=2
    if bad=='other_strategy':next(r['data'] for r in rows if r['scope']=='read_linked_strategy')['strategy_id']=None
    if bad=='missing_inventory':rows=[r for r in rows if r['scope']!='read_saved_setup_inventory']
    if bad=='two_plans':
        inv=next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory');inv['setups'].append(dict(inv['setups'][0],setup_id=10,name='Ander plan'));inv['setup_count']=2
    if bad=='filtered_ids':trace=({'arguments':{'setup_ids':[9]}},)
    if bad=='timeframe':next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory')['timeframe_filter']='4H'
    if bad=='other_target':c['targets'][0]['setup_id']=10
    if bad=='empty_score':rows=[r for r in rows if r['scope']!='read_asset_scores']
    assert ordinary_coach_recovery_subject(q,c,tuple(rows),tool_trace=trace) is None


def test_account_score_rejection_preserves_existing_account_recovery_even_with_coach_plan():
    q='Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan?'
    c=contract(q);c['coach_evidence_plan']=dict(topics=['portfolio','profile'],personal_plan_advice=True)
    prepared=SimpleNamespace(response=SimpleNamespace(text='De score 50 voldoet aan de scoreband 90–100.',
        tool_trace=({'result':{'results':current_rows()}},),uses_previous_response=False,turn_contract=c),
        previous_response=None,locale='nl',proposal_analysis=None)
    result=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result.reason
    assert '€248' in result.text and '€240' in result.text and '€8' in result.text
    assert 'Welk opgeslagen plan' not in result.text


@pytest.mark.parametrize("written,expected",[("",None),(" op 4H","4H"),(" op 1D","1D")])
def test_native_coach_timeframe_records_main_choice_without_certifying_wrong_scope(written,expected):
    import asyncio
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses,response,tool_call
    question=f"Wat zou jij doen met mijn SOL/EUR-plan{written}? Lees alleen."

    def run_with_main_timeframe(timeframe):
        fake=FakeResponses(response("read",calls=[tool_call("plan","get_active_plan_and_strategy",
            dict(asset="SOL",quote_currency="EUR",timeframe=timeframe))]),
            response("answer",text="De bronnen zijn gelezen."))
        front=FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake),session=object(),
            user_id=7,run_id="user-timeframe",model_led_coach=True)
        calls=[]
        async def reads(call):
            calls.append(call)
            return dict(status="completed",results=[])
        front.reads=reads
        result=asyncio.run(front.run(message=question,
            instructions=front._model_led_instructions("nl"),conversation_context={},
            verified_asset="SOL"))
        return result,calls

    # Main's 1W choice is a Step-2 quality negative for these user scopes.
    # The server must not silently relabel that source as user-requested.
    wrong,calls=run_with_main_timeframe("1W")
    assert calls and calls[0].inputs.get("timeframe")=="1W"
    assert wrong.response.text=="De bronnen zijn gelezen."
    assert wrong.model_owned_read_admission is not None

    # The same registered READ contract can carry the actual requested
    # timeframe when Main selects it; no page-derived 1W is injected.
    correct,calls=run_with_main_timeframe(expected)
    assert calls and calls[0].inputs.get("timeframe")==expected
    assert correct.response.text=="De bronnen zijn gelezen."
    assert correct.model_owned_read_admission is not None


@pytest.mark.parametrize('quote_filter',[None,'EUR'])
def test_implicit_asset_reference_cannot_choose_one_of_different_quote_plans(quote_filter):
    q='Wat zou jij doen met mijn SOL-plan? Lees alleen.'
    rows=current_rows();inv=next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory')
    inv['quote_currency_filter']=quote_filter
    if quote_filter is None:
        inv['setups'].append(dict(inv['setups'][0],setup_id=10,name='Andere USDT strategie',
            pair='SOL/USDT',quote_currency='USDT',market_id=2));inv['setup_count']=2
    assert ordinary_coach_recovery_subject(q,contract(q),tuple(rows)) is None


@pytest.mark.parametrize('asset,quote,market',[('BTC','EUR',2),('SOL','USDT',3),('AAPL','USD',None)])
def test_coordinated_plan_and_bot_proposal_uses_one_proved_current_parent(asset,quote,market):
    q=f'Wat zou jij doen met mijn {asset}/{quote}-plan en botvoorstel? Lees alleen.'
    rows=current_rows()
    for r in rows:
        data=r['data']
        if r['scope'] in {'read_active_asset','read_active_setup','read_linked_strategy','read_asset_scores','read_linked_bot'}:
            data.update(symbol=asset,pair=f'{asset}/{quote}',quote_currency=quote,market_id=market)
            if r['scope']=='read_active_asset' and market is None:data['pair']=None
            r['asset']=asset
        if r['scope']=='read_portfolio':
            data['bots'][0].update(symbol=asset,name='Eigen bot')
        if r['scope']=='read_saved_setup_inventory':
            data['asset_filter']=asset;data['quote_currency_filter']=quote
            data['setups'][0].update(symbol=asset,pair=f'{asset}/{quote}',quote_currency=quote,market_id=market)
    rows.append(dict(scope='read_review_history',status='completed',asset=asset,data=dict(latest_bot_decisions=[dict(
        bot_id=7,symbol=asset,pair=f'{asset}/{quote}',is_live=False,bot_pair_bound=True,action='hold',
        decision_at='2026-12-18T13:12:22+00:00',decision_reason='Opgeslagen voorwaarden passen niet.')])) )
    c=contract(q);c['targets'][0]['evidence']['symbol']=asset;c['coach_evidence_plan']['topics']=['setup','score','bot']
    assert ordinary_coach_recovery_subject(q,c,tuple(rows))
    prepared=SimpleNamespace(response=SimpleNamespace(text='Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.',
        tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
    result=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result.reason
    assert result.reason=='coach_score_condition_source_recovered'
    assert '90–100' in result.text and '50' in result.text and 'Eigen plan' in result.text


@pytest.mark.parametrize('q',[
    'Wat zou jij doen met mijn SOL/EUR-plan, genaamd Groei? Lees alleen.',
    'Wat zou jij doen met mijn SOL/EUR-plan, “Groei”? Lees alleen.',
    'Wat zou jij doen met mijn SOL/EUR-plan? Ik bedoel Groei. Lees alleen.',
    'Wat zou jij doen met mijn SOL/EUR-plan? Genaamd Groei. Lees alleen.',
    'Wat zou jij doen met mijn SOL/EUR-plan? Called Growth. Lees alleen.',
])
def test_unknown_apposition_or_correction_never_recovers_an_unsolicited_current_plan(q):
    rows=current_rows();c=contract(q)
    assert ordinary_coach_recovery_subject(q,c,tuple(rows)) is None
    prepared=SimpleNamespace(response=SimpleNamespace(text='Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.',
        tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
    result=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert result.status=='clarification_required'
    assert result.reason!='coach_score_condition_source_recovered'


@pytest.mark.parametrize('reference',['Ik bedoel Eigen plan.','Ik bedoel “Eigen plan”.','Ik heb het over mijn Eigen plan.'])
def test_an_explicit_owned_correction_still_binds_the_exact_current_subject(reference):
    q=f'Wat zou jij doen met mijn SOL/EUR-plan? {reference} Lees alleen.'
    assert ordinary_coach_recovery_subject(q,contract(q),tuple(current_rows()))


@pytest.mark.parametrize("other_name",["Eigen plan","EIGEN PLAN","Eigen  plan"])
def test_a_duplicate_name_across_quotes_is_not_an_explicit_parent_identity(other_name):
    q='Wat zou jij doen met mijn SOL-plan? Ik bedoel Eigen plan. Lees alleen.'
    rows=current_rows();inv=next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory')
    inv['quote_currency_filter']=None
    inv['setups'].append(dict(inv['setups'][0],setup_id=10,name=other_name,pair='SOL/USDT',quote_currency='USDT',market_id=2));inv['setup_count']=2
    assert ordinary_coach_recovery_subject(q,contract(q),tuple(rows)) is None


@pytest.mark.parametrize("repeat",[False,True])
@pytest.mark.parametrize("draft,reason",[("De score moet minstens 90 zijn om binnen je band te vallen.","coach_score_condition_source_recovered"),("Je hebt deze positie voor €10 gekocht.",None)])
def test_complete_current_position_source_recovers_score_free_meaning_with_an_unrelated_plan(draft,reason,repeat):
    q='Wat betekent mijn SOL/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.'
    rows=current_rows();parent=next(r['data'] for r in rows if r['scope']=='read_active_setup')
    parent.update(min_benchmark_score=None,max_benchmark_score=None,setup_type='dca',dca_frequency='daily',dca_trigger_mode='calendar',
        saved_market_condition=dict(kind='none',effect='no_score_filter'))
    inv=next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory')
    inv['setups'][0]=dict(parent,linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],
        linked_strategies=[dict(strategy_id=11,name='Eigen strategie')])
    inv['setups'].append(dict(inv['setups'][0],setup_id=10,name='Ander plan',linked_bots=[],linked_strategies=[]));inv['setup_count']=2
    next(r['data'] for r in rows if r['scope']=='read_portfolio')['environment']='paper'
    next(r['data'] for r in rows if r['scope']=='read_linked_strategy').update(base_amount=10,execution_mode='fixed',currency='EUR')
    next(r['data'] for r in rows if r['scope']=='read_linked_bot').update(symbol='SOL',quote_currency='EUR',mode='manual',is_active=False,operational_status='paused')
    rows.append(dict(scope='read_review_history',status='completed',asset='SOL',data=dict(latest_bot_decisions=[dict(
        bot_id=7,symbol='SOL',pair='SOL/EUR',is_live=False,bot_pair_bound=True,action='hold',
        decision_at='2026-12-18T13:12:22+00:00',decision_reason='Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.')])) )
    c=contract(q);c['coach_evidence_plan']['topics']=['setup','score','bot','portfolio']
    assert ordinary_coach_recovery_subject(q,c,tuple(rows))
    trace=({'result':{'results':rows}},)
    if repeat:trace += ({'result':{'results':deepcopy(rows)}},)
    prepared=SimpleNamespace(response=SimpleNamespace(text=draft,
        tool_trace=trace,uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
    result=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result.reason
    assert result.reason==reason
    assert draft not in result.text
    assert 'geen opgeslagen scorefilter' in result.text
    assert 'dagelijkse' in result.text and '10 EUR' in result.text
    assert '90–100' not in result.text
    assert 'hold' in result.text
    assert 'Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark' in result.text
    assert 'die reden bewijst dus geen huidige scoregrens' in result.text



def test_named_score_free_setup_does_not_repeat_saved_execution_amount():
    from backend.services.finn_v2_coach_source_fallback import render_selected_setup_read_recovery
    rows=current_rows();setup=next(r['data'] for r in rows if r['scope']=='read_active_setup')
    next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory').update(asset_filter=None,quote_currency_filter=None)
    setup.update(min_benchmark_score=None,max_benchmark_score=None,setup_type='dca',dca_frequency='daily',dca_trigger_mode='calendar',saved_market_condition=dict(kind='none',effect='no_score_filter'))
    next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory')['setups']=[dict(setup)]
    next(r['data'] for r in rows if r['scope']=='read_linked_strategy').update(base_amount=10,execution_mode='fixed',currency='EUR')
    text=render_selected_setup_read_recovery(question='Eigen plan',evidence=tuple(rows),contract=contract('Eigen plan'),user_time_zone='Europe/Amsterdam')
    assert text
    assert text.count('Het opgeslagen vaste bedrag is 10 EUR.')==1
    assert text.count('kalender-DCA met een dagelijkse planning')==1


@pytest.mark.parametrize('inventory_state',[
    'complete','missing','filtered','partial','duplicate_name','wrong_count','other_market','other_parent',
])
def test_literal_score_free_choice_controller_requires_current_owner_uniqueness(inventory_state):
    q='Eigen plan';rows=current_rows();c=contract(q);c.pop('coach_evidence_plan')
    setup=next(r['data'] for r in rows if r['scope']=='read_active_setup')
    setup.update(min_benchmark_score=None,max_benchmark_score=None,setup_type='dca',dca_frequency='daily',
        dca_trigger_mode='calendar',saved_market_condition=dict(kind='none',effect='no_score_filter'))
    strategy=next(r['data'] for r in rows if r['scope']=='read_linked_strategy')
    strategy.update(base_amount=10,execution_mode='fixed',currency='EUR')
    inv=next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory')
    inv.update(asset_filter=None,quote_currency_filter=None,setups=[deepcopy(setup)])
    if inventory_state=='missing':rows=[r for r in rows if r['scope']!='read_saved_setup_inventory']
    if inventory_state=='filtered':inv['asset_filter']='SOL'
    if inventory_state=='partial':inv['complete']=False
    if inventory_state=='duplicate_name':
        inv['setups'].append(dict(setup,setup_id=10));inv['setup_count']=2
    if inventory_state=='wrong_count':inv['setup_count']=2
    if inventory_state=='other_market':strategy.update(pair='SOL/USDT',quote_currency='USDT',market_id=2)
    if inventory_state=='other_parent':strategy['setup_id']=10
    # Exact clause from the rejected dd3 provider exchange: this truthful
    # absence statement reaches the existing score-condition recovery path.
    bad='De setup vermeldt dus geen scoregrens waaraan je eerst moet voldoen.'
    prepared=SimpleNamespace(response=SimpleNamespace(text=bad,tool_trace=({'result':{'results':rows}},),
        uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
    result=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    if inventory_state=='complete':
        assert result.status=='completed',result.reason
        assert 'Eigen plan' in result.text and 'geen opgeslagen scorefilter' in result.text
        assert 'dagelijkse' in result.text and '10 EUR' in result.text
        assert '90–100' not in result.text and 'Welk opgeslagen plan' not in result.text
    else:
        assert result.status!='completed'
        assert bad not in result.text


def test_ordinary_identity_compares_complete_requested_inventory_not_projection_filter_labels():
    q='Wat zou jij doen met mijn SOL-plan? Lees alleen.'
    rows=current_rows(); inv=next(r for r in rows if r['scope']=='read_saved_setup_inventory')
    inv['data']['quote_currency_filter']=None
    rows.append(deepcopy(inv)); rows[-1]['data']['asset_filter']=None
    assert ordinary_coach_recovery_subject(q,contract(q),tuple(rows))
    rows[-1]['data']['setups'].append(dict(inv['data']['setups'][0],setup_id=10,name='Andere USDT',pair='SOL/USDT',quote_currency='USDT',market_id=2))
    assert ordinary_coach_recovery_subject(q,contract(q),tuple(rows)) is None


@pytest.mark.parametrize('bad',[False,True])
def test_selected_parent_accepts_only_independently_proved_paper_projection(bad):
    from backend.services.finn_v2_coach_source_fallback import _selected_setup_sources_match
    rows=current_rows(); portfolio=next(r['data'] for r in rows if r['scope']=='read_portfolio')
    portfolio.update(environment=None,valuation_available=True,covered_scopes=['paper_bot_portfolio_valuation'],broker_holdings=[])
    portfolio['bots'][0]['is_live']=bad
    assert _selected_setup_sources_match(tuple(rows),'SOL','Mijn SOL/EUR-plan',('portfolio',),9) is (not bad)


@pytest.mark.parametrize('extra',[
    'Het heet Groei.',
    'Gebruik daarvoor Groei.',
    'wat ik Groei noem',
    'Deze heet Eigen plan maar ik bedoel Groei.',
])
def test_ordinary_recovery_consumes_every_clause_instead_of_ignoring_unknown_referents(extra):
    q=f'Wat zou jij doen met mijn SOL/EUR-plan? {extra} Lees alleen.'
    rows=current_rows(); c=contract(q)
    assert ordinary_coach_recovery_subject(q,c,tuple(rows)) is None
    prepared=SimpleNamespace(response=SimpleNamespace(text='Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.',
        tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
    assert _minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam').status=='clarification_required'


@pytest.mark.parametrize('question',[
    'Waarom past dat bij mijn voorzichtige handelsstijl?',
    'Zou jij de koopgrens verlagen zodat ik wel kan instappen?',
])
@pytest.mark.parametrize('broken',[None,'foreign','not_immediate','nonterminal','extra_reference'])
def test_personal_why_and_boundary_followup_reads_current_sources_only_for_verified_immediate_subject(question,broken):
    from backend.services.finn_v2_responses_front_door import _coaching_plan_for_question
    from backend.tests.test_cfo_saved_score_condition import previous_plan_for_sufficiency
    previous=previous_plan_for_sufficiency()
    previous['turn_contract'].pop('coach_evidence_plan') # factual prior still selected one verified plan
    if broken=='foreign':previous['owner_user_id']=8
    if broken=='not_immediate':previous['read_focus_is_immediate']=False
    if broken=='nonterminal':previous['terminal_status']='clarification_required'
    if broken=='extra_reference':question+=' Het heet Groei.'
    plan=_coaching_plan_for_question(question,previous,named_asset_count=0,read_only=True,owner_id=7)
    if broken:assert plan is None
    else:
        assert plan and plan.personal_plan_advice
        assert {'read_active_setup','read_linked_strategy','read_asset_scores','read_profile','read_portfolio'}<=set(plan.read_tools)


@pytest.mark.parametrize('bad',[None,'parent','strategy','quote','market'])
def test_legacy_stock_bot_without_quote_requires_exact_current_parent_and_strategy(bad):
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
    rows=[dict(scope='read_active_setup',status='completed',data=dict(setup_id=9,symbol='AAPL',pair='AAPL/USD',quote_currency='USD',market_id=None)),
        dict(scope='read_linked_strategy',status='completed',data=dict(setup_id=9,strategy_id=11,symbol='AAPL',pair='AAPL/USD',quote_currency='USD',market_id=None)),
        dict(scope='read_linked_bot',status='completed',data=dict(setup_id=9,strategy_id=11,bot_id=7,symbol='AAPL',pair=None,quote_currency=None,market_id=None,is_live=False))]
    bot=rows[-1]['data']
    if bad=='parent':bot['setup_id']=10
    if bad=='strategy':bot['strategy_id']=12
    if bad=='quote':bot['quote_currency']='EUR'
    if bad=='market':bot['market_id']=3
    scoped=exact_pair_read_evidence(tuple(rows),'AAPL','Wat vind je van mijn AAPL/USD-plan?')
    assert any(r['scope']=='read_linked_bot' for r in scoped) is (bad is None)


@pytest.mark.parametrize('drift',[False,True])
def test_repeated_position_reads_require_every_complete_inventory_to_keep_the_parent_link(drift):
    q='Wat betekent mijn SOL/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.'
    first=current_rows()
    inventory=next(r['data'] for r in first if r['scope']=='read_saved_setup_inventory')
    inventory['setups'][0].update(linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],
        linked_strategies=[dict(strategy_id=11,name='Eigen strategie')])
    next(r['data'] for r in first if r['scope']=='read_portfolio')['environment']='paper'
    second=deepcopy(first)
    if drift:next(r['data'] for r in second if r['scope']=='read_saved_setup_inventory')['setups'][0]['linked_bots']=[]
    proof=ordinary_coach_recovery_subject(q,contract(q),tuple(first+second),tool_trace=(
        {'result':{'results':first}}, {'result':{'results':second}}))
    assert bool(proof) is (not drift)


@pytest.mark.parametrize('bad',[None,'implicit_pair','ambiguous_inventory','unknown_name','missing_setup'])
def test_targetless_explicit_pair_coaching_requires_complete_unique_current_owner_plan(bad):
    q='Wat zou jij doen met mijn SOL/EUR-plan? Lees alleen.'
    rows=current_rows(); c=contract(q);c['targets']=[]
    if bad=='implicit_pair':q=q.replace('SOL/EUR','SOL')
    if bad=='ambiguous_inventory':
        inv=next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory');inv['setups'].append(dict(inv['setups'][0],setup_id=10,name='Ander plan'));inv['setup_count']=2
    if bad=='unknown_name':q+=' Het heet Groei.'
    if bad=='missing_setup':rows=[r for r in rows if r['scope']!='read_active_setup']
    proof=ordinary_coach_recovery_subject(q,c,tuple(rows))
    assert bool(proof) is (bad is None)
    if bad is None:
        prepared=SimpleNamespace(response=SimpleNamespace(text='Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.',
            tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
        answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
        assert answer.status=='completed',answer.reason
        assert 'Eigen plan' in answer.text and '90–100' in answer.text


def test_targetless_explicit_pair_answer_keeps_same_chat_parent_when_sibling_quote_is_read_later():
    from backend.services.finn_v2_verified_setup_reference import verified_selected_setup
    q='Wat zou jij doen met mijn SOL/EUR-plan? Lees alleen.'
    rows=current_rows(); c=contract(q); c['targets']=[]
    own=next(r for r in rows if r['scope']=='read_active_setup')
    sibling=deepcopy(own);sibling['data'].update(setup_id=10,name='Afzonderlijk USDT plan',pair='SOL/USDT',quote_currency='USDT',market_id=2)
    rows.append(sibling)
    inventory=next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory')
    inventory['quote_currency_filter']=None
    inventory['setups'].append(deepcopy(sibling['data']));inventory['setup_count']=2
    trace=({'status':'completed','result':{'results':rows}},)
    prepared=SimpleNamespace(response=SimpleNamespace(text='Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.',
        tool_trace=trace,uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',answer.reason
    previous=dict(owner_user_id=7,terminal_status='completed',read_focus_is_immediate=True,
        user_message=q,answer=answer.text,tool_trace=trace,turn_contract=c)
    assert verified_selected_setup(previous)==(9,'Eigen plan')


@pytest.mark.parametrize('bad',[None,'unknown_name','duplicate_name','missing_inventory','filtered_inventory'])
def test_exact_named_setup_selection_recovers_no_score_filter_in_the_full_controller(bad):
    q='Onbekend plan' if bad=='unknown_name' else 'Eigen plan'
    rows=current_rows(); setup=next(r['data'] for r in rows if r['scope']=='read_active_setup')
    setup.update(min_benchmark_score=None,max_benchmark_score=None,setup_type='dca',dca_frequency='daily',dca_trigger_mode='calendar',saved_market_condition=dict(kind='none',effect='no_score_filter'))
    inventory=next(r['data'] for r in rows if r['scope']=='read_saved_setup_inventory')
    inventory['setups']=[dict(setup)]
    if bad!='filtered_inventory':inventory.update(asset_filter=None,quote_currency_filter=None)
    if bad=='duplicate_name':inventory['setups'].append(dict(setup,setup_id=10,name='EIGEN  PLAN'));inventory['setup_count']=2
    if bad=='missing_inventory':rows=[r for r in rows if r['scope']!='read_saved_setup_inventory']
    next(r['data'] for r in rows if r['scope']=='read_linked_strategy').update(base_amount=10,execution_mode='fixed',currency='EUR')
    c=contract(q); c.pop('coach_evidence_plan')
    prepared=SimpleNamespace(response=SimpleNamespace(text='De score moet minstens 90 zijn om binnen je band te vallen.',
        tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    if bad:
        assert answer.status=='clarification_required'
    else:
        assert answer.status=='completed',answer.reason
        assert 'Eigen plan' in answer.text and 'geen opgeslagen scorefilter' in answer.text
        assert 'dagelijkse' in answer.text and '10 EUR' in answer.text
        assert '90–100' not in answer.text
