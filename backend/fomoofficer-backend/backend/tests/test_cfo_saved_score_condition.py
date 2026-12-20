"""Saved score intervals cannot become minimum-only sufficient advice."""
from copy import deepcopy
import pytest
from backend.tests.test_cfo_coach_fact_boundaries import evidence
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_run_service import _minimal_read_answer


def range_rows(asset='AAPL', quote='USD', market=None, low=61, high=75, score=36.7):
    rows=[deepcopy(row) for row in evidence() if row['scope'] in {
        'read_active_setup','read_linked_strategy','read_asset_scores'}]
    for item in rows:
        item['asset']=asset
        data=item['data'];data.update(symbol=asset,pair=f'{asset}/{quote}',
            quote_currency=quote,market_id=market)
        if item['scope']=='read_active_setup':
            data.update(min_benchmark_score=low,max_benchmark_score=high)
        if item['scope']=='read_asset_scores':
            data.update(benchmark_score=score,as_of='2026-12-19',
                oldest_indicator_source_observed_at='2026-12-17T23:59:59+00:00')
    rows.append(dict(scope='read_active_asset',status='completed',asset=asset,data=dict(
        symbol=asset,pair=f'{asset}/{quote}' if market else None,quote_currency=quote,market_id=market,
        asset_class='crypto' if market else ('etf' if asset=='SPY' else 'stock'))))
    return rows


def answer_for(text, rows, question='En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.'):
    asset=rows[0]['data']['symbol']
    contract={'question':question,'targets':[{'setup_id':9,'name':'Eigen plan','evidence':{'symbol':asset}}],
        'coach_evidence_plan':{'topics':['setup','score'],'personal_plan_advice':True}}
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text=text,
        response_id='draft',tool_trace=({'result':{'results':rows}},),uses_previous_response=False,
        turn_contract=contract),proposal_analysis=None,locale='nl')
    return _minimal_read_answer(message=question,prepared=prepared,
        user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='conv-7')


@pytest.mark.parametrize('asset,quote,market',[('AAPL','USD',None),('SOL','EUR',1),('SPY','USD',None)])
def test_reopening_followup_cannot_turn_saved_upper_bound_into_no_upper_limit(asset,quote,market):
    draft=(f'Je opgeslagen koopzone voor {asset}/{quote} vereist een benchmarkscore van 61–75. '
        'De laatst beschikbare score is 36,7, dus onder die zone. '
        f'Controleer na de opening opnieuw de {asset}/{quote}-score: '
        'pas bij 61 of hoger valt die binnen je opgeslagen zone. '
        'Dit gaat over je opgeslagen setup Eigen plan.')
    result=answer_for(draft,range_rows(asset,quote,market))
    assert result.status=='completed', result
    assert '61 of hoger valt die binnen' not in result.text
    assert '61–75' in result.text and '36,7' in result.text
    assert 'volgende' in result.text.lower()

from decimal import Decimal
from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_claim_gap, saved_score_condition_question


