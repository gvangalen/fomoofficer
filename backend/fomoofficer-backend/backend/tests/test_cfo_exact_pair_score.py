"""Regressions from the public 8c432 live QA exact-pair handoff."""
from copy import deepcopy
import pytest
from backend.tests.test_cfo_coach_fact_boundaries import evidence
from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback


def mixed_quote_evidence(asset='BTC',target='USDT',other='EUR'):
    rows=deepcopy(list(evidence()))
    for row in rows:
        if row.get('asset')=='SOL':row['asset']=asset
        data=row['data']
        if data.get('symbol')=='SOL':data['symbol']=asset
        if 'pair' in data:data['pair']=f'{asset}/{target}'
        if 'quote_currency' in data:data['quote_currency']=target
        if 'market_id' in data:data['market_id']=2
    score=next(row for row in rows if row['scope']=='read_asset_scores')
    score['data'].update(pair=f'{asset}/{other}',quote_currency=other,market_id=1,benchmark_score=36.7)
    return tuple(rows)


@pytest.mark.parametrize('asset,target,other',[('BTC','USDT','EUR'),('BTC','EUR','USDT'),('SOL','USDT','EUR'),('ETH','EUR','USDT')])
def test_fallback_cannot_publish_other_quote_score_beside_requested_plan(asset,target,other):
    rows=mixed_quote_evidence(asset,target,other)
    question=f'Wat zou jij doen met mijn {asset}/{target}-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.'
    answer=render_coach_source_fallback(asset=asset,topics=('setup','score'),evidence=rows,
        question=question,user_time_zone='Europe/Amsterdam')
    assert answer is None or '36,7' not in answer,answer


def matching_score(rows, value=41.7):
    row=deepcopy(next(r for r in rows if r['scope']=='read_asset_scores'))
    row['data'].update(pair='BTC/USDT',quote_currency='USDT',market_id=2,benchmark_score=value,
        oldest_indicator_source_observed_at='2026-12-17T00:00:00+00:00',
        component_source_status={'macro_score':'fresh','market_score':'fresh','technical_score':'fresh'})
    from backend.services.finn_v2_source_moment_claims import score_temporality
    row['score_temporality']=score_temporality(row['data'],row['checked_at'])
    return row


@pytest.mark.parametrize('reverse',[False,True])
def test_last_other_quote_read_cannot_replace_matching_score_or_source_clock(reverse):
    rows=mixed_quote_evidence();correct=matching_score(rows)
    evidence_rows=(correct,)+rows if reverse else rows+(correct,)
    answer=render_coach_source_fallback(asset='BTC',topics=('setup','score'),evidence=evidence_rows,
        question='Wat zegt mijn BTC/USDT-plan?',user_time_zone='Europe/Amsterdam')
    assert '41,7' in answer and '36,7' not in answer
    assert 'Benchmarkscore voor BTC/USDT' in answer and '2026-12-17 01:00:00 CET' in answer
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    assert current_source_moments_supported(answer,evidence_rows,question='Wat zegt mijn BTC/USDT-plan?')


@pytest.mark.parametrize('change',['wrong_market','missing_pair','wrong_symbol','missing_quote'])
def test_missing_or_conflicting_score_identity_does_not_borrow_market_value(change):
    rows=mixed_quote_evidence();score=matching_score(rows)
    if change=='wrong_market':score['data']['market_id']=99
    if change=='missing_pair':score['data'].pop('pair')
    if change=='wrong_symbol':score['data']['symbol']='ETH'
    if change=='missing_quote':score['data'].pop('quote_currency')
    answer=render_coach_source_fallback(asset='BTC',topics=('setup','score'),evidence=rows+(score,),
        question='Wat zegt mijn BTC/USDT-plan?')
    assert answer and '41,7' not in answer and '36,7' not in answer
    assert 'voor BTC/USDT: geen verifieerbare score' in answer


