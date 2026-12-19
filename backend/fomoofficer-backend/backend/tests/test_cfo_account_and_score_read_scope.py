"""Public local regressions from the b786 supported live handoff."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_source_moment_claims import score_temporality
from backend.tests.test_cfo_coach_fact_boundaries import evidence as coach_evidence
from backend.tests.test_cfo_score_temporality import score_evidence, CHECKED

ACCOUNT_QUESTION = ('Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? '
                    'Houd rekening met wat ik belangrijk vind. Lees alleen.')


def prepared_answer(text, rows, question):
    return SimpleNamespace(locale='nl', previous_response=None, proposal_analysis=None,
        response=SimpleNamespace(text=text, tool_trace=({'result':{'results':list(rows)}},),
            uses_previous_response=False, turn_contract={'question':question,'targets':[], 'answer_type':'explain'}))


def multi_bot_account_evidence():
    rows=deepcopy(list(coach_evidence()))
    rows[0]['data'].pop('portfolio_goal',None)
    rows[1]['data']['bots'].append(dict(bot_id=8,is_live=False,symbol='ETH',setup_id=19,
        strategy_id=21,setup_name='Tweede plan',strategy_name='Tweede strategie',position_qty=0,
        price_quote_currency='EUR',paper_cash_eur=0,position_value_eur=0,invested_eur=0))
    return rows


def test_multi_bot_account_coaching_preserves_saved_style_after_rejected_purchase_prose():
    rows=multi_bot_account_evidence()
    result=_minimal_read_answer(message=ACCOUNT_QUESTION,
        prepared=prepared_answer('De positie is oorspronkelijk voor €10 gekocht.',rows,ACCOUNT_QUESTION),
        user_time_zone='Europe/Amsterdam')
    assert result.status=='completed', result.reason
    assert '€248,00' in result.text and '€240,00' in result.text and '€8,00' in result.text
    assert 'swing' in result.text.casefold() and 'conserv' in result.text.casefold()
    assert 'oorspronkelijk' not in result.text


def unavailable_exact_score(pair='BTC/USDT'):
    asset,quote=pair.split('/')
    row=deepcopy(score_evidence(pair=pair)[0]);data=row['data']
    data.update(benchmark_score=None,source_status='unverified_scores',
        reported_scores={'market_score':None,'macro_score':50,'technical_score':None},
        component_source_status={'market_score':'score_rebuild_pending','macro_score':'fresh',
                                'technical_score':'score_rebuild_pending'},
        component_source_observed_at={'macro':{'dxy':'2026-12-17T00:00:00+00:00'}})
    row['score_temporality']=score_temporality(data,CHECKED)
    active=dict(scope='read_active_asset',status='completed',asset=asset,
        data=dict(symbol=asset,pair=pair,quote_currency=quote,market_id=data['market_id']))
    return [active,row]


@pytest.mark.parametrize('pair',['BTC/USDT','SOL/EUR','ETH/USDT'])
def test_bare_score_unavailable_is_scoped_to_the_verified_read(pair):
    rows=unavailable_exact_score(pair)
    question='de score'
    raw=f'Voor {pair} is de totaalscore niet beschikbaar. Zonder de andere twee scores is er geen totaalscore.'
    result=_minimal_read_answer(message=question,prepared=prepared_answer(raw,rows,question),
        user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result.reason
    assert pair in result.text and 'in deze uitlezing' in result.text.casefold()
    assert 'geen totaalscore' not in result.text.casefold()
    assert '41,7' not in result.text and '41.7' not in result.text


def test_comparison_keeps_available_pair_and_scopes_the_unverified_pair():
    rows=[*score_evidence(pair='BTC/EUR'),*unavailable_exact_score()]
    question=('Vergelijk de laatst beschikbare benchmarkscore en oudste indicatorbron van BTC/EUR en BTC/USDT. '
              'Houd beide paren gescheiden. Lees alleen.')
    raw='BTC/EUR heeft 41,7. BTC/USDT heeft geen complete benchmark; zonder twee scores is er geen totaalscore.'
    result=_minimal_read_answer(message=question,prepared=prepared_answer(raw,rows,question),
        user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result.reason
    assert 'BTC/EUR' in result.text and 'BTC/USDT' in result.text
    assert '41,7' in result.text or '41.7' in result.text
    assert 'in deze uitlezing' in result.text.casefold()
    assert 'geen totaalscore' not in result.text.casefold()


def test_plain_balances_do_not_satisfy_an_explicit_account_coaching_question():
    rows=multi_bot_account_evidence()
    raw='Je Paper-portefeuille is €248,00 waard: €240,00 kas en €8,00 posities. Welke bot wil je bekijken?'
    result=_minimal_read_answer(message=ACCOUNT_QUESTION,prepared=prepared_answer(raw,rows,ACCOUNT_QUESTION),
        user_time_zone='Europe/Amsterdam')
    assert result.status=='completed', result.reason
    assert 'swing' in result.text.casefold() and 'conserv' in result.text.casefold()
    assert 'vooral in kas' in result.text and 'voorkeuren' in result.text


def test_account_coaching_uses_the_existing_profile_portfolio_read_contract():
    from backend.services.finn_v2_responses_front_door import _personal_context_supplemental_reads
    from backend.services.finn_v2_coach_evidence_plan import account_portfolio_coaching_request
    assert account_portfolio_coaching_request(ACCOUNT_QUESTION)
    reads=_personal_context_supplemental_reads(ACCOUNT_QUESTION,read_only=True,action_polarity='read',
        explicit_entities=('portfolio','plan'),pending_operation=None)
    # The five-source bundle is already mandatory, so supplemental reads deduplicate it.
    from backend.services.finn_v2_responses_front_door import _personal_coaching_context_request
    assert _personal_coaching_context_request(ACCOUNT_QUESTION, read_only=True)
    assert reads == ()
    assert not account_portfolio_coaching_request('Koop nu voor mijn portefeuille en pas mijn plan aan.')
    assert not account_portfolio_coaching_request('Wat zegt mijn BTC/EUR-positie voor mijn plan?')
    assert not account_portfolio_coaching_request('Hoeveel kas heb ik in mijn portefeuille?')


@pytest.mark.parametrize('change',['missing_profile','conflicting_profile','empty_profile','malformed_profile'])
def test_multi_bot_account_coaching_does_not_invent_missing_or_conflicting_preferences(change):
    from backend.services.finn_v2_coach_source_fallback import render_account_portfolio_source_fallback
    rows=multi_bot_account_evidence()
    if change=='missing_profile':rows.pop(0)
    if change=='conflicting_profile':
        other=deepcopy(rows[0]);other['data']['trader_profile']['risk_profiles']=['aggressive'];rows.append(other)
    if change=='empty_profile':rows[0]['data'].update(has_profile=False,trader_profile={})
    if change=='malformed_profile':rows[0]['data']['trader_profile']={'trader_types':None,'risk_profiles':'conservative'}
    answer=render_account_portfolio_source_fallback(question=ACCOUNT_QUESTION,evidence=rows,user_time_zone='Europe/Amsterdam')
    assert '€248,00' in answer and 'profiel' in answer
    assert 'conservatief' not in answer and 'agressief' not in answer
    assert 'geen profiel opgeslagen' not in answer


@pytest.mark.parametrize('change',['no_active','other_active_pair','other_active_market','boolean_active_market',
    'boolean_score_market','unavailable_score','missing_score','conflicting_score','conflicting_active',
    'unsupported_symbol','unbound_crypto','excluded_subject'])
def test_typed_score_read_requires_current_exact_instrument_proof(change):
    from backend.services.finn_v2_source_moment_partial import has_unverified_factual_score_read
    rows=unavailable_exact_score();question='de score'
    if change=='no_active':rows.pop(0)
    if change=='other_active_pair':rows[0]['data'].update(pair='BTC/EUR',quote_currency='EUR')
    if change=='other_active_market':rows[0]['data']['market_id']=999
    if change=='boolean_active_market':rows[0]['data']['market_id']=True
    if change=='boolean_score_market':rows[1]['data']['market_id']=True
    if change=='unavailable_score':rows[1]['status']='unavailable'
    if change=='missing_score':rows.pop(1)
    if change=='conflicting_score':
        other=deepcopy(rows[1]);other['data']['reported_scores']['macro_score']=20;rows.append(other)
    if change=='conflicting_active':
        other=deepcopy(rows[0]);other['data']['market_id']=999;rows.append(other)
    if change=='unsupported_symbol':
        for row in rows:row['data'].update(symbol='UNLISTED',pair='UNLISTED/USDT')
    if change=='unbound_crypto':
        for row in rows:row['data']['market_id']=None
    if change=='excluded_subject':question='de score, niet BTC/USDT'
    assert not has_unverified_factual_score_read(question,rows)


@pytest.mark.parametrize('question', [
    'Wat betekent de score voor mijn plan?', 'Wat is een benchmarkscore?',
    'Lees mijn portefeuille en de score en geef advies.', 'Koop voor mij als de score past.',
    'Pas de wegingen van mijn benchmarkscore aan.',
])
def test_typed_unavailable_score_read_does_not_replace_definition_advice_or_action(question):
    from backend.services.finn_v2_source_moment_partial import has_unverified_factual_score_read
    assert not has_unverified_factual_score_read(question,unavailable_exact_score())


def test_all_available_score_answers_keep_the_existing_answer_path():
    from backend.services.finn_v2_source_moment_partial import has_unverified_factual_score_read
    rows=unavailable_exact_score();rows[1]=deepcopy(score_evidence()[0])
    assert not has_unverified_factual_score_read('de score',rows)


@pytest.mark.parametrize('pair', ['BTC/USDT', 'SOL/EUR', 'ETH/USDT'])
def test_completed_available_score_cannot_be_replaced_by_global_absence(pair):
    rows=unavailable_exact_score(pair)
    rows[1]=deepcopy(score_evidence(pair=pair)[0])
    question='de score'
    raw=f'Voor {pair} is de totaalscore niet beschikbaar. Zonder de andere twee scores is er geen totaalscore.'
    result=_minimal_read_answer(message=question,prepared=prepared_answer(raw,rows,question),
        user_time_zone='Europe/Amsterdam')
    assert result.status=='completed', result.reason
    assert pair in result.text and ('41,7' in result.text or '41.7' in result.text)
    assert 'geen totaalscore' not in result.text


@pytest.mark.parametrize('raw', [
    'Je profiel is niet beschikbaar. Welke verdeling wil je bespreken?',
    'Je bent een conservatieve swingtrader. Welke verdeling wil je bespreken?',
    'Je bent een conservatieve swingtrader. Je hebt vooral kas. Welke bot wil je bekijken?',
])
def test_generic_profile_or_distribution_words_do_not_satisfy_personal_account_coaching(raw):
    from backend.services.finn_v2_coach_source_fallback import account_portfolio_coaching_gap
    assert account_portfolio_coaching_gap(question=ACCOUNT_QUESTION,evidence=multi_bot_account_evidence(),answer=raw)


def test_conflicting_account_snapshots_require_a_directed_question():
    rows=multi_bot_account_evidence()
    other=deepcopy(rows[1]);other['data']['global']['total_equity']=999;rows.append(other)
    result=_minimal_read_answer(message=ACCOUNT_QUESTION,
        prepared=prepared_answer('Je Paper-portefeuille is €248,00 waard. Welke bot wil je bekijken?',rows,ACCOUNT_QUESTION),
        user_time_zone='Europe/Amsterdam')
    assert result.status=='clarification_required', result
    assert result.reason=='account_coaching_sources_unverified'
    assert '€248' not in result.text and '?' in result.text


@pytest.mark.parametrize('change',['unknown_status','non_null_total','missing_components','unknown_component','fresh_without_value'])
def test_unavailable_score_recovery_rejects_malformed_or_contradictory_assessments(change):
    from backend.services.finn_v2_source_moment_partial import has_unverified_factual_score_read
    rows=unavailable_exact_score();data=rows[1]['data']
    if change=='unknown_status':data['source_status']='arbitrary'
    if change=='non_null_total':data['benchmark_score']=41.7
    if change=='missing_components':data.pop('component_source_status')
    if change=='unknown_component':data['component_source_status']['market_score']='arbitrary'
    if change=='fresh_without_value':data['reported_scores']['macro_score']=None
    assert not has_unverified_factual_score_read('de score',rows)


def test_false_account_allocation_direction_is_replaced_by_source_relation():
    rows=multi_bot_account_evidence()
    raw='Je profiel noemt conservatief. Posities zijn groter dan kas. Controleer voorwaarden bij je profiel.'
    result=_minimal_read_answer(message=ACCOUNT_QUESTION,prepared=prepared_answer(raw,rows,ACCOUNT_QUESTION),user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result
    assert 'vooral in kas' in result.text
    assert 'Posities zijn groter dan kas' not in result.text


def test_single_bot_account_coaching_includes_whole_account_interpretation():
    rows=deepcopy(list(coach_evidence()))
    result=_minimal_read_answer(message=ACCOUNT_QUESTION,
        prepared=prepared_answer('Je hebt €240 kas en €8 posities. Welke bot wil je bekijken?',rows,ACCOUNT_QUESTION),
        user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result
    assert 'vooral in kas' in result.text and 'voorkeuren' in result.text


def test_repeated_same_complete_snapshot_can_have_a_later_read_time():
    rows=multi_bot_account_evidence()
    repeated=deepcopy(rows[1]);repeated['data']['read_at']='2026-12-19T18:00:00+00:00';rows.append(repeated)
    result=_minimal_read_answer(message=ACCOUNT_QUESTION,
        prepared=prepared_answer('Je portefeuille heeft €240 kas. Welke bot wil je bekijken?',rows,ACCOUNT_QUESTION),
        user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result
    assert 'vooral in kas' in result.text


@pytest.mark.parametrize('question', [
    'Wat is de AAPL-score? Lees alleen.', 'Wat is de SOL-score? Lees alleen.',
    'Wat is de ETH-score? Lees alleen.', 'Vergelijk de BTC/USDT-score met AAPL. Lees alleen.',
    'Wat was de BTC/USDT-score op 14 december 2026? Lees alleen.',
    'Wat was de BTC/USDT-score op 2026-12-14? Lees alleen.',
    'Wat was de BTC/USDT-score op 14/12/2026? Lees alleen.',
    'Wat was de BTC/USDT-score gisteren? Lees alleen.',
])
def test_factual_recovery_does_not_replace_named_subject_or_historical_time(question):
    from backend.services.finn_v2_source_moment_partial import factual_score_answer_needs_recovery
    rows=unavailable_exact_score();rows[1]=deepcopy(score_evidence()[0])
    raw='De gevraagde score kan ik in deze uitlezing niet bevestigen.'
    assert not factual_score_answer_needs_recovery(question,rows,raw)
    result=_minimal_read_answer(message=question,prepared=prepared_answer(raw,rows,question),user_time_zone='Europe/Amsterdam')
    assert '41,7' not in result.text and '41.7' not in result.text


@pytest.mark.parametrize('pair',['BTC/USDT','AAPL/USD','SOL/EUR'])
def test_named_matching_asset_keeps_its_verified_score(pair):
    from backend.services.finn_v2_source_moment_partial import factual_score_answer_needs_recovery
    rows=unavailable_exact_score(pair);rows[1]=deepcopy(score_evidence(pair=pair)[0])
    if pair=='AAPL/USD':
        for row in rows:row['data']['market_id']=None
    question=f'Wat is de {pair.split("/")[0]}-score? Lees alleen.'
    assert factual_score_answer_needs_recovery(question,rows,'Ik heb geen score.')
    result=_minimal_read_answer(message=question,prepared=prepared_answer('Ik heb geen score.',rows,question),user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result
    assert pair in result.text and ('41,7' in result.text or '41.7' in result.text)


@pytest.mark.parametrize('change',['read_aliases','valuation_time','source_price_time'])
def test_repeated_account_snapshot_uses_executor_read_aliases_but_retains_source_instants(change):
    rows=multi_bot_account_evidence()
    rows[1]['data'].update(read_at_utc='2026-12-18T13:22:22+00:00',read_at_amsterdam='2026-12-18 14:22:22 CET',
        valuation_as_of='2026-12-18T13:20:00+00:00')
    later=deepcopy(rows[1]);later['data'].update(read_at='2026-12-18T13:22:23+00:00',
        read_at_utc='2026-12-18T13:22:23+00:00',read_at_amsterdam='2026-12-18 14:22:23 CET')
    if change=='valuation_time':later['data']['valuation_as_of']='2026-12-18T13:21:00+00:00'
    if change=='source_price_time':later['data']['bots'][0]['price_source_observed_at']='2026-12-18T13:21:00+00:00'
    rows.append(later)
    result=_minimal_read_answer(message=ACCOUNT_QUESTION,
        prepared=prepared_answer('Je portefeuille heeft €240 kas. Welke bot wil je bekijken?',rows,ACCOUNT_QUESTION),user_time_zone='Europe/Amsterdam')
    assert result.status==('completed' if change=='read_aliases' else 'clarification_required'),result
    if change=='read_aliases':assert 'vooral in kas' in result.text


@pytest.mark.parametrize('pair,excluded',[('SOL/EUR','BTC/USDT'),('ETH/USDT','SOL/EUR'),('BTC/EUR','ETH/USDT')])
def test_positive_pair_recovery_ignores_only_directly_excluded_other_pair(pair,excluded):
    from backend.services.finn_v2_source_moment_partial import factual_score_read_pairs
    rows=unavailable_exact_score(pair);rows[1]=deepcopy(score_evidence(pair=pair)[0])
    question=f'Wat is de {pair}-score, niet {excluded}? Lees alleen.'
    assert factual_score_read_pairs(question,rows)=={pair}
    result=_minimal_read_answer(message=question,
        prepared=prepared_answer(f'Voor {pair} is er geen totaalscore.',rows,question),user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result
    assert pair in result.text and excluded not in result.text
    assert '41,7' in result.text or '41.7' in result.text


def test_two_positive_asset_pair_comparison_retains_both_subjects():
    from backend.services.finn_v2_source_moment_partial import factual_score_read_pairs
    rows=[*score_evidence(pair='SOL/EUR'),*score_evidence(pair='BTC/USDT')]
    question='Vergelijk de SOL/EUR-score en BTC/USDT-score met hun oudste bron. Lees alleen.'
    assert factual_score_read_pairs(question,rows)=={'SOL/EUR','BTC/USDT'}
    result=_minimal_read_answer(message=question,prepared=prepared_answer('Er zijn geen totaalscores.',rows,question),user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result
    assert 'SOL/EUR' in result.text and 'BTC/USDT' in result.text


def test_pair_exclusion_does_not_remove_an_unresolved_positive_bare_asset():
    from backend.services.finn_v2_source_moment_partial import factual_score_read_pairs
    rows=unavailable_exact_score('SOL/EUR')
    question='Vergelijk de SOL/EUR-score met AAPL, niet BTC/USDT. Lees alleen.'
    assert factual_score_read_pairs(question,rows) is None


@pytest.mark.parametrize('multi_bot',[False,True])
def test_implicit_and_explicit_complete_paper_snapshots_are_equivalent(multi_bot):
    rows=multi_bot_account_evidence() if multi_bot else deepcopy(list(coach_evidence()))
    rows[1]['data']['environment']=None
    rows[1]['data'].update(read_at_utc='2026-12-19T18:00:11+00:00',read_at_amsterdam='2026-12-19 19:00:11 CET')
    later=deepcopy(rows[1]);later['data'].update(environment='paper',read_at='2026-12-19T18:00:12+00:00',
        read_at_utc='2026-12-19T18:00:12+00:00',read_at_amsterdam='2026-12-19 19:00:12 CET');rows.append(later)
    result=_minimal_read_answer(message=ACCOUNT_QUESTION,
        prepared=prepared_answer('Je portefeuille heeft €240 kas. Welke bot wil je bekijken?',rows,ACCOUNT_QUESTION),user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result
    assert 'vooral in kas' in result.text and 'swing' in result.text.casefold()


@pytest.mark.parametrize('change',['live','mixed_bots','unknown_bot','broker','missing_coverage','missing_valuation','different_amount','different_source'])
def test_implicit_paper_snapshot_equivalence_requires_independent_paper_proof(change):
    from backend.services.finn_v2_coach_source_fallback import _account_snapshot_facts
    rows=multi_bot_account_evidence();original=rows[1]['data'];original['environment']=None
    explicit=deepcopy(original);explicit['environment']='paper'
    if change=='live':original['environment']='live'
    if change=='mixed_bots':original['bots'][0]['is_live']=True
    if change=='unknown_bot':original['bots'][0].pop('is_live')
    if change=='broker':original['broker_holdings']=[{'symbol':'BTC'}]
    if change=='missing_coverage':original['covered_scopes']=[]
    if change=='missing_valuation':original['valuation_available']=False
    if change=='different_amount':original['global']['cash_balance']=239
    if change=='different_source':original['valuation_as_of']='2026-12-19T18:01:00+00:00'
    assert _account_snapshot_facts(original)!=_account_snapshot_facts(explicit)