@pytest.mark.parametrize('claim',[
    'Je score valt vanaf 61 binnen je opgeslagen koopzone.',
    'Vanaf score 61 valt die binnen je opgeslagen scorezone.',
    'Bij een score van minstens 61 voldoet de scorevoorwaarde.',
    'At a score of 61 or higher it is inside your saved range.',
    'Ab Score 61 ist die Bedingung erfüllt.',
    'De gelezen score 76 ligt binnen je opgeslagen scorezone 61–75.',
    'De gelezen score 36,7 ligt binnen je opgeslagen scorezone 61–75.',
    'Bij een score van 76 ligt die binnen je opgeslagen koopzone.',
    'De score is boven 61 voldoende.',
    'De score is onder 75 voldoende.',
    'Je zone is 61–75, maar bij 61 of hoger valt je score binnen de zone.',
    'Je score valt binnen je zone 61–75. De score is vanaf 61 genoeg.',
])
def test_unsupported_sufficient_score_conditions_are_not_saved_interval_proof(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7'))


@pytest.mark.parametrize('claim',[
    'Je score valt binnen je opgeslagen koopzone bij een score van 61–75.',
    'Als de score tussen 61 en 75 ligt, is de scorevoorwaarde vervuld.',
    'De score is minstens 61 en maximaal 75, dan valt die binnen je zone.',
    'Controleer bij de volgende meting of de score minstens 61 bereikt.',
    'Controleer of de score binnen 61–75 valt, samen met de andere voorwaarden.',
    'De gelezen score 36,7 ligt niet binnen je opgeslagen scorezone 61–75.',
    'Bij score 61 valt de score binnen je opgeslagen zone.',
    'Bij score 75 valt de score binnen je opgeslagen zone.',
])
def test_full_saved_interval_and_necessary_checks_remain_distinct(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7')) is None


@pytest.mark.parametrize('score',[Decimal(61),Decimal(75)])
def test_inclusive_saved_endpoints_are_valid(score):
    assert saved_score_condition_claim_gap(f'De gelezen score {score} ligt binnen je opgeslagen scorezone 61–75.',lower=Decimal(61),upper=Decimal(75),current_score=score) is None


@pytest.mark.parametrize('score',[Decimal('60.999'),Decimal('75.001')])
def test_values_just_outside_either_endpoint_are_not_inside(score):
    assert saved_score_condition_claim_gap(f'De gelezen score {score} ligt binnen je opgeslagen scorezone 61–75.',lower=Decimal(61),upper=Decimal(75),current_score=score)


def test_score_domain_and_one_sided_conditions_do_not_invent_another_bound():
    assert saved_score_condition_claim_gap('Vanaf score 90 valt die binnen je scorezone.',lower=Decimal(90),upper=Decimal(100)) is None
    assert saved_score_condition_claim_gap('Vanaf score 61 valt die binnen je scorezone.',lower=Decimal(61),upper=None) is None
    assert saved_score_condition_claim_gap('Bij een score van maximaal 75 valt die binnen je scorezone.',lower=None,upper=Decimal(75)) is None
    assert saved_score_condition_claim_gap('Bij een score van maximaal 75 valt die binnen je scorezone.',lower=Decimal(61),upper=Decimal(75))
    assert saved_score_condition_claim_gap('Vanaf score 61 valt die binnen je scorezone.',lower=None,upper=None,no_filter=True)


@pytest.mark.parametrize('question',[
    'Is de score vanaf 61 genoeg voor setup 999? Lees alleen.',
    'Is de score vanaf 61 genoeg voor mijn strategie “Andere strategie”? Lees alleen.',
    'Is de score vanaf 61 genoeg voor mijn andere plan? Lees alleen.',
])
def test_interval_recovery_does_not_authorize_an_unrequested_plan(question):
    result=answer_for('Bij score 61 of hoger valt je score binnen de opgeslagen zone van Eigen plan.',range_rows(),question)
    assert result.status=='clarification_required',result
    assert 'Wacht met bijkopen' not in result.text


def test_amount_curve_configuration_does_not_waive_wrong_setup_condition():
    rows=range_rows();next(r['data'] for r in rows if r['scope']=='read_linked_strategy')['dca_amount_mode']='score_bands'
    result=answer_for('Bij score 61 of hoger valt je score binnen de opgeslagen zone van Eigen plan.',rows)
    assert '61 of hoger valt' not in result.text


def test_verified_quoted_setup_name_is_data_but_not_a_claim_waiver():
    from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_answer_gap
    rows=range_rows();setup=next(r['data'] for r in rows if r['scope']=='read_active_setup')
    setup['name']='Vanaf score 61 valt die binnen je opgeslagen scorezone'
    quoted='Je opgeslagen setup heet ‘'+setup['name']+'’.'
    assert saved_score_condition_answer_gap(question='Wat is de naam?',answer=quoted,evidence=tuple(rows)) is None
    assert saved_score_condition_answer_gap(question='Wat betekent mijn score?',answer=quoted+' Bij score 61 of hoger valt die binnen je zone.',evidence=tuple(rows))


@pytest.mark.parametrize('claim',[
    'Vanaf score 101 valt die binnen je scorezone.',
    'Vanaf eenenzestig valt je score binnen de opgeslagen scorezone.',
])
def test_unparsed_sufficient_predicate_does_not_become_interval_proof(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7'))


def test_generic_request_to_verify_fit_does_not_assert_that_it_already_fits():
    assert saved_score_condition_claim_gap('Controleer bij de volgende scoremeting of de score aan je opgeslagen grens voldoet.',lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7')) is None


@pytest.mark.parametrize('claim',[
    'De gelezen score voldoet niet aan de opgeslagen scorezone.',
    'The current score does not meet the saved condition.',
])
def test_negative_current_fit_is_not_a_positive_eligibility_assertion(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7')) is None


def test_saved_interval_remains_known_when_current_score_is_unavailable():
    from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_answer_gap
    rows=range_rows();score=next(r['data'] for r in rows if r['scope']=='read_asset_scores')
    score.update(benchmark_score=None,source_status='unavailable')
    assert saved_score_condition_answer_gap(question='Wat betekent mijn koopzone?',answer='Vanaf score 61 valt die binnen mijn scorezone.',evidence=tuple(rows))
    assert saved_score_condition_answer_gap(question='Wat betekent mijn koopzone?',answer='De huidige score voldoet aan de opgeslagen scorezone.',evidence=tuple(rows))


@pytest.mark.parametrize('change',['other_setup','conflicting_band'])
def test_ambiguous_current_parent_cannot_supply_a_recovery_band(change):
    rows=range_rows();other=deepcopy(next(r for r in rows if r['scope']=='read_active_setup'))
    if change=='other_setup':other['data'].update(setup_id=999,name='Ander plan')
    else:other['data']['max_benchmark_score']=85
    rows.append(other)
    result=answer_for('Bij score 61 of hoger valt je score binnen de opgeslagen zone van Eigen plan.',rows)
    assert result.status=='clarification_required',result
    assert 'Wacht met bijkopen' not in result.text


@pytest.mark.parametrize('low,high,score,expected',[(61,None,50,'minstens 61'),(None,40,50,'hoogstens 40')])
def test_existing_source_renderer_preserves_one_sided_saved_conditions(low,high,score,expected):
    from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback
    rows=range_rows(low=low,high=high,score=score)
    text=render_coach_source_fallback(asset='AAPL',topics=('setup','score'),evidence=tuple(rows),question='Wat betekent mijn opgeslagen plan?',user_time_zone='Europe/Amsterdam')
    assert expected in text and '50' in text
    assert 'scorevoorwaarde is niet vervuld' in text
    assert '61–100' not in text and '0–40' not in text



def test_previous_verified_band_can_reject_bad_math_but_not_supply_current_advice():
    rows=range_rows();question='Voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.'
    draft='Bij score 61 of hoger valt je score binnen de opgeslagen zone van Eigen plan.'
    previous=dict(owner_user_id=7,conversation_id='conv-7',terminal_status='completed',
        answer='Eigen plan heeft scoreband 61–75.',tool_trace=[{'result':{'results':rows}}],
        turn_contract={'targets':[{'setup_id':9,'name':'Eigen plan','evidence':{'symbol':'AAPL'}}]})
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text=draft,
        response_id='draft',tool_trace=(),uses_previous_response=True,turn_contract={'targets':[]}),
        proposal_analysis=None,previous_response=previous,locale='nl')
    result=_minimal_read_answer(message=question,prepared=prepared,owner_user_id=7,conversation_id='conv-7')
    assert result.status=='clarification_required',result
    assert '61 of hoger valt' not in result.text
    assert 'Wacht met bijkopen' not in result.text


@pytest.mark.parametrize('claim',[
    'Je profiel past bij een plan op 4H.',
    'Je inleg van €10 is genoeg voor je budget.',
    'Je portefeuille met €240 kas voldoet aan je eigen cashdoel.',
])
def test_other_personal_numeric_facts_do_not_become_score_conditions(claim):
    text='De benchmarkscore is 50, onder je band 90–100. '+claim
    assert saved_score_condition_claim_gap(text,lower=Decimal(90),upper=Decimal(100),current_score=Decimal(50)) is None


@pytest.mark.parametrize('question',[
    'Is de score vanaf 61 genoeg voor setup 9? Lees alleen.',
    'Is de score vanaf 61 genoeg voor mijn setup “Eigen plan”? Lees alleen.',
    'Als de score later 76 is, past die dan nog bij mijn opgeslagen koopzone? Lees alleen.',
])
def test_condition_scope_proof_keeps_matching_explicit_and_hypothetical_subjects(question):
    from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_recovery_subject_matches
    contract={'targets':[{'setup_id':9,'name':'Eigen plan'}]}
    assert saved_score_condition_recovery_subject_matches(question,contract,tuple(range_rows()))


@pytest.mark.parametrize('question',[
    'Is de score vanaf 61 genoeg voor mijn plan naast AnderPlan? Lees alleen.',
    'Is de score vanaf 61 genoeg voor mijn plan? Ik bedoel niet de geselecteerde. Lees alleen.',
    'Is de score vanaf 61 genoeg voor setup 9, die ik uitsluit? Lees alleen.',
    'Is de score vanaf 61 genoeg voor __target__? Lees alleen.',
    'Is de SOL/USDT-score vanaf 61 genoeg voor mijn plan? Lees alleen.',
])
def test_extra_excluded_and_unknown_condition_subjects_cannot_gain_typed_advice(question):
    result=answer_for('Bij score 61 of hoger valt je score binnen de opgeslagen zone van Eigen plan.',range_rows(),question)
    assert result.status=='clarification_required',result
    assert 'Wacht met bijkopen' not in result.text


@pytest.mark.parametrize('claim',[
    'Een score boven 100 valt binnen je opgeslagen scorezone.',
    'Een score onder 0 valt binnen je opgeslagen scorezone.',
    'Een score boven 61 en maximaal 61 is voldoende.',
])
def test_empty_strict_intervals_are_not_eligible_score_conditions(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(0),upper=Decimal(100))


def coherent_draft(claim,asset='AAPL',quote='USD',score='36,7'):
    return (f'Voor je opgeslagen plan Eigen plan ({asset}/{quote}) is de laatst beschikbare '
        f'benchmarkscore {score}. De opgeslagen scoreband is 61–75. '+claim+
        ' Controleer bij de volgende scoremeting de volledige band 61–75.')


@pytest.mark.parametrize('claim',[
    'De score is minstens 61 of maximaal 75, dan valt die binnen je zone.',
    'De gelezen score voldoet aan de opgeslagen scorezone 61–75.',
    'Vanaf 61 is mijn score geschikt voor mijn plan.',
    'Pas bij 61 is de score goed voor mijn koopzone.',
    'Je kunt kopen zodra de score 61 bereikt.',
    'Zodra de score 61 haalt, mag je volgens dit plan kopen.',
    'Bij score 76 mag je kopen, want de ondergrens 61 is gehaald.',
])
@pytest.mark.parametrize('asset,quote,market',[('AAPL','USD',None),('SOL','EUR',1),('SPY','USD',None)])
def test_independent_source_review_failures_do_not_survive_complete_answer(claim,asset,quote,market):
    draft=coherent_draft(claim,asset,quote)
    result=answer_for(draft,range_rows(asset,quote,market))
    assert result.status=='completed',result
    assert claim not in result.text
    assert '61–75' in result.text and '36,7' in result.text


@pytest.mark.parametrize('score,claim,expected_gap',[
    (70,'Bij score 70 voldoet mijn score niet aan de opgeslagen koopzone.',True),
    (76,'Bij score 76 voldoet mijn score niet aan de opgeslagen koopzone.',False),
    (70,'Bij score 61 of hoger, valt die binnen je opgeslagen scorezone.',True),
    (70,'Elke score vanaf 61, die is voldoende.',True),
    (Decimal('36.7'),'Bij score 61 tot 75, valt die binnen je opgeslagen scorezone.',False),
    (70,'Bij score 61 tot 75, valt die binnen je opgeslagen scorezone.',False),
    (Decimal('36.7'),'De score moet minstens 61 zijn om te voldoen aan mijn scorevoorwaarde.',False),
])
def test_reviewed_polarity_antecedents_and_necessary_conditions(score,claim,expected_gap):
    gap=saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal(str(score)))
    assert bool(gap)==expected_gap,(claim,gap)


@pytest.mark.parametrize('claim',[
    'De score voldoet aan de scorevoorwaarde.',
    'De score is voldoende om te kopen.',
])
def test_disabled_score_filter_cannot_become_even_a_nonnumeric_fit(claim):
    assert saved_score_condition_claim_gap(claim,lower=None,upper=None,current_score=Decimal('36.7'),no_filter=True)


def test_foreign_strategy_alias_never_establishes_current_score_condition_subject():
    from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_recovery_subject_matches
    rows=range_rows();row=next(r['data'] for r in rows if r['scope']=='read_linked_strategy')
    row.update(strategy_id=999,symbol='SOL',pair='SOL/EUR',quote_currency='EUR',market_id=1)
    question='Is de score vanaf 61 genoeg voor strategie 999? Lees alleen.'
    assert not saved_score_condition_recovery_subject_matches(question,{'targets':[{'setup_id':9,'name':'Eigen plan'}]},tuple(rows))
    result=answer_for(coherent_draft('Bij score 61 of hoger valt je score binnen de opgeslagen zone.'),rows,question)
    assert result.status=='clarification_required',result


@pytest.mark.parametrize('claim',[
    'De gelezen score 50 ligt onder 90.',
    'De huidige benchmarkscore is minder dan 90.',
])
def test_factual_current_measurement_is_not_an_open_ended_buy_rule(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(90),upper=Decimal(100),current_score=Decimal(50)) is None


def test_factual_current_measurement_still_requires_truth():
    assert saved_score_condition_claim_gap('De huidige score is minstens 61.',lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7'))
    assert saved_score_condition_claim_gap('De gelezen score ligt tussen 61 en 75.',lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7'))


@pytest.mark.parametrize('claim',['De score voldoet aan de scorevoorwaarde.','De score is voldoende om te kopen.'])
def test_disabled_filter_controller_explains_actual_plan_instead_of_fit(claim):
    rows=range_rows(low=None,high=None)
    setup=next(r['data'] for r in rows if r['scope']=='read_active_setup')
    setup['saved_market_condition']={'kind':'none','effect':'no_score_filter'}
    result=answer_for('De gelezen benchmarkscore is 36,7. '+claim+' Dit gaat over Eigen plan.',rows)
    assert result.status=='completed',result
    assert 'geen opgeslagen scorefilter' in result.text
    assert claim not in result.text
    assert 'scorevoorwaarde is wel vervuld' not in result.text


@pytest.mark.parametrize('claim',[
    'De score moet minstens 61 zijn, daardoor is instappen verantwoord.',
    'Vanaf score 61 voldoet die en maximaal 75 voldoet die aan mijn scorezone.',
])
def test_necessary_or_conjunctive_words_cannot_hide_independent_sufficiency(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal(70))


@pytest.mark.parametrize('draft',[
    'Je score is adequaat voor je opgeslagen plan. Dit gaat over Eigen plan.',
    'Alles ziet er voor deze scorevoorwaarde goed uit. Dit gaat over Eigen plan.',
])
def test_verified_condition_request_projects_facts_without_relying_on_model_fit_vocabulary(draft):
    result=answer_for(draft,range_rows())
    assert result.status=='completed',result
    assert result.reason=='saved_score_condition_projected'
    assert '61–75' in result.text and '36,7' in result.text
    assert 'scorevoorwaarde is niet vervuld' in result.text
    assert draft not in result.text


def test_same_condition_projection_works_without_a_coach_phrase_classifier():
    rows=range_rows();question='Voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.'
    prepared=FinnResponsesFrontDoorResult(response=FinnResponsesResult(text='Dit lijkt geschikt.',
        response_id='draft',tool_trace=({'result':{'results':rows}},),uses_previous_response=False,
        turn_contract={'question':question,'targets':[{'setup_id':9,'name':'Eigen plan','evidence':{'symbol':'AAPL'}}]}),proposal_analysis=None,locale='nl')
    result=_minimal_read_answer(message=question,prepared=prepared,owner_user_id=7,conversation_id='conv-7')
    assert result.status=='completed' and result.reason=='saved_score_condition_projected'
    assert '61–75' in result.text and '36,7' in result.text


@pytest.mark.parametrize('claim',[
 'Bij score 61–75 valt die niet binnen je opgeslagen scorezone.',
 'Als de score tussen 61 en 75 ligt, voldoet die niet aan je scorevoorwaarde.',
 'Als de score tussen 61 en 75 ligt, voldoet hij aan de koopzone en de huidige score voldoet ook.',
])
@pytest.mark.parametrize('asset,quote,market',[('AAPL','USD',None),('SOL','EUR',1),('SPY','USD',None)])
def test_ordinary_plan_answer_does_not_deliver_reviewed_contradiction(claim,asset,quote,market):
 draft=(f'Voor je opgeslagen plan Eigen plan ({asset}/{quote}) is de laatst beschikbare '
        'benchmarkscore 36,7; die ligt onder je opgeslagen ondergrens van 61. '+claim+
        ' Controleer bij de volgende scoremeting of de score onder de ondergrens van 61 '
        'blijft en bekijk de volledige band 61–75.')
 result=answer_for(draft,range_rows(asset,quote,market),'Leg mijn opgeslagen plan uit. Lees alleen.')
 assert claim not in result.text

@pytest.mark.parametrize('a,b,gap',[(61,75,True),(55,61,True),(75,80,True),(55,60,False),(76,80,False)])
def test_negative_range_requires_disjoint_inclusive_interval(a,b,gap):
 result=saved_score_condition_claim_gap(f'Bij score {a}–{b} valt die niet binnen je opgeslagen scorezone.',lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7'))
 assert bool(result)==gap


@pytest.mark.parametrize('point,expected_gap',[(70,True),(76,False)])
@pytest.mark.parametrize('predicate',['valt buiten de opgeslagen scorezone','is niet geschikt voor mijn plan'])
def test_score_fit_and_polarity_use_the_same_predicate(point,expected_gap,predicate):
    gap=saved_score_condition_claim_gap(f'Een score van {point} {predicate}.',lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7'))
    assert bool(gap)==expected_gap


def test_unfulfilled_hypothetical_cannot_be_called_fulfilled():
    assert saved_score_condition_claim_gap('Als de score 76 is, dan is de scorevoorwaarde vervuld.',lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7'))


@pytest.mark.parametrize('claim',[
    'Ik zou de positie laten zoals die is en eerst bij de volgende controle nagaan of de benchmark binnen 90–100 valt.',
    'Volgende stap: controleer vóór een nieuwe beslissing of de SOL/EUR-score nog steeds onder 90 ligt.',
    'Praktische volgende stap: controleer bij de volgende beoordeling of de SOL/EUR-benchmark minstens 90 is en of de bot nog gepauzeerd staat.',
    'De onderliggende scorebronnen zijn van 19 december 2026, vanaf 22:01 CET.',
    'De scorevoorwaarde voldoet dus niet.',
])
def test_provider_observational_checks_and_source_clocks_are_not_entry_assertions(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(90),upper=Decimal(100),current_score=Decimal(50)) is None


@pytest.mark.parametrize('claim',[
    'Bij score 61 of hoger mag je kopen, controleer of de score binnen 61–75 valt.',
    'Controleer of de score minstens 61 of maximaal 75 is, dan mag je kopen.',
    'Controleer of de score minstens 61 is, daarmee voldoet je score aan de koopzone.',
])
def test_check_request_does_not_waive_separate_entry_assertion(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal('36.7'))


@pytest.mark.parametrize('point',[61,70,75])
@pytest.mark.parametrize('asset,quote,market',[('AAPL','USD',None),('SOL','EUR',1),('SPY','USD',None)])
def test_point_condition_cannot_authorize_separate_current_assertion(point,asset,quote,market):
 claim=f'Als de score {point} is, voldoet hij aan de koopzone en de huidige score voldoet ook.'
 draft=(f'Voor je opgeslagen plan Eigen plan ({asset}/{quote}) is de laatst beschikbare '
        'benchmarkscore 36,7; die ligt onder je opgeslagen ondergrens van 61. '+claim+
        ' Controleer bij de volgende scoremeting of de score onder de ondergrens van 61 '
        'blijft en bekijk de volledige band 61–75.')
 r=answer_for(draft,range_rows(asset,quote,market),'Leg mijn opgeslagen plan uit. Lees alleen.')
 assert claim not in r.text

@pytest.mark.parametrize('claim',[
 'Controleer of de score minstens 61 is.',
 'Controleer of de score 61 is.',
 'Controleer bij de volgende meting of de score binnen 61–75 valt.',
])
def test_no_filter_numeric_check_never_becomes_a_plan_condition(claim):
 assert saved_score_condition_claim_gap(claim,lower=None,upper=None,current_score=Decimal('36.7'),no_filter=True)


@pytest.mark.parametrize('asset,quote,market',[('AAPL','USD',None),('SOL','EUR',1),('SPY','USD',None)])
@pytest.mark.parametrize('point,relation',[(0,'buiten'),(61,'binnen'),(70,'binnen'),(75,'binnen'),(76,'buiten'),(100,'buiten')])
def test_proven_hypothetical_is_projected_separately_from_current_score(asset,quote,market,point,relation):
    question=f'Als de score later {point} is, past die dan nog bij mijn opgeslagen koopzone? Lees alleen.'
    result=answer_for('Ja, dat past.',range_rows(asset,quote,market),question)
    assert result.status=='completed',result
    assert result.reason=='saved_score_condition_projected',result
    assert f'hypothetische score van {point}' in result.text
    assert f'valt die {relation} je opgeslagen scorezone' in result.text
    assert 'geen nieuwe meting' in result.text and '36,7' in result.text and '61–75' in result.text


@pytest.mark.parametrize('asset,quote,market',[('AAPL','USD',None),('SOL','EUR',1),('SPY','USD',None)])
def test_score_meaning_request_uses_same_current_source_projection(asset,quote,market):
    question=f'Wat betekent de benchmark voor mijn opgeslagen {asset}/{quote}-plan en mijn volgende controle? Lees alleen.'
    result=answer_for('Dit lijkt goed.',range_rows(asset,quote,market),question)
    assert result.status=='completed' and result.reason=='saved_score_condition_projected',result
    assert '61–75' in result.text and '36,7' in result.text


@pytest.mark.parametrize('suffix',[
    ' en mijn SOL/EUR-plan', ' en koop nu', ' maar niet mijn AAPL/USD-plan',
    ' en strategie 999', ' en vergelijk mijn portfolio',
])
def test_meaning_projection_does_not_absorb_extra_subject_or_action(suffix):
    from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_question
    q='Wat betekent de benchmark voor mijn opgeslagen AAPL/USD-plan'+suffix+'? Lees alleen.'
    assert saved_score_condition_question(q,{'targets':[{'setup_id':9,'name':'Eigen plan'}]},tuple(range_rows())) is None


@pytest.mark.parametrize('point,relation',[(70,'binnen'),(76,'buiten')])
def test_explicit_pair_hypothetical_keeps_measurement_guard_and_scenario_separate(point,relation):
    question=f'Als de AAPL/USD-score later {point} is, past die dan nog bij mijn opgeslagen koopzone? Lees alleen.'
    result=answer_for('Ja, dat past.',range_rows(),question)
    assert result.status=='completed' and result.reason=='saved_score_condition_projected',result
    assert f'hypothetische score van {point}' in result.text
    assert f'valt die {relation}' in result.text and '36,7' in result.text


def test_hypothetical_provenance_never_waives_a_later_measured_wrong_score():
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    rows=tuple(range_rows())
    scenario='Bij een hypothetische score van 76 valt die buiten je opgeslagen scorezone.'
    question='Als de AAPL/USD-score later 76 is, past die dan bij mijn opgeslagen plan?'
    assert requested_score_pair_supported(scenario,rows,question=question)
    assert not requested_score_pair_supported(scenario+' De huidige AAPL/USD-benchmarkscore is 76.',rows,question=question)
    assert not requested_score_pair_supported('De huidige AAPL/USD-score is 76, hypothetisch gesproken.',rows,question=question)


@pytest.mark.parametrize('low,high,condition',[(61,None,'minstens 61'),(None,40,'hoogstens 40')])
def test_explicit_pair_one_sided_projection_does_not_mislabel_limit_as_measurement(low,high,condition):
    question='Wat betekent de benchmark voor mijn opgeslagen SOL/EUR-plan en mijn volgende controle? Lees alleen.'
    result=answer_for('Dit lijkt goed.',range_rows('SOL','EUR',1,low=low,high=high),question)
    assert result.status=='completed' and result.reason=='saved_score_condition_projected',result
    assert condition in result.text and '36,7' in result.text


def test_check_limit_does_not_waive_a_measured_score_elsewhere():
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    rows=tuple(range_rows())
    check='Volgende controle: toets bij de volgende beoordeling opnieuw of de AAPL/USD-benchmark minstens 61 is.'
    assert requested_score_pair_supported(check,rows,question='Wat betekent mijn AAPL/USD-plan?')
    assert not requested_score_pair_supported(check+' De huidige AAPL/USD-benchmark is 61.',rows,question='Wat betekent mijn AAPL/USD-plan?')


@pytest.mark.parametrize('point',[60,70,76])
@pytest.mark.parametrize('asset,quote,market',[('AAPL','USD',None),('SOL','EUR',1),('SPY','USD',None)])
def test_admitted_numeric_point_preserves_question_referent(point,asset,quote,market):
 rows=range_rows(asset,quote,market,score=70)
 q=f'Is de {asset}/{quote}-score {point} genoeg voor mijn opgeslagen plan? Lees alleen.'
 proof=saved_score_condition_question(q,{'targets':[{'setup_id':9,'name':'Eigen plan'}]},tuple(rows))
 assert proof.hypothetical_score==Decimal(point)
 r=answer_for('Draft',rows,q)
 assert r.status=='completed' and f'hypothetische score van {point}' in r.text

@pytest.mark.parametrize('operator',['vanaf','minstens','bij'])
def test_numeric_sufficient_interval_is_not_a_current_score_question(operator):
 rows=range_rows(score=70)
 q=f'Is de score {operator} 61 of hoger genoeg voor mijn opgeslagen plan? Lees alleen.'
 proof=saved_score_condition_question(q,{'targets':[{'setup_id':9,'name':'Eigen plan'}]},tuple(rows))
 assert getattr(proof,'hypothetical_minimum',None)==Decimal(61)


@pytest.mark.parametrize('low,high,minimum,sufficient',[
    (61,75,61,False),(61,75,76,False),(61,None,61,True),
    (61,None,75,True),(61,None,60,False),(None,40,0,False),
])
def test_sufficient_minimum_question_evaluates_full_requested_interval(low,high,minimum,sufficient):
    question=f'Is de score vanaf {minimum} genoeg voor mijn opgeslagen plan? Lees alleen.'
    result=answer_for('Draft',range_rows(low=low,high=high,score=70),question)
    assert result.status=='completed' and result.reason=='saved_score_condition_projected',result
    quantifier='Elke' if sufficient else 'Niet elke'
    assert f'{quantifier} hypothetische score vanaf {minimum}' in result.text
    assert 'geen nieuwe meting' in result.text and '70' in result.text


@pytest.mark.parametrize('claim,gap',[
    ('Niet elke hypothetische score vanaf 61 valt binnen je opgeslagen scorezone.',False),
    ('Elke hypothetische score vanaf 61 valt binnen je opgeslagen scorezone.',True),
    ('Niet elke hypothetische score vanaf 70 valt binnen je opgeslagen scorezone.',False),
])
def test_negative_universal_is_not_all_values_outside_the_band(claim,gap):
    assert bool(saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal(70)))==gap


def test_minimum_scenario_cannot_waive_a_measured_score_elsewhere():
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    rows=tuple(range_rows())
    scenario='Niet elke hypothetische score vanaf 61 valt binnen je opgeslagen scorezone.'
    question='Is de AAPL/USD-score vanaf 61 genoeg voor mijn opgeslagen plan?'
    assert requested_score_pair_supported(scenario,rows,question=question)
    assert not requested_score_pair_supported(scenario+' De huidige AAPL/USD-score is 61.',rows,question=question)


def previous_plan_for_sufficiency():
 return dict(owner_user_id=7,terminal_status='completed',read_focus_is_immediate=True,
  verified_setup_subject=dict(owner_id=7,setup_id=9,name='Eigen plan'),
  turn_contract={'coach_evidence_plan':dict(topics=['setup','score'],personal_plan_advice=True,
   read_tools=['read_active_setup','read_linked_strategy','read_asset_scores'])})

@pytest.mark.parametrize('word',['genoeg','voldoende'])
@pytest.mark.parametrize('value',['61','61.5','61,5','vanaf 61','minstens 61','bij 61 of hoger'])
def test_score_sufficiency_followup_re_reads_verified_saved_plan(word,value):
 from backend.services.finn_v2_responses_front_door import _coaching_plan_for_question
 previous=previous_plan_for_sufficiency()
 q=f'Is de score {value} {word} voor mijn opgeslagen plan? Lees alleen.'
 plan=_coaching_plan_for_question(q,previous,named_asset_count=0,read_only=True,owner_id=7)
 assert plan and {'setup','score'}<=set(plan.topics)
 assert {'read_active_setup','read_linked_strategy','read_asset_scores'}<=set(plan.read_tools)
 assert _coaching_plan_for_question(q,previous,named_asset_count=0,read_only=False,owner_id=7) is None
 foreign=deepcopy(previous);foreign['verified_setup_subject']['owner_id']=8
 assert _coaching_plan_for_question(q,foreign,named_asset_count=0,read_only=True,owner_id=7) is None


@pytest.mark.parametrize('asset,pair',[('BTC','BTC/USDT'),('SOL','SOL/EUR'),('AAPL','AAPL/USD')])
@pytest.mark.parametrize('subject',['plan','koopzone','scorevoorwaarde'])
def test_first_score_sufficiency_question_requires_existing_plan_read_contract(asset,pair,subject):
    from backend.services.finn_v2_coach_evidence_plan import coach_evidence_plan
    message=f'Is de {pair}-score bij 61 voldoende voor mijn opgeslagen {subject}? Lees alleen.'
    plan=coach_evidence_plan(message,named_asset_count=1,read_only=True)
    assert plan and {'setup','score'}<=set(plan.topics)
    assert {'read_active_setup','read_asset_scores','read_linked_strategy'}<=set(plan.read_tools)
    assert coach_evidence_plan(message,named_asset_count=1,read_only=False) is None


@pytest.mark.parametrize('claim',[
    'Voeg geen handmatige extra koop toe zolang de benchmark onder 90 staat.',
    'Koop niet zolang de score onder 90 blijft.',
    'Wacht met een extra koop tot de benchmark binnen je opgeslagen band van 90–100 valt.',
    'Laat de bot gepauzeerd totdat de benchmark binnen je opgeslagen band valt.',
    'Dat past bij wachten tot de scorevoorwaarde van je plan is gehaald.',
    'Kijk of de benchmark binnen 90–100 valt; pas dan voldoet de score aan de opgeslagen voorwaarde.',
    'Controleer of de score minstens 90 en maximaal 100 is; pas dan voldoet de score aan de opgeslagen voorwaarde.',
    'Wacht met kopen tot de score binnen 90–100 valt; pas dan voldoet de score aan de opgeslagen voorwaarde.',
])
def test_future_readiness_and_prohibition_are_not_assertions_of_current_fit(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(90),upper=Decimal(100),current_score=Decimal(50)) is None


@pytest.mark.parametrize('claim,current_score',[
    ('Controleer of de score minstens 61 is; pas dan voldoet de score aan de opgeslagen voorwaarde.',70),
    ('Wacht met kopen tot de score minstens 61 is; pas dan voldoet de score aan de opgeslagen voorwaarde.',70),
    ('Wacht met kopen tot de score binnen 61–100 valt; pas dan voldoet de score aan de opgeslagen voorwaarde.',70),
    ('De opgeslagen scoreband is 61–75; pas dan voldoet de score aan de opgeslagen voorwaarde.',70),
    ('Controleer of de score binnen 61–75 valt; de kas is 240; pas dan voldoet de score aan de opgeslagen voorwaarde.',70),
    ('Koop niet zolang de score minstens 61 is.',70),
    ('Voeg geen extra koop toe zolang de score tussen 61 en 75 ligt.',70),
    ('Wacht met kopen tot de score minstens 61 is en koop dan altijd.',70),
    ('Wacht met een extra koop tot de benchmark binnen 61–75 valt en de huidige score voldoet ook.',36.7),
])
def test_future_advice_does_not_authorize_an_unproved_fit_or_exclude_a_valid_band(claim,current_score):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal(str(current_score)))

@pytest.mark.parametrize('lower,upper,wait_lower,wait_upper,gap',[
    (61,75,61,75,False),(61,75,61,100,False),(61,75,70,75,True),
    (10,40,10,40,False),(10,40,0,40,False),(10,40,10,30,True),
])
def test_wait_condition_is_necessary_rather_than_sufficient(lower,upper,wait_lower,wait_upper,gap):
    claim=f'Wacht met kopen tot de score binnen {wait_lower}–{wait_upper} valt.'
    assert bool(saved_score_condition_claim_gap(claim,lower=Decimal(lower),upper=Decimal(upper),current_score=Decimal(50)))==gap


@pytest.mark.parametrize('claim',[
    'Laat de bot gepauzeerd totdat de benchmark binnen je opgeslagen band valt.',
    'Dat past bij wachten tot de scorevoorwaarde van je plan is gehaald.',
    'Kijk of de score binnen 61–75 valt; pas dan voldoet de score aan de opgeslagen voorwaarde.',
])
def test_future_readiness_cannot_create_a_score_filter(claim):
    assert saved_score_condition_claim_gap(claim,lower=None,upper=None,current_score=Decimal(50),no_filter=True)



def test_a_true_current_fit_does_not_become_false_merely_because_advice_waits():
    claim='Wacht met een extra koop tot de benchmark binnen 61–75 valt en de huidige score voldoet ook.'
    assert saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal(70)) is None


@pytest.mark.parametrize('claim',[
    'Die score gebruikte bronnen vanaf 19 december 2026, 22:47 UTC.',
    'De scorebronnen zijn vanaf 2026-12-19 22:47 UTC beschikbaar.',
    'De scorebron liep van 18 december 2026 om 15:51 UTC tot 19 december 2026 om 21:51 UTC.',
])
def test_source_dates_are_not_numeric_entry_thresholds(claim):
    assert saved_score_condition_claim_gap(claim,lower=Decimal(90),upper=Decimal(100),current_score=Decimal(50)) is None


def test_a_date_never_waives_a_real_threshold_or_source_clock_check():
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    claim='Vanaf 19 december 2026 is elke score vanaf 61 voldoende voor je opgeslagen scorezone.'
    assert saved_score_condition_claim_gap(claim,lower=Decimal(61),upper=Decimal(75),current_score=Decimal(70))
    from backend.tests.test_cfo_score_temporality import time_only_score_read
    clock_rows=time_only_score_read('AAPL/USD',None)
    correct_clock='De laatst beschikbare AAPL/USD-score is 41,7; oudste indicatorbron 17 december 2026 om 00:00:54 UTC.'
    wrong_clock='De laatst beschikbare AAPL/USD-score is 41,7; oudste indicatorbron 19 december 2026 om 22:47 UTC.'
    assert current_source_moments_supported(correct_clock,clock_rows,question='Wat betekent mijn AAPL/USD-plan?')
    assert not current_source_moments_supported(wrong_clock,clock_rows,question='Wat betekent mijn AAPL/USD-plan?')


@pytest.mark.parametrize('verb',['controleer','toets','bekijk','kijk','nagaan','check','review'])
def test_shared_inspection_vocabulary_does_not_make_bounds_measured_scores(verb):
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    rows=tuple(range_rows())
    condition=f'{verb} of de AAPL/USD-score binnen 61–75 valt.'
    assert requested_score_pair_supported(condition,rows,question='Wat betekent mijn AAPL/USD-plan?')
    assert not requested_score_pair_supported(condition+' De huidige AAPL/USD-score is 61.',rows,question='Wat betekent mijn AAPL/USD-plan?')


@pytest.mark.parametrize('text',[
    'Controleer bij de volgende botcontrole eerst of de benchmark binnen 61–75 valt en of de bot nog gepauzeerd staat.',
    'Ik zou de positie laten staan en pas opnieuw beoordelen wanneer de benchmark binnen de opgeslagen band valt.',
    'Dat past bij wachten tot de score weer binnen de opgeslagen band valt en die controle bij de volgende botcyclus opnieuw doen.',
])
def test_complete_saved_band_observation_and_reassessment_are_not_current_fit_or_numeric_or(text):
    from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_claim_gap
    from decimal import Decimal
    assert saved_score_condition_claim_gap(text,lower=Decimal(61),upper=Decimal(75),current_score=Decimal(36)) is None
    assert saved_score_condition_claim_gap(text+' De huidige score voldoet nu aan je scorevoorwaarde.',lower=Decimal(61),upper=Decimal(75),current_score=Decimal(36)) is not None


@pytest.mark.parametrize('text',[
    'Voor je AAPL/USD-plan is de eerste controle of de benchmarkscore binnen de opgeslagen band 61–75 valt.',
    'De praktische volgende controle is of de benchmark bij een volgende beoordeling binnen 61–75 valt; controleer ook of de bot dan nog gepauzeerd staat.',
    'De volgende controle is of de benchmarkscore binnen 61–75 valt.',
])
def test_nominal_full_band_inspection_is_a_question_not_a_numeric_disjunction(text):
    from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_claim_gap
    from decimal import Decimal
    assert saved_score_condition_claim_gap(text,lower=Decimal(61),upper=Decimal(75),current_score=Decimal(36)) is None
    assert saved_score_condition_claim_gap(text+' De huidige score voldoet nu aan je scorevoorwaarde.',lower=Decimal(61),upper=Decimal(75),current_score=Decimal(36)) is not None
    assert saved_score_condition_claim_gap(text+' Vanaf 61 valt de score binnen je opgeslagen koopzone.',lower=Decimal(61),upper=Decimal(75),current_score=Decimal(36)) is not None