@pytest.mark.parametrize('text,accepted',[
    ('Mijn BTC/USDT-plan. Benchmarkscore: 36,7; oudste indicatorbron 18 december 2026 om 14:02:08 CET.',False),
    ('De benchmarkscore is 36,7; oudste indicatorbron 18 december 2026 om 14:02:08 CET.',False),
    ('De BTC/EUR-score is 36,7; oudste indicatorbron 18 december 2026 om 14:02:08 CET.',False),
    ('De BTC/EUR-score is 36,7; oudste indicatorbron 18 december 2026 om 14:02:08 CET. De BTC/USDT-score is onbekend.',True),
    ('Je BTC/USDT-plan vraagt een benchmarkscore van 90–100.',True),
    ('De BTC/USDT-score is 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET.',True),
])
def test_normal_source_verifier_and_coverage_reject_sibling_score_replacement(text,accepted):
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    from backend.services.finn_v2_coach_source_fallback import coach_source_coverage_gap
    rows=mixed_quote_evidence();score=matching_score(rows)
    if '41,7' in text: rows+=(score,)
    assert current_source_moments_supported(text,rows,question='Wat zegt mijn BTC/USDT-plan?') is accepted
    gap=coach_source_coverage_gap(asset='BTC',topics=('setup','score'),evidence=rows,answer=text,
        question='Wat zegt mijn BTC/USDT-plan?')
    if not accepted:assert gap=='requested_score_pair_conflict'


def test_sibling_value_equal_to_saved_bound_is_not_confused_with_a_measurement():
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=list(mixed_quote_evidence());rows[-1]['data']['benchmark_score']=90
    assert current_source_moments_supported('Je BTC/USDT-plan vereist een benchmarkscore van 90–100.',
        tuple(rows),question='Wat zegt mijn BTC/USDT-plan?')
    assert not current_source_moments_supported('De BTC/USDT-benchmarkscore is 90.',
        tuple(rows),question='Wat zegt mijn BTC/USDT-plan?')


def test_explicit_cross_pair_comparison_is_not_collapsed_to_one_instrument():
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=mixed_quote_evidence();rows+=matching_score(rows),
    text=('De BTC/EUR-score is 36,7; oudste indicatorbron 18 december 2026 om 14:02:08 CET. '
          'De BTC/USDT-score is 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET.')
    assert current_source_moments_supported(text,rows,question='Vergelijk BTC/EUR en BTC/USDT.')


def test_eur_decision_is_not_attached_to_usdt_plan_without_selected_setup_id():
    rows=mixed_quote_evidence()
    history=dict(scope='read_review_history',status='completed',data=dict(latest_bot_decisions=[
        dict(bot_id=10,symbol='BTC',pair='BTC/EUR',is_live=False,action='hold',
             safety_reason='ONLY EUR SAVED REASON',decision_at='2026-12-18T13:00:00+00:00')]))
    answer=render_coach_source_fallback(asset='BTC',topics=('setup','score','bot'),evidence=rows+(history,),
        question='Wat betekent mijn BTC/USDT-plan voor mij?')
    assert answer and 'ONLY EUR SAVED REASON' not in answer


@pytest.mark.parametrize('asset,target,page', [('BTC','USDT','EUR'),('BTC','EUR','USDT'),('SOL','USDT','EUR'),('ETH','EUR','USDT')])
def test_public_front_door_rejects_page_quote_and_reads_exact_main_pair(asset,target,page):
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses,response,tool_call
    question=(f'Wat zou jij doen met mijn {asset}/{target}-plan en botvoorstel? '
              'Gebruik mijn score en Paper-positie. Lees alleen.')

    def run_with_main_quote(main_quote):
        fake=FakeResponses(response('read',calls=[tool_call('score','get_current_asset_scores',
            {'asset':asset,'quote_currency':main_quote})]),
            response('answer',text='Ik heb de scorebron gelezen.'))
        front=FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake),session=object(),
            user_id=7,run_id='public-pair-scope',model_led_coach=True)
        front.relevance_guard=SimpleNamespace(is_relevant=AsyncMock(return_value=True))
        calls=[]
        async def reads(call):
            calls.append(call)
            # A source responds for the submitted selector, never with the
            # user's target plan or the other market's score by accident.
            source=deepcopy(next(row for row in mixed_quote_evidence(asset,target,page)
                                 if row['scope']=='read_asset_scores'))
            source['data'].update(symbol=asset,pair=f'{asset}/{main_quote}',
                                  quote_currency=main_quote,
                                  market_id=2 if main_quote==target else 1)
            return {'status':'completed','results':[source]}
        front.reads=reads
        result=asyncio.run(front.run(message=question,
            instructions=front._model_led_instructions('nl'),conversation_context={},
            verified_asset=asset,workspace_hints={'page':'/asset','symbol':asset,
                                                  'quote_currency':page}))
        return result,calls

    # Main's page-derived quote conflicts with the explicit user pair. The
    # source follows Main's selector honestly; this is a Step-2 model-choice
    # negative and cannot certify a score for the requested target pair.
    wrong,calls=run_with_main_quote(page)
    scores=[call for call in calls if call.name=='get_current_asset_scores']
    assert scores and all(c.inputs['asset']==asset and c.inputs['quote_currency']==page
                          for c in scores)
    assert wrong.response.text=='Ik heb de scorebron gelezen.'
    observed=[row for event in wrong.response.tool_trace
              for row in (event.get('result') or {}).get('results') or []]
    assert observed and all(row['data']['pair']==f'{asset}/{page}' for row in observed)
    assert not any(row['data']['pair']==f'{asset}/{target}' for row in observed)
    assert wrong.model_owned_read_admission is not None

    # A catalog-valid Main choice for the explicit pair reaches the source
    # unchanged. Source DTO validation remains covered by the tests above.
    correct,calls=run_with_main_quote(target)
    scores=[call for call in calls if call.name=='get_current_asset_scores']
    assert scores and all(c.inputs['asset']==asset and c.inputs['quote_currency']==target
                          for c in scores)
    observed=[row for event in correct.response.tool_trace
              for row in (event.get('result') or {}).get('results') or []]
    assert observed and all(row['data']['pair']==f'{asset}/{target}' for row in observed)
    assert correct.response.text=='Ik heb de scorebron gelezen.'
    assert correct.model_owned_read_admission is not None


