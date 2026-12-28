"""Two verified read snapshots remain distinct from current-only score evidence."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from backend.tests.test_cfo_coach_fact_boundaries import evidence
from backend.services.finn_v2_source_moment_claims import (
    score_temporality, verified_score_read_comparison, score_evidence_for_followup,
)
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_run_service import _minimal_read_answer

QUESTION='En nu, is de situatie veranderd voor mijn plan?'


def comparison_rows(value=25):
    rows=deepcopy(list(evidence()))
    score=next(row for row in rows if row['scope']=='read_asset_scores')
    score['data'].update(benchmark_score=value,
        component_source_status={key:'fresh' for key in ('market_score','macro_score','technical_score')},
        reported_scores={'market_score':25,'macro_score':25,'technical_score':100 if value==50 else 25},
        component_source_observed_at={'macro':{'dxy':'2026-12-18T13:02:08+00:00'},
            'technical':{'rsi':'2026-12-18T13:23:00+00:00' if value==25 else '2026-12-18T13:20:00+00:00'}})
    score['checked_at']='2026-12-18T13:24:00+00:00' if value==25 else '2026-12-18T13:22:00+00:00'
    score['score_temporality']=score_temporality(score['data'],score['checked_at'])
    return rows


def prior_response():
    return dict(owner_user_id=7,conversation_id='conv-7',run_id='previous-read',
        terminal_status='completed',read_focus_is_immediate=True,
        answer='De score was 50.',tool_trace=[{'result':{'results':comparison_rows(50)}}])


def comparison(current=None, previous=None, question=QUESTION):
    return verified_score_read_comparison(question=question,current=tuple(current or comparison_rows()),
        previous=previous or prior_response(),uses_previous_response=True,owner_user_id=7,conversation_id='conv-7')


def test_changed_score_with_same_oldest_source_keeps_prior_and_current_separate():
    prior=prior_response();current=comparison_rows()
    result=comparison(current,prior)
    assert result and result['before']['benchmark_score']==50 and result['after']['benchmark_score']==25
    assert result['before']['oldest_indicator_source_observed_at']==result['after']['oldest_indicator_source_observed_at']
    current_only=score_evidence_for_followup(tuple(current),prior)
    assert {row['data']['benchmark_score'] for row in current_only}=={25}


def test_controller_replaces_false_unchanged_claim_with_verified_comparison_and_current_plan():
    current=comparison_rows()
    prepared=FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text='De score is niet opnieuw gemeten, dus ik kan niet bevestigen dat de situatie veranderd is.',
            response_id='draft',tool_trace=({'result':{'results':current}},),uses_previous_response=True,
            turn_contract={'targets':[]}),proposal_analysis=None,previous_response=prior_response(),locale='nl')
    answer=_minimal_read_answer(message=QUESTION,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    assert answer.status=='completed',answer
    assert 'van 50' in answer.text and 'naar 25' in answer.text
    assert '90–100' in answer.text and 'niet vervuld' in answer.text
    assert 'zelfde bronmoment' in answer.text and 'niet opnieuw gemeten' not in answer.text
    assert answer.reason=='score_read_comparison'
    assert all(row['data'].get('benchmark_score')!=50 for row in answer.evidence if row['scope']=='read_asset_scores')


@pytest.mark.parametrize('change',['other_owner','boolean_owner','other_conversation','failed_prior','not_immediate',
    'other_pair','other_market','conflicting_prior','unavailable_prior','boolean_score',
    'missing_temporality','invalid_clock','unverified_component','current_conflict'])
def test_comparison_requires_two_immediate_exact_owner_verified_snapshots(change):
    prior=prior_response();current=comparison_rows()
    old=next(r for r in prior['tool_trace'][0]['result']['results'] if r['scope']=='read_asset_scores')
    if change=='other_owner':prior['owner_user_id']=8
    if change=='boolean_owner':prior['owner_user_id']=True
    if change=='other_conversation':prior['conversation_id']='conv-other'
    if change=='failed_prior':prior['terminal_status']='unavailable'
    if change=='not_immediate':prior['read_focus_is_immediate']=False
    if change=='other_pair':old['data'].update(pair='SOL/USDT',quote_currency='USDT')
    if change=='other_market':old['data']['market_id']=999
    if change=='other_setup':
        next(r for r in prior['tool_trace'][0]['result']['results'] if r['scope']=='read_active_setup')['data']['setup_id']=999
    if change=='conflicting_prior':
        other=deepcopy(old);other['data']['benchmark_score']=60;prior['tool_trace'][0]['result']['results'].append(other)
    if change=='unavailable_prior':old['data']['source_status']='stale_sources'
    if change=='boolean_score':old['data']['benchmark_score']=True
    if change=='missing_temporality':old.pop('score_temporality')
    if change=='invalid_clock':old['data']['oldest_indicator_source_observed_at']='2026-12-18'
    if change=='unverified_component':old['data']['component_source_status']['technical_score']='unverified'
    if change=='current_conflict':
        other=deepcopy(next(r for r in current if r['scope']=='read_asset_scores'));other['data']['benchmark_score']=30;current.append(other)
    assert comparison(current,prior) is None


@pytest.mark.parametrize('question',[
    'Is de BTC/USDT-score veranderd voor mijn plan?',
    'Was de score veranderd op 14 december 2026?',
    'Koop nu als de score veranderd is.',
])
def test_explicit_new_asset_time_or_action_cannot_inherit_prior_score(question):
    assert comparison(question=question) is None


@pytest.mark.parametrize('component_changed',[False,True])
def test_unchanged_score_with_later_read_does_not_claim_unchanged_market(component_changed):
    from backend.services.finn_v2_source_moment_claims import render_verified_score_read_comparison
    current=comparison_rows(50);score=next(r for r in current if r['scope']=='read_asset_scores')
    score['checked_at']='2026-12-18T13:24:00+00:00'
    if component_changed:
        score['data']['component_source_observed_at']['technical']['rsi']='2026-12-18T13:23:00+00:00'
    score['score_temporality']=score_temporality(score['data'],score['checked_at'])
    result=comparison(current)
    assert result
    text=render_verified_score_read_comparison(result,user_time_zone='Europe/Amsterdam')
    assert 'bleef 50' in text and 'bewijst niet dat de hele marktsituatie gelijk bleef' in text
    assert 'zelfde bronmoment' in text


@pytest.mark.parametrize('change',['no_previous','not_using_previous','current_older','clock_kind','missing_checked',
    'boolean_market','crypto_usd','stock_market','stock_wrong_quote','nonfinite','missing_component'])
def test_comparison_refuses_untrusted_or_noncanonical_context(change):
    previous=prior_response();current=comparison_rows();score=next(r for r in current if r['scope']=='read_asset_scores')
    uses=True
    if change=='no_previous':previous=None
    if change=='not_using_previous':uses=False
    if change=='current_older':score['score_temporality']['checked_at']='2026-12-18T13:21:00+00:00'
    if change=='clock_kind':score['score_temporality']['kind']='unverified'
    if change=='missing_checked':score['score_temporality'].pop('checked_at')
    if change=='boolean_market':score['data']['market_id']=True
    if change=='crypto_usd':score['data'].update(quote_currency='USD',pair='SOL/USD')
    if change=='stock_market':score['data'].update(symbol='AAPL',quote_currency='USD',pair='AAPL/USD')
    if change=='stock_wrong_quote':score['data'].update(symbol='AAPL',market_id=None,quote_currency='EUR',pair='AAPL/EUR')
    if change=='nonfinite':score['data']['benchmark_score']=float('nan')
    if change=='missing_component':score['data']['reported_scores'].pop('technical_score')
    assert verified_score_read_comparison(question=QUESTION,current=tuple(current),previous=previous,
        uses_previous_response=uses,owner_user_id=7,conversation_id='conv-7') is None


def test_repeated_consistent_reads_keep_distinct_read_clocks():
    current=comparison_rows();score=next(r for r in current if r['scope']=='read_asset_scores')
    repeated=deepcopy(score);repeated['score_temporality']['checked_at']='2026-12-18T13:24:01+00:00';current.append(repeated)
    assert comparison(current)



def test_other_plan_parent_keeps_score_comparison_without_plan_fit_claim():
    previous=prior_response();current=comparison_rows()
    next(r for r in previous['tool_trace'][0]['result']['results'] if r['scope']=='read_active_setup')['data']['setup_id']=999
    result=comparison(current,previous)
    assert result and result['setup_id'] is None
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Er is niets veranderd.',
        response_id='draft',tool_trace=({'result':{'results':current}},),uses_previous_response=True,
        turn_contract={'targets':[]}),proposal_analysis=None,previous_response=previous,locale='nl')
    answer=_minimal_read_answer(message=QUESTION,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    assert answer.status in {'completed','clarification_required'},answer
    assert 'van 50' in answer.text and 'naar 25' in answer.text
    assert '90–100' not in answer.text and 'Welk plan' in answer.text


@pytest.mark.parametrize('asset,quote,market',[('BTC','EUR',1),('BTC','USDT',2),('SOL','EUR',1),('AAPL','USD',None)])
def test_score_comparison_and_current_plan_are_catalog_asset_agnostic(asset,quote,market):
    previous=prior_response();current=comparison_rows()
    for rows in (previous['tool_trace'][0]['result']['results'],current):
        for row in rows:
            if row.get('asset'):row['asset']=asset
            data=row['data']
            if 'symbol' in data:data['symbol']=asset
            if 'pair' in data:data['pair']=f'{asset}/{quote}'
            if 'quote_currency' in data:data['quote_currency']=quote
            if 'market_id' in data:data['market_id']=market
            for bot in data.get('bots',[]):bot.update(symbol=asset,price_quote_currency=quote)
    result=comparison(current,previous)
    assert result and result['pair']==f'{asset}/{quote}' and result['setup_id']==9
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Er is niets veranderd.',
        response_id='draft',tool_trace=({'result':{'results':current}},),uses_previous_response=True,
        turn_contract={'targets':[]}),proposal_analysis=None,previous_response=previous,locale='nl')
    answer=_minimal_read_answer(message=QUESTION,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    assert answer.status=='completed',answer
    assert f'{asset}/{quote}' in answer.text and 'van 50' in answer.text and 'naar 25' in answer.text
    assert '90–100' in answer.text


@pytest.mark.parametrize('change',['name','band','strategy_parent','strategy_amount','missing_strategy'])
def test_same_setup_id_does_not_prove_same_plan_version(change):
    previous=prior_response();current=comparison_rows()
    setup=next(r for r in current if r['scope']=='read_active_setup')['data']
    strategy=next(r for r in current if r['scope']=='read_linked_strategy')['data']
    if change=='name':setup['name']='Changed plan'
    if change=='band':setup['min_benchmark_score']=10
    if change=='strategy_parent':strategy['strategy_id']=999
    if change=='strategy_amount':strategy['base_amount']=20
    if change=='missing_strategy':current=[r for r in current if r['scope']!='read_linked_strategy']
    context=comparison(current,previous)
    assert context and context['setup_id'] is None
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Er is niets veranderd.',
        response_id='draft',tool_trace=({'result':{'results':current}},),uses_previous_response=True,
        turn_contract={'targets':[]}),proposal_analysis=None,previous_response=previous,locale='nl')
    answer=_minimal_read_answer(message=QUESTION,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    assert answer.status in {'completed','clarification_required'},answer
    assert 'van 50' in answer.text and 'naar 25' in answer.text
    assert 'niet vervuld' not in answer.text and 'Welk plan' in answer.text


def test_comparison_clarification_keeps_visible_and_pending_question_equal(monkeypatch):
    import backend.services.finn_v2_run_service as module
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
    real=module._minimal_read_answer
    def intercept(**kwargs):
        if kwargs['prepared'].previous_response is None:
            return FinnResponsesVerifiedAnswer('clarification_required','Welke regel wil je toetsen?',
                'old_rule_choice',(),clarification={'reason':'old_rule_choice','question':'Welke regel wil je toetsen?','choices':['A','B']})
        return real(**kwargs)
    monkeypatch.setattr(module,'_minimal_read_answer',intercept)
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Er is niets veranderd.',
        response_id='draft',tool_trace=({'result':{'results':comparison_rows()}},),uses_previous_response=True,
        turn_contract={'targets':[]}),proposal_analysis=None,previous_response=prior_response(),locale='nl')
    answer=real(message=QUESTION,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    assert answer.status=='clarification_required'
    assert answer.clarification['question']==answer.text and answer.clarification['reason']==answer.reason
    assert answer.clarification['choices']==['A','B'] and 'van 50' in answer.text
    assert answer.reason=='old_rule_choice'  # The existing choice can still be resumed.


@pytest.mark.parametrize('change',['symbol','quote','pair','market','boolean_market','parent','root_asset'])
def test_same_wrong_instrument_strategy_in_both_turns_cannot_prove_plan_fit(change):
    previous=prior_response();current=comparison_rows()
    for rows in (previous['tool_trace'][0]['result']['results'],current):
        item=next(r for r in rows if r['scope']=='read_linked_strategy');data=item['data']
        if change=='symbol':data['symbol']='BTC'
        if change=='quote':data['quote_currency']='USDT'
        if change=='pair':data['pair']='SOL/USDT'
        if change=='market':data['market_id']=999
        if change=='boolean_market':data['market_id']=True
        if change=='parent':data['setup_id']=999
        if change=='root_asset':item['asset']='BTC'
    context=comparison(current,previous)
    assert context and context['setup_id'] is None
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Er is niets veranderd.',
        response_id='draft',tool_trace=({'result':{'results':current}},),uses_previous_response=True,
        turn_contract={'targets':[]}),proposal_analysis=None,previous_response=previous,locale='nl')
    answer=_minimal_read_answer(message=QUESTION,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    assert answer.status in {'completed','clarification_required'},answer
    assert 'van 50' in answer.text and 'naar 25' in answer.text
    assert '90–100' not in answer.text and 'niet vervuld' not in answer.text


def test_score_root_asset_must_agree_with_score_data():
    current=comparison_rows();next(r for r in current if r['scope']=='read_asset_scores')['asset']='BTC'
    assert comparison(current) is None


@pytest.mark.parametrize('question',[
    'Is de situatie veranderd voor setup 999? Lees alleen.',
    'Is de score veranderd voor mijn andere plan? Lees alleen.',
    'Is de score veranderd voor mijn strategie “Andere strategie”? Lees alleen.',
    'Is het laatste besluit van bot 999 veranderd? Lees alleen.',
    'Is de score veranderd voor setup Eigen plan, niet setup 9? Lees alleen.',
])
def test_other_requested_object_cannot_be_replaced_by_shared_source_plan(question):
    current=comparison_rows()
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Welk plan bedoel je?',
        response_id='draft',tool_trace=({'result':{'results':current}},),uses_previous_response=True,
        turn_contract={'targets':[]}),proposal_analysis=None,previous_response=prior_response(),locale='nl')
    answer=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    assert 'van 50' not in answer.text and '90–100' not in answer.text
    assert 'Eigen plan' not in answer.text and 'Wacht met bijkopen' not in answer.text


@pytest.mark.parametrize('question',[
    'Is de situatie veranderd voor setup 9? Lees alleen.',
    'Is de score veranderd voor setup “Eigen plan”? Lees alleen.',
    'Is de score veranderd voor mijn strategie “Eigen strategie”? Lees alleen.',
    'Is de score veranderd voor strategie 11? Lees alleen.',
])
@pytest.mark.parametrize('resolved',[False,True])
def test_matching_explicit_object_requires_the_current_resolved_target(question,resolved):
    current=comparison_rows()
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Welk plan bedoel je?',
        response_id='draft',tool_trace=({'result':{'results':current}},),uses_previous_response=True,
        turn_contract={'targets':[{'setup_id':9}]} if resolved else {'targets':[]}),
        proposal_analysis=None,previous_response=prior_response(),locale='nl')
    answer=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    if resolved:
        assert answer.status=='completed',answer
        assert 'van 50' in answer.text and 'naar 25' in answer.text
    else:
        assert 'van 50' not in answer.text and '90–100' not in answer.text


def test_conflicting_current_target_cannot_be_replaced_by_prior_plan():
    assert verified_score_read_comparison(question=QUESTION,current=tuple(comparison_rows()),previous=prior_response(),
        uses_previous_response=True,owner_user_id=7,conversation_id='conv-7',turn_contract={'targets':[{'setup_id':999}]}) is None


@pytest.mark.parametrize('question',[
    'Is de score veranderd voor mijn plan AnderPlan? Lees alleen.',
    'Is mijn stop-loss veranderd?', 'Zijn de kosten veranderd?',
    'Is de score veranderd en wat betekent dat voor mijn stop-loss?',
    'Is de score veranderd en wat is mijn positieomvang nu?',
    'Is de situatie veranderd voor mijn plan en hoeveel kas heb ik?',
])
def test_score_comparison_does_not_replace_other_requested_fields_or_unresolved_names(question):
    assert comparison(question=question) is None


@pytest.mark.parametrize('question',[
    'Is de score morgen anders voor mijn plan?',
    'Verandert die score als de beurs weer open is?',
    'Is de score volgende week anders?',
])
def test_current_read_comparison_cannot_answer_a_future_score_request(question):
    assert comparison(question=question) is None


@pytest.mark.parametrize('question',[
    'Is de score veranderd voor setup “Eigen plan” in vergelijking met “AnderPlan”? Lees alleen.',
    'Is de score veranderd voor setup 9 in vergelijking met AnderPlan? Lees alleen.',
    'Is de score veranderd voor mijn plan in vergelijking met AnderPlan? Lees alleen.',
    'Is de score veranderd voor mijn plan? Niet voor setup 9. Lees alleen.',
    'Is de score veranderd voor setup Eigen plan maar niet voor setup 9? Lees alleen.',
    'Is de score veranderd voor setup 9 en AnderPlan? Lees alleen.',
    'Is de score veranderd voor setup “Eigen plan” en “AnderPlan”? Lees alleen.',
    'Is de score veranderd voor mijn plan en mijn strategie? Lees alleen.',
])
def test_a_resolved_partial_target_cannot_mask_composite_or_excluded_selection(question):
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Welk plan bedoel je?',
        response_id='draft',tool_trace=({'result':{'results':comparison_rows()}},),uses_previous_response=True,
        turn_contract={'targets':[{'setup_id':9}]}),proposal_analysis=None,previous_response=prior_response(),locale='nl')
    answer=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    assert 'van 50' not in answer.text and '90–100' not in answer.text
    assert 'Eigen plan' not in answer.text and 'Wacht met bijkopen' not in answer.text


@pytest.mark.parametrize('question',[
    'Is de score veranderd voor mijn plan en AnderPlan? Lees alleen.',
    'Is de score veranderd voor mijn plan versus AnderPlan? Lees alleen.',
    'Is de score veranderd voor mijn plan? Niet dat. Lees alleen.',
])
def test_generic_parent_reference_also_requires_complete_single_selection(question):
    assert comparison(question=question) is None


@pytest.mark.parametrize('question',[
    'Is de score veranderd voor setup 9, die ik uitsluit? Lees alleen.',
    'Is de score veranderd voor setup 9 naast AnderPlan? Lees alleen.',
    'Is de score veranderd voor AnderPlan naast setup 9? Lees alleen.',
    'Is de score veranderd voor mijn plan met uitzondering van Eigen plan? Lees alleen.',
])
def test_affirmative_whole_request_proof_refuses_unconsumed_selection_relation(question):
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Welk plan bedoel je?',
        response_id='draft',tool_trace=({'result':{'results':comparison_rows()}},),uses_previous_response=True,
        turn_contract={'targets':[{'setup_id':9}]}),proposal_analysis=None,previous_response=prior_response(),locale='nl')
    answer=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam',
        owner_user_id=7,conversation_id='conv-7')
    assert 'van 50' not in answer.text and '90–100' not in answer.text
    assert 'Eigen plan' not in answer.text and 'Wacht met bijkopen' not in answer.text


@pytest.mark.parametrize('question',[
    'Is de score veranderd voor mijn plan? Lees alleen.',
    'Voor mijn plan: is de score veranderd? Lees alleen.',
    'Is de SOL/EUR-score veranderd voor mijn plan? Lees alleen.',
    'En nu, is de situatie veranderd voor mijn plan?',
])
def test_affirmative_complete_single_subject_request_keeps_known_followups(question):
    assert comparison(question=question)


def test_user_text_cannot_supply_internal_reference_placeholders():
    assert comparison(question='Is de score veranderd voor __target__?') is None
