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
def test_coach_inventory_timeframe_is_user_owned_not_model_or_page(written,expected):
    import asyncio
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses,response,tool_call
    fake=FakeResponses(response("read",calls=[tool_call("plan","get_active_plan_and_strategy",dict(asset="SOL",quote_currency="EUR",timeframe="1W"))]),response("answer",text="De bronnen zijn gelezen."))
    front=FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake),session=object(),user_id=7,run_id="user-timeframe",model_led_coach=True)
    calls=[]
    async def reads(call):
        calls.append(call)
        return dict(status="completed",results=[])
    front.reads=reads
    asyncio.run(front.run(message=f"Wat zou jij doen met mijn SOL/EUR-plan{written}? Lees alleen.",
        instructions=front._model_led_instructions("nl"),conversation_context={},verified_asset="SOL"))
    assert calls
    assert calls[0].inputs.get("timeframe")==expected