def test_two_unselected_venues_are_not_resolved_by_last_score_read():
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
    rows=mixed_quote_evidence();a=matching_score(rows);b=deepcopy(a);b['data']['market_id']=99
    without_plan=tuple(r for r in rows if r['scope'] not in {'read_active_setup','read_linked_strategy','read_linked_bot','read_asset_scores'})
    assert exact_pair_read_evidence(without_plan+(a,b),'BTC','Wat is de BTC/USDT-score?') is None


def test_supported_stock_quote_keeps_null_market_id_without_crypto_inference():
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
    rows=list(mixed_quote_evidence('AAPL','USD','EUR'));score=rows[-1]
    score['data'].update(pair=None,quote_currency='USD',market_id=None,benchmark_score=41.7)
    for r in rows:
        if r['scope'] in {'read_active_setup','read_linked_strategy','read_linked_bot'}:r['data']['market_id']=None
    scoped=exact_pair_read_evidence(tuple(rows),'AAPL','Wat zegt mijn AAPL/USD-plan?')
    assert scoped and score in scoped
    assert any(r['scope']=='read_profile' for r in scoped) and any(r['scope']=='read_portfolio' for r in scoped)



def test_score_identity_guard_does_not_read_cash_or_source_minutes_as_another_score():
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    rows=mixed_quote_evidence();rows[-1]['data']['benchmark_score']=50
    rows+=matching_score(rows),
    for answer in (
        'De BTC/USDT-score is 41,7; oudste indicatorbron 17 december 2026 om 01:50 CET.',
        'Je BTC/USDT-kas is €50; je score is onbekend.',
        'Je BTC/USDT-score is 41,7 en je kas is €50.',
    ):
        assert requested_score_pair_supported(answer,rows,question='Wat zegt mijn BTC/USDT-plan?')
    assert not requested_score_pair_supported('De BTC/USDT-score is 50.',rows,question='Wat zegt mijn BTC/USDT-plan?')



@pytest.mark.parametrize('answer',[
    'De actuele BTC/USDT-score is 99.',
    'De laatst beschikbare BTC/USDT-benchmarkscore is 99.',
    'De score is 99.',
    'BTC/USDT heeft 99 als benchmarkscore.',
])
def test_fabricated_asserted_current_score_requires_exact_instrument_evidence(answer):
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    rows=mixed_quote_evidence();rows+=matching_score(rows),
    assert not requested_score_pair_supported(answer,rows,question='Wat zegt mijn BTC/USDT-plan?')


@pytest.mark.parametrize('answer',[
    'De BTC/USDT-benchmarkscore is 41,7/100. De macroscore is 20 en de technische score is 80.',
    'De BTC/USDT-score is 41,7. Macro-score 20; markt-score 30; technische score 80.',
    'Eerder was de BTC/USDT-score 50, maar de score is nu 41,7.',
    'De BTC/USDT-score is 41,7. Je kas is €50 en je budget is €100.',
    'De BTC/USDT-score is 41,7 op 19 december 2026.',
    'De BTC/USDT-score is niet 99, maar 41,7.',
])
def test_benchmark_binding_keeps_component_history_cash_and_scale_numbers_separate(answer):
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    rows=mixed_quote_evidence();rows+=matching_score(rows),
    assert requested_score_pair_supported(answer,rows,question='Wat zegt mijn BTC/USDT-plan?')



def test_adding_an_exact_pair_does_not_promote_a_saved_score_to_a_live_measurement():
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=mixed_quote_evidence();rows+=matching_score(rows),
    text='De actuele BTC/USDT-score is 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET.'
    assert not current_source_moments_supported(text,rows,question='Wat zegt mijn BTC/USDT-plan?')


@pytest.mark.parametrize('word', ['actuele', 'huidige', 'verse', 'laatst beschikbare'])
def test_previous_plan_does_not_exempt_current_score_assertion(word):
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    rows = mixed_quote_evidence(); rows += matching_score(rows),
    question = f'Wat betekent mijn vorige BTC/USDT-plan met de {word} score? Lees alleen.'
    assert not requested_score_pair_supported(
        'De laatst beschikbare BTC/USDT-benchmarkscore is 99.', rows, question=question)
    assert requested_score_pair_supported(
        'Eerder was de BTC/USDT-score 50, maar de score is nu 41,7.', rows, question=question)


@pytest.mark.parametrize('bad', [None, True, 999, '1'])
def test_sparse_strategy_cannot_inherit_without_exact_integer_parent(bad):
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
    rows = mixed_quote_evidence()
    strategy = {'scope': 'read_linked_strategy', 'status': 'completed',
                'data': {'symbol': 'BTC', 'setup_id': bad, 'name': 'Other'}}
    selected = exact_pair_read_evidence(rows + (strategy,), 'BTC', 'Mijn BTC/USDT-plan')
    assert strategy not in (selected or ())


@pytest.mark.parametrize('field,value', [('symbol','ETH'), ('pair','BTC/EUR'),
    ('quote_currency','EUR'), ('market_id',999)])
def test_sparse_strategy_rejects_conflicting_instrument(field, value):
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
    rows = mixed_quote_evidence()
    parent = next(r['data'] for r in rows if r['scope']=='read_active_setup')
    strategy = {'scope': 'read_linked_strategy', 'status': 'completed',
                'data': {'symbol': 'BTC', 'setup_id': parent['setup_id'], field: value}}
    assert strategy not in (exact_pair_read_evidence(rows+(strategy,), 'BTC', 'Mijn BTC/USDT-plan') or ())


def test_sparse_strategy_requires_a_unique_exact_parent():
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
    rows = mixed_quote_evidence()
    parent = deepcopy(next(r for r in rows if r['scope']=='read_active_setup'))
    strategy = {'scope': 'read_linked_strategy', 'status': 'completed',
                'data': {'symbol': 'BTC', 'setup_id': parent['data']['setup_id']}}
    assert strategy in exact_pair_read_evidence(rows+(strategy,), 'BTC', 'Mijn BTC/USDT-plan')
    parent['data']['setup_id'] += 1
    assert strategy not in exact_pair_read_evidence(rows+(parent,strategy), 'BTC', 'Mijn BTC/USDT-plan')


@pytest.mark.parametrize('bad', [True, 1.0, False])
def test_sparse_strategy_market_id_must_be_an_integer(bad):
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
    rows = deepcopy(list(mixed_quote_evidence()))
    parent = next(r for r in rows if r['scope']=='read_active_setup')
    parent['data']['market_id'] = 1
    strategy = {'scope': 'read_linked_strategy', 'status': 'completed',
                'data': {'symbol': 'BTC', 'setup_id': parent['data']['setup_id'], 'market_id': bad}}
    assert strategy not in (exact_pair_read_evidence(tuple(rows)+(strategy,), 'BTC', 'Mijn BTC/USDT-plan') or ())


@pytest.mark.parametrize('answer', [
    'De actuele BTC/USDT-benchmarkscore ligt tussen 90 en 100.',
    'Je plan vereist een scoreband van 45–60 en de gelezen BTC/USDT-benchmarkscore ligt tussen 90 en 100.',
    'Je plan vereist een score van 45 en de gelezen BTC/USDT-score is 99.',
    'De laatst beschikbare BTC/USDT-score is 90–100.',
    'De BTC/USDT-score staat tussen 90 en 100.',
])
def test_measured_score_interval_is_not_a_saved_plan_condition(answer):
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    rows = mixed_quote_evidence(); rows += matching_score(rows),
    assert not requested_score_pair_supported(answer, rows, question='Wat zegt mijn BTC/USDT-plan?')
