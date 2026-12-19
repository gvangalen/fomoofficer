"""Field-level currency/clock regressions found by independent coach QA."""
from copy import deepcopy
from types import SimpleNamespace
import pytest

from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
from backend.services.finn_v2_coach_source_fallback import (
    render_account_portfolio_source_fallback, portfolio_cost_wording_gap,
)
from backend.services.finn_v2_run_service import _minimal_read_answer


@pytest.mark.parametrize('claim', [
    'De positie is oorspronkelijk voor €10 aangeschaft.',
    'Je hebt je SOL-positie voor €10 gekocht.',
    'De oorspronkelijke aankoop van je positie was €10.',
    'De positie is voor €10 aangeschaft, maar het aankoop-paar is onbekend.',
    'Het orderpaar is onbekend. Je hebt je SOL-positie voor €10 gekocht.',
    'Het is niet bewezen, maar de positie is oorspronkelijk voor €10 gekocht.',
    'The acquisition is unproven, but the position was purchased for €10.',
    'Ik kan niet bevestigen voor hoeveel deze positie is gekocht, maar de positie is voor €10 gekocht.',
    'Ik kan niet bevestigen voor hoeveel deze positie is gekocht, de positie is voor €10 gekocht.',
    'Het orderpaar is onbekend en de positie is voor €10 gekocht.',
    'Als je het wilt weten: deze positie is voor €10 gekocht.',
    'If you want to know: the position was purchased for €10.',
    'Als je het wilt weten is deze positie voor €10 gekocht.',
    'Als deze positie nu geregistreerd staat, is deze positie voor €10 gekocht.',
    'Als deze positie €8 waard is, is de positie oorspronkelijk voor €10 gekocht.',
    'Als je de positie bedoelt, die is voor €10 gekocht.',
    'De positie kostte bij aanschaf €10.',
    'De positie is destijds voor €10 verworven.',
    'Je betaalde bij de aankoop van deze positie €10.',
    'Het is onbekend of de beurs open is, want de positie is oorspronkelijk voor €10 aangeschaft.',
    'It is unknown whether the exchange is open, because the position was purchased for €10.',
    'Het is niet bewezen dat de beurs open is, dus de positie is voor €10 gekocht.',
])
def test_current_cost_basis_recovers_facts_instead_of_inventing_a_purchase(claim):
    rows = evidence()
    prepared = SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(
        text='Je Paper-portefeuille is €248 waard: €240 kas en €8 positiewaarde. '+claim,
        tool_trace=({'result': {'results': list(rows)}},), uses_previous_response=False,
        turn_contract={'targets': []},
    ))
    answer = _minimal_read_answer(
        message='Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan?',
        prepared=prepared, user_time_zone='Europe/Amsterdam',
    )
    assert answer.status == 'completed', answer.reason
    assert claim not in answer.text
    assert 'kostprijs' in answer.text and '€10' in answer.text
    assert '€248' in answer.text and '€240' in answer.text and '€8' in answer.text
    assert 'Eigen plan' in answer.text and '90–100' in answer.text


@pytest.mark.parametrize('claim', [
    'De geregistreerde kostprijs is €10; de huidige waarde is €8.',
    'Er is een afzonderlijke uitgevoerde Paper-aankoop vastgelegd. De geregistreerde kostprijs is €10.',
    'Je hebt in een afzonderlijke trade 0,1 SOL gekocht. De huidige kostprijs is €10.',
    'Ik kan niet bevestigen voor hoeveel deze positie is gekocht.',
    'I cannot confirm whether you bought this position for €10.',
    'De oorspronkelijke aankoop is niet bewezen.',
    'Als je deze positie voor €10 hebt gekocht, is €8 nu minder waard.',
    'If you bought this position for €10, its current €8 value is lower.',
    'Heb je deze positie voor €10 gekocht?',
    'Controleer eerst of deze positie voor €10 is gekocht.',
])
def test_cost_boundary_retains_state_facts_uncertainty_and_questions(claim):
    assert portfolio_cost_wording_gap(claim, evidence()) is None


def test_separate_trade_or_profile_quote_cannot_launder_position_acquisition():
    rows = list(deepcopy(evidence()))
    rows.append(dict(scope='read_review_history', status='completed', data=dict(
        paper_fills=[dict(bot_id=99, symbol='BTC', pair='BTC/EUR', side='buy',
                         source='paper_orders', filled_qty=.01, filled_amount_eur=10,
                         decision_id=None, execution_id=101)],
    )))
    claim = 'De positie is oorspronkelijk voor €10 aangeschaft.'
    assert portfolio_cost_wording_gap(claim, tuple(rows)) is not None
    import json
    rows[0]['data']['portfolio_goal'] = claim
    attributed = 'Je opgeslagen portefeuilledoel is '+json.dumps(claim, ensure_ascii=False)+'.'
    assert portfolio_cost_wording_gap(attributed, tuple(rows)) is None
    assert portfolio_cost_wording_gap(attributed+' '+claim, tuple(rows)) is not None


def test_partial_portfolio_cost_failure_asks_a_directed_question():
    rows = (dict(scope='read_portfolio', status='completed', data={}),)
    prepared = SimpleNamespace(locale='en', previous_response=None, response=SimpleNamespace(
        text='You bought this position for €10.', tool_trace=({'result': {'results': list(rows)}},),
        uses_previous_response=False, turn_contract={'targets': []},
    ))
    answer = _minimal_read_answer(message='How is my portfolio?', prepared=prepared)
    assert answer.status == 'clarification_required' and answer.reason == 'portfolio_acquisition_unverified'
    assert 'Shall I check' in answer.text and '€10' not in answer.text


def test_verified_quoted_entity_name_is_not_a_purchase_claim_or_a_waiver():
    rows = list(deepcopy(evidence()))
    claim = 'De positie is oorspronkelijk voor €10 aangeschaft'
    rows[2]['data']['name'] = claim
    attributed = f"Plan: opgeslagen setup ‘{claim}’."
    assert portfolio_cost_wording_gap(attributed, tuple(rows)) is None
    assert portfolio_cost_wording_gap(attributed+' '+claim+'.', tuple(rows)) is not None
    rows[2]['data']['name'] = 'x’. '+claim+'. ‘'
    assert portfolio_cost_wording_gap(f"setup ‘{rows[2]['data']['name']}’", tuple(rows)) is not None


def evidence():
    return (
        dict(scope='read_profile',status='completed',data=dict(has_profile=True,
            portfolio_goal='Een beperkte actieve positie en een ruime kasbuffer.',
            trader_profile=dict(trader_types=['swing_trader'],primary_timeframes=['4h'],
                risk_profiles=['conservative'],behavior_flags=[]))),
        dict(scope='read_portfolio',status='completed',asset=None,data=dict(environment=None,
            valuation_available=True,valuation_status='available',covered_scopes=['paper_bot_portfolio_valuation'],
            read_at='2026-12-18T13:22:22+00:00',
            **{'global':dict(currency='EUR',total_equity=248,cash_balance=240,
                current_position_value=8,invested_value=10)},
            bots=[dict(bot_id=7,is_live=False,symbol='SOL',setup_id=9,strategy_id=11,
                setup_name='Eigen plan',strategy_name='Eigen strategie',position_qty=.1,price_quote_currency='EUR',
                paper_cash_eur=240,position_value_eur=8,invested_eur=10)])),
        dict(scope='read_active_setup',status='completed',asset='SOL',data=dict(setup_id=9,
            symbol='SOL',name='Eigen plan',pair='SOL/EUR',quote_currency='EUR',market_id=1,
            min_benchmark_score=90,max_benchmark_score=100)),
        dict(scope='read_linked_strategy',status='completed',asset='SOL',data=dict(strategy_id=11,setup_id=9,
            symbol='SOL',name='Eigen strategie',pair='SOL/EUR',quote_currency='EUR',market_id=1,
            price_currency_status='unconfirmed',price_currency=None,currency='EUR',
            entry=100,stop_loss=70,targets=[120])),
        dict(scope='read_linked_bot',status='completed',asset='SOL',data=dict(bot_id=7,setup_id=9,strategy_id=11,market_id=1,pair='SOL/EUR',is_live=False)),
        dict(scope='read_asset_scores',status='completed',asset='SOL',checked_at='2026-12-18T13:22:22+00:00',
            data=dict(symbol='SOL',pair='SOL/EUR',quote_currency='EUR',market_id=1,source_status='available',
                benchmark_score=50,as_of='2026-12-18',oldest_indicator_source_observed_at='2026-12-18T13:02:08+00:00')),
    )


@pytest.mark.parametrize('claim',[
    'De opgeslagen prijsniveaus zijn €100 entry, €70 stop en €120 doel, maar hun valuta is niet bevestigd.',
    'Je entry is €100.', 'Je stop is 70 EUR.', 'Het koersdoel is USD 120.',
    'De opgeslagen instap (€100), stop (€70) en doel (€120) hebben geen bevestigde prijsvaluta.',
    'De entry (100 EUR) heeft geen bevestigde prijsvaluta.',
    'De instap ligt op ongeveer €100.',
    'Het doel is circa 120 USD.',
])
def test_cash_currency_does_not_confirm_strategy_price_units(claim):
    assert not FinnResponsesAnswerVerifier._price_relation_claim_supported(claim,evidence())
    assert FinnResponsesAnswerVerifier._price_relation_claim_supported(
        'Je entry is 100 en je stop 70; de prijsvaluta is niet bevestigd.',evidence())


@pytest.mark.parametrize('claim', [
    'De instap (100), stop (70) en doel (120) hebben geen bevestigde prijsvaluta. De bijdrage is €10.',
    'Je entry is 100; de huidige quote is €80.',
    'Je stop is 70. Er staat €240 cash in de portefeuille.',
    'Het doel is 120; de geregistreerde kostprijs is €10.',
])
def test_known_amounts_do_not_assign_units_to_separate_saved_levels(claim):
    assert FinnResponsesAnswerVerifier._price_relation_claim_supported(claim, evidence())


@pytest.mark.parametrize('claim', [
    'De opgeslagen instap (€100), stop (€70) en doel (€120) hebben geen bevestigde prijsvaluta.',
    'De entry (100 EUR), stop-loss (USD 70) en target ($120) zijn opgeslagen.',
])
def test_parenthesized_unknown_units_are_removed_only_from_verified_level_values(claim):
    repaired = FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(claim, evidence(), {"targets": [{"setup_id": 9}]})
    assert repaired != claim
    assert FinnResponsesAnswerVerifier._price_relation_claim_supported(repaired, evidence())
    assert 'valuta van de opgeslagen prijsniveaus is niet bevestigd' in repaired
    assert '(100)' in repaired and '(70)' in repaired and '(120)' in repaired


@pytest.mark.parametrize('claim', [
    'De instap (€999) is opgeslagen.',
    'De bijdrage (€100) is opgeslagen.',
    'De huidige quote (€100) is beschikbaar.',
    'De kostprijs (€100) is geregistreerd.',
    'De instap (€100 USD) is opgeslagen.',
])
def test_parenthesized_repair_preserves_unmatched_values_and_separate_amounts(claim):
    assert FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(claim, evidence(), {"targets": [{"setup_id": 9}]}) == claim


@pytest.mark.parametrize('change', ['missing', 'confirmed', 'conflicting', 'not_completed'])
def test_parenthesized_repair_requires_one_completed_unconfirmed_strategy(change):
    rows = list(deepcopy(evidence()))
    strategy = next(item for item in rows if item['scope'] == 'read_linked_strategy')
    if change == 'missing': rows.remove(strategy)
    if change == 'confirmed': strategy['data']['price_currency_status'] = 'confirmed'
    if change == 'conflicting':
        other = deepcopy(strategy); other['data']['entry'] = 999; rows.append(other)
    if change == 'not_completed': strategy['status'] = 'unavailable'
    claim = 'De instap (€100) is opgeslagen.'
    assert FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(claim, rows, {"targets": [{"setup_id": 9}]}) == claim


def test_selected_setup_explanation_keeps_facts_without_invented_parenthesized_units():
    raw = ('Voor Eigen plan. De instap (€100), stop (€70) en doel (€120) zijn opgeslagen. '
           'De portefeuille bevat €240 cash en de kostprijs is €10; de prijsvaluta is niet bevestigd.')
    prepared = SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(
        text=raw, tool_trace=({'result': {'results': list(evidence())}},),
        uses_previous_response=False, turn_contract={'targets': [{'setup_id': 9, 'name': 'Eigen plan'}]}))
    answer = _minimal_read_answer(message='Eigen plan', prepared=prepared, user_time_zone='Europe/Amsterdam')
    assert answer.status == 'completed', answer.reason
    assert 'instap (100)' in answer.text and 'stop (70)' in answer.text and 'doel (120)' in answer.text
    assert '€240 cash' in answer.text and 'kostprijs is €10' in answer.text


@pytest.mark.parametrize('quoted', ['"entry (€100)"', '“entry (€100)”', "'entry (€100)'", '‘entry (€100)’'])
def test_parenthesized_unit_repair_preserves_quoted_user_data(quoted):
    claim = 'Je opgeslagen portefeuilledoel is ' + quoted + '.'
    assert FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(claim, evidence(), {"targets": [{"setup_id": 9}]}) == claim


def test_parenthesized_unit_repair_preserves_attributed_goal_and_repairs_separate_claim():
    import json
    rows = deepcopy(evidence()); rows[0]['data']['portfolio_goal'] = 'entry (€100)'
    attributed = 'Je opgeslagen portefeuilledoel is ' + json.dumps(rows[0]['data']['portfolio_goal']) + '.'
    claim = attributed + ' De instap (€100) is opgeslagen.'
    repaired = FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(claim, rows, {"targets": [{"setup_id": 9}]})
    assert repaired.startswith(attributed + ' De instap (100)')
    assert FinnResponsesAnswerVerifier._price_relation_claim_supported(repaired, rows)


@pytest.mark.parametrize('change', ['missing_setup', 'other_setup', 'other_pair', 'other_market', 'bool_market', 'target_mismatch'])
def test_parenthesized_unit_repair_requires_selected_parent_instrument(change):
    rows = list(deepcopy(evidence())); contract = {'targets': [{'setup_id': 9}]}
    setup = next(item for item in rows if item['scope'] == 'read_active_setup')
    if change == 'missing_setup': rows.remove(setup)
    if change == 'other_setup': setup['data']['setup_id'] = 999
    if change == 'other_pair': setup['data']['pair'] = 'SOL/USDT'
    if change == 'other_market': setup['data']['market_id'] = 99
    if change == 'bool_market': setup['data']['market_id'] = True
    if change == 'target_mismatch': contract['targets'][0]['setup_id'] = 999
    claim = 'De instap (€100) is opgeslagen.'
    assert FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(claim, rows, contract) == claim


@pytest.mark.parametrize('contract', [None, {}, {'targets': []}, {'targets': [{'setup_id': True}]}, {'targets': [{'setup_id': 9}, {'setup_id': 10}]}])
def test_parenthesized_repair_requires_one_explicit_selected_target(contract):
    claim = 'De instap (€100) is opgeslagen.'
    assert FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(claim, evidence(), contract) == claim


@pytest.mark.parametrize('claim', ['De BTC/USDT instap (€100) is opgeslagen.', 'De AAPL instap (€100) is opgeslagen.', 'De SOL/USDC instap (€100) is opgeslagen.', 'De SOL/JPY instap (€100) is opgeslagen.', 'De SOL/1INCH instap (€100) is opgeslagen.'])
def test_parenthesized_repair_refuses_other_explicit_instrument(claim):
    assert FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(
        claim, evidence(), {'targets': [{'setup_id': 9}]}) == claim


@pytest.mark.parametrize('field', ['strategy', 'target'])
def test_parenthesized_repair_rejects_boolean_parent_ids_at_one(field):
    rows = list(deepcopy(evidence()))
    setup = next(item['data'] for item in rows if item['scope'] == 'read_active_setup')
    strategy = next(item['data'] for item in rows if item['scope'] == 'read_linked_strategy')
    setup['setup_id'] = strategy['setup_id'] = 1
    contract = {'targets': [{'setup_id': 1}]}
    if field == 'strategy': strategy['setup_id'] = True
    else: contract['targets'][0]['setup_id'] = True
    claim = 'De instap (€100) is opgeslagen.'
    assert FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(claim, rows, contract) == claim


@pytest.mark.parametrize('question', ['Mijn BTC/EUR-plan?', 'Mijn SOL/USDC-plan?', 'Mijn SOL/JPY-plan?', 'Mijn AAPL-plan?', 'Mijn SOL/1INCH-plan?'])
def test_parenthesized_repair_refuses_foreign_question_even_when_prose_is_generic(question):
    claim = 'De instap (€100) is opgeslagen.'
    contract = {'targets': [{'setup_id': 9}], 'question': question}
    assert FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(claim, evidence(), contract) == claim


@pytest.mark.parametrize('relation', [
    'de koers is €80 en ligt onder je instap (€100), dus je hebt nog ruimte tot het koersdoel (€120)',
    'de instap (€100) is hoger dan de koers van €80',
    'de instap (€100) biedt korting ten opzichte van de koers',
    'de instap (€100) is opgeslagen, dus koop nu',
])
def test_unit_normalization_never_launders_a_price_comparison_or_advice(relation):
    raw = 'Voor Eigen plan: ' + relation + '.'
    contract = {'question': 'Wat betekent mijn SOL/EUR-plan? Lees alleen.',
                'targets': [{'setup_id': 9, 'name': 'Eigen plan'}]}
    assert FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(raw, evidence(), contract) == raw
    prepared = SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(
        text=raw, tool_trace=({'result': {'results': list(evidence())}},),
        uses_previous_response=False, turn_contract=contract))
    answer = _minimal_read_answer(message=contract['question'], prepared=prepared, user_time_zone='Europe/Amsterdam')
    assert answer.status != 'completed' or '€100' not in answer.text
    assert relation.replace('€100', '100').replace('€120', '120') not in answer.text


def test_score_fraction_does_not_block_descriptive_unknown_unit_repair():
    raw = 'De instap (€100) is opgeslagen. De score voor SOL/EUR is 50/100.'
    fixed = FinnResponsesAnswerVerifier._repair_parenthesized_unconfirmed_units(
        raw, evidence(), {'targets': [{'setup_id': 9}]})
    assert fixed.startswith('De instap (100) is opgeslagen. De score voor SOL/EUR is 50/100.')


@pytest.mark.parametrize('clock,valid',[
    ('18 december 2026 om 14:22:22 CET',True),
    ('18 december 2026 om 13:22:22 UTC',True),
    ('14:22 CET',True),('13:22 UTC',True),
    ('18 december 2026 om 14:22:22 UTC',False),
    ('18 december 2026 om 13:22:23 UTC',False),
    ('17 december 2026 om 13:22:22 UTC',False),
])
def test_score_verification_uses_checked_at_in_its_declared_zone(clock,valid):
    diagnostics=[]
    assert current_source_moments_supported(
        f'De SOL/EUR-score is opnieuw gecontroleerd op {clock}.',evidence(),
        question='Hoe staat mijn SOL/EUR-plan?',diagnostics=diagnostics)==valid
    if not valid:assert diagnostics==['score_verification_clock_mismatch']


def test_account_answer_recovers_verified_values_without_unconfirmed_price_units():
    raw='De opgeslagen prijsniveaus zijn €100 entry, €70 stop en €120 doel, maar hun valuta is niet bevestigd.'
    prepared=SimpleNamespace(locale='nl',previous_response=None,response=SimpleNamespace(
        text=raw,tool_trace=({'result':{'results':list(evidence())}},),uses_previous_response=False,turn_contract=None))
    answer=_minimal_read_answer(message='Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan?',
        prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',answer.reason
    for value in ('€248,00','€240,00','€8,00','€10,00','Eigen plan','90–100'):
        assert value in answer.text
    assert '€100 entry' not in answer.text and '€70 stop' not in answer.text
    assert 'valuta van de opgeslagen prijsniveaus is niet bevestigd' in answer.text
    assert FinnResponsesAnswerVerifier._price_relation_claim_supported(answer.text,evidence())


def test_assetless_followup_recovers_after_wrong_utc_score_clock():
    prepared=SimpleNamespace(locale='nl',previous_response=None,response=SimpleNamespace(
        text='De score is opnieuw gecontroleerd op 18 december 2026 om 14:22:22 UTC.',
        tool_trace=({'result':{'results':list(evidence())}},),uses_previous_response=False,
        turn_contract={'targets':[dict(setup_id=9,name='Eigen plan')],
            'coach_evidence_plan':dict(topics=['setup','score'],personal_plan_advice=True)}))
    answer=_minimal_read_answer(message='En nu, is de situatie veranderd voor mijn plan?',prepared=prepared,
        user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',answer.reason
    assert '14:22:22 UTC' not in answer.text and '50' in answer.text and '90–100' in answer.text
    assert current_source_moments_supported(answer.text,evidence(),question='Mijn SOL/EUR-plan',user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('change',['live','partial_asset','unknown_valuation','inconsistent_total'])
def test_account_recovery_does_not_infer_values_from_partial_or_mixed_sources(change):
    rows=deepcopy(evidence());portfolio=rows[1]
    if change=='live':portfolio['data']['bots'][0]['is_live']=True
    if change=='partial_asset':portfolio['asset']='SOL'
    if change=='unknown_valuation':portfolio['data']['valuation_available']=False
    if change=='inconsistent_total':portfolio['data']['global']['total_equity']=999
    assert render_account_portfolio_source_fallback(question='Hoe staat mijn Paper-portefeuille?',
        evidence=rows,user_time_zone='Europe/Amsterdam') is None


def test_literal_attributed_goal_is_not_strategy_currency_authority():
    import json
    rows=deepcopy(evidence());rows[0]['data']['portfolio_goal']='Een entry van €100 overwegen.'
    attributed='Je opgeslagen portefeuilledoel is '+json.dumps(rows[0]['data']['portfolio_goal'],ensure_ascii=False)+'.'
    assert FinnResponsesAnswerVerifier._price_relation_claim_supported(attributed,rows)
    assert not FinnResponsesAnswerVerifier._price_relation_claim_supported(
        attributed+' De opgeslagen entry is €100.',rows)


def test_factual_plan_read_can_continue_into_a_fresh_coach_question():
    from backend.services.finn_v2_responses_front_door import _coaching_plan_for_question
    previous=dict(owner_user_id=7,terminal_status='completed',read_focus_is_immediate=True,
        verified_setup_subject=dict(owner_id=7,setup_id=9,name='Eigen plan'),
        turn_contract={'coach_evidence_plan':dict(topics=['setup','score','bot'],
            personal_plan_advice=False,read_tools=['read_active_setup','read_asset_scores','read_review_history'])})
    plan=_coaching_plan_for_question('En nu, is de situatie veranderd voor mijn plan?',previous,
        named_asset_count=0,read_only=True)
    assert plan and plan.personal_plan_advice and plan.topics==('setup','score')
    other=deepcopy(previous);other['verified_setup_subject']['owner_id']=8
    assert _coaching_plan_for_question('En nu, is de situatie veranderd voor mijn plan?',other,
        named_asset_count=0,read_only=True) is None


def test_account_followup_does_not_assert_an_unverified_saved_plan():
    rows=[row for row in deepcopy(evidence()) if row.get('scope') in ('read_profile','read_portfolio')]
    # Keep the aggregate, but remove every source capable of proving a saved plan.
    answer=render_account_portfolio_source_fallback(question='Hoe staat mijn Paper-portefeuille?',
        evidence=rows,user_time_zone='Europe/Amsterdam')
    assert answer
    assert 'bestaande plannen' not in answer
    assert 'Welke bot of welk plan wil je verder bekijken?' in answer


@pytest.mark.parametrize('asset',['MSFT','SPY'])
def test_legacy_instrument_alternative_is_compared_without_rebinding_bot(asset):
    from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback
    rows=deepcopy(list(evidence()))
    for row in rows:
        if row.get('asset')=='SOL':row['asset']=asset
        data=row['data']
        if data.get('symbol')=='SOL':data['symbol']=asset
        if 'pair' in data:data['pair']=f'{asset}/USD'
        if 'market_id' in data:data['market_id']=None
        if 'quote_currency' in data:data['quote_currency']='USD'
    bot=rows[1]['data']['bots'][0]
    bot.update(symbol=asset,setup_name='Eigen plan',strategy_name='Eigen strategie')
    rows[4]['data'].update(symbol=asset,pair=None)
    rows.append(dict(scope='read_saved_setup_inventory',status='completed',asset=asset,data=dict(
        complete=True,asset_filter=asset,timeframe_filter=None,setups=[
            dict(setup_id=9,name='Eigen plan',symbol=asset,market_id=None,quote_currency='USD',pair=f'{asset}/USD'),
            dict(setup_id=10,name='Alternatief',symbol=asset,market_id=None,quote_currency='USD',pair=f'{asset}/USD',
                min_benchmark_score=45,max_benchmark_score=60)])))
    rows.append(dict(scope='read_review_history',status='completed',asset=asset,data=dict(
        latest_bot_decisions=[dict(bot_id=7,symbol=asset,is_live=False,action='hold',
            safety_reason='Voorwaarden niet vervuld',created_at='2026-12-18T13:22:22+00:00')])))
    filtered=deepcopy(rows[-2]);filtered['data']['timeframe_filter']='4H'
    rows.append(filtered)
    question=f'Mijn Paper-bot 7 kocht niet. Zou jij bijkopen? Ik heb ook een ander {asset}-plan.'
    answer=render_coach_source_fallback(asset=asset,topics=('setup','bot'),evidence=tuple(rows),question=question)
    assert answer and '45–60' in answer and 'die band bestuurt deze bot niet' in answer
    from backend.services.finn_v2_coach_source_fallback import coach_source_coverage_gap
    assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(rows),
        answer='Je botplan vereist 90–100. Wacht.',question=question)=='requested_alternative_plan_missing'
    for incomplete in ('Er is een ander plan.', 'Ik kan het andere plan niet zien.', 'Alternatief is beschikbaar.'):
        assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(rows),
            answer=incomplete,question=question)=='requested_alternative_plan_missing'
    assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(rows),
        answer=answer,question=question) is None
    denied=answer+"\nWil je daarnaast het andere plan beoordelen? Bepaal welke strategie en voorwaarden daarbij horen; die zijn nu niet opgeslagen."
    assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(rows),
        answer=denied,question=question)=='saved_alternative_conditions_denied'
    assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(rows),
        answer=denied+' Overige zaken bekijken we later.',question=question)=='saved_alternative_conditions_denied'
    for denial in (
        'Voor het andere plan zijn de scorevoorwaarden niet opgeslagen.',
        'Voor het andere plan zijn extra voorwaarden niet opgeslagen; de voorwaarden zijn niet opgeslagen.',
        'Voor het andere plan zijn geen opgeslagen scorevoorwaarden.',
    ):
        bad=answer+'\n'+denial
        assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(rows),
            answer=bad,question=question)=='saved_alternative_conditions_denied'
    precise=answer+"\nVoor het andere plan zijn geen aanvullende instapvoorwaarden opgeslagen; de scoreband is wel bekend."
    assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(rows),
        answer=precise,question=question) is None
    prepared=SimpleNamespace(locale='nl',previous_response=None,response=SimpleNamespace(
        text=denied,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,
        turn_contract={'coach_evidence_plan':dict(topics=['setup','bot'],personal_plan_advice=True)}))
    repaired=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert repaired.status=='completed',repaired.reason
    assert '45–60' in repaired.text and 'die zijn nu niet opgeslagen' not in repaired.text
    import asyncio
    from dataclasses import replace
    from backend.services.finn_v2_responses_front_door import (
        FinnResponsesResult, _complete_verified_bot_plan_comparison,
    )
    proposed=FinnResponsesResult(text='Er zijn geen voorwaarden opgeslagen voor het andere plan.',
        response_id='untrusted-model',tool_trace=({'name':'get_active_plan_and_strategy','result':{'results':rows}},),
        turn_contract={'coach_evidence_plan':{'topics':['setup','score','bot']}})
    plan=SimpleNamespace(personal_plan_advice=True,topics=('setup','score','bot'))
    canonical=_complete_verified_bot_plan_comparison(proposed,message=question,coach_plan=plan,run_id='comparison',
        read_only=True,pending_operation=None,locale='nl',user_time_zone='Europe/Amsterdam')
    assert canonical.answer_kind=='factual_source' and not canonical.response_id_reusable
    assert canonical.response_id=='verified-plan-comparison-comparison'
    assert '45–60' in canonical.text and 'geen voorwaarden opgeslagen' not in canonical.text
    checked=asyncio.run(FinnResponsesAnswerVerifier().verify(message=question,result=canonical,locale='nl',
        user_time_zone='Europe/Amsterdam'))
    assert checked.status=='completed',checked.reason
    assert _complete_verified_bot_plan_comparison(proposed,message=question,coach_plan=plan,run_id='comparison',
        read_only=True,pending_operation='create_bot',locale='nl',user_time_zone='Europe/Amsterdam') is proposed
    assert _complete_verified_bot_plan_comparison(proposed,message=question,coach_plan=plan,run_id='comparison',
        read_only=False,pending_operation=None,locale='nl',user_time_zone='Europe/Amsterdam') is proposed
    forged=replace(canonical,response_id_reusable=True)
    assert asyncio.run(FinnResponsesAnswerVerifier().verify(message=question,result=forged,locale='nl',
        user_time_zone='Europe/Amsterdam')).status=='unavailable'
    mismatched=deepcopy(rows)
    mismatched[3]['data']['symbol']='BTC'
    wrong_symbol=render_coach_source_fallback(asset=asset,topics=('setup','bot'),
        evidence=tuple(mismatched),question=question)
    assert wrong_symbol is None or '45–60' not in wrong_symbol
    mismatched=deepcopy(rows)
    mismatched[3]['data']['quote_currency']='EUR'
    wrong_quote=render_coach_source_fallback(asset=asset,topics=('setup','bot'),
        evidence=tuple(mismatched),question=question)
    assert wrong_quote is None or '45–60' not in wrong_quote
    no_band=deepcopy(rows)
    for item in no_band:
        if item['scope']=='read_saved_setup_inventory':
            item['data']['setups'][1]['min_benchmark_score']=None
    partial=render_coach_source_fallback(asset=asset,topics=('setup','bot'),evidence=tuple(no_band),question=question)
    assert partial and 'Alternatief' in partial and 'geen volledige vergelijkbare scoreband' in partial
    assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(no_band),answer=partial,question=question) is None
    nameless=deepcopy(rows)
    for item in nameless:
        if item['scope']=='read_saved_setup_inventory':item['data']['setups'][1]['name']=None
    anonymous=render_coach_source_fallback(asset=asset,topics=('setup','bot'),evidence=tuple(nameless),question=question)
    assert anonymous and 'setup #10' in anonymous and '45–60' in anonymous
    assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(nameless),answer=anonymous,question=question) is None
    for invalid_id in (None,True,0,'10'):
        invalid=deepcopy(nameless)
        for item in invalid:
            if item['scope']=='read_saved_setup_inventory':item['data']['setups'][1]['setup_id']=invalid_id
        clarification=render_coach_source_fallback(asset=asset,topics=('setup','bot'),evidence=tuple(invalid),question=question)
        assert clarification and 'Welk opgeslagen plan' in clarification and 'setup #True' not in clarification
        assert coach_source_coverage_gap(asset=asset,topics=('setup','bot'),evidence=tuple(invalid),answer=clarification,question=question) is None
    rows[4]['data']['setup_id']=999
    refused=render_coach_source_fallback(asset=asset,topics=('setup','bot'),evidence=tuple(rows),question=question)
    assert refused is None or '45–60' not in refused


@pytest.mark.parametrize('asset',['BTC/EUR','SOL/USDT','MSFT/USD'])
def test_owned_position_advice_requires_the_shared_plan_sources_without_a_buy_keyword(asset):
    from backend.services.finn_v2_coach_evidence_plan import coach_evidence_plan, personal_trading_decision_request
    question=f'Hoe staat mijn {asset} Paper-positie ervoor en wat zou jij in mijn situatie doen?'
    assert personal_trading_decision_request(question,named_asset_count=1,read_only=True)
    plan=coach_evidence_plan(question,named_asset_count=1,read_only=True)
    assert plan and plan.personal_plan_advice
    assert {'read_profile','read_portfolio','read_active_setup','read_linked_strategy','read_review_history'} <= set(plan.read_tools)
    assert not personal_trading_decision_request(question,named_asset_count=1,read_only=False)
    assert not personal_trading_decision_request(f'Wat vind jij van {asset}?',named_asset_count=1,read_only=True)


def test_closed_trade_projection_does_not_erase_a_same_turn_bot_decision():
    from backend.services.finn_v2_coach_source_fallback import _rows, render_coach_source_fallback
    rows=deepcopy(list(evidence()))
    rows.append(dict(scope='read_review_history',status='completed',asset='SOL',data=dict(
        latest_bot_decisions=[dict(bot_id=7,symbol='SOL',is_live=False,action='hold',
            decision_at='2026-12-18T13:22:22+00:00',safety_reason='Voorwaarden niet vervuld')],paper_fills=[])))
    rows.append(dict(scope='read_review_history',status='completed',asset='SOL',data=dict(
        closed_trades=[],reviews_inspected=0)))
    answer=render_coach_source_fallback(asset='SOL',topics=('setup','bot'),evidence=tuple(rows),
        question='Mijn Paper-bot 7 kocht niet. Wat raad jij aan voor mijn plan?')
    assert answer and 'hold' in answer and 'Voorwaarden niet vervuld' in answer
    assert 'geen eenduidig' not in answer
    rows.append(dict(scope='read_review_history',status='completed',asset='SOL',data=dict(latest_bot_decisions=[])))
    assert _rows(tuple(rows),'read_review_history','SOL')==[dict(latest_bot_decisions=[])]


def test_outlook_summary_reuses_current_plan_decision_reads_from_the_whole_turn():
    from backend.services.finn_v2_personal_asset_outlook_answer import render_personal_asset_outlook_answer
    rows=deepcopy(list(evidence()))
    rows.append(dict(scope='read_review_history',status='completed',asset='SOL',data=dict(
        latest_bot_decisions=[dict(bot_id=7,symbol='SOL',is_live=False,action='hold',
            decision_at='2026-12-18T13:22:22+00:00',safety_reason='Voorwaarden niet vervuld')],paper_fills=[])))
    inventory=dict(scope='read_saved_setup_inventory',status='completed',asset='SOL',data=dict(
        complete=True,setups=[dict(setup_id=9,name='Eigen plan',symbol='SOL',pair='SOL/EUR',market_id=1)]))
    calls=({'name':'get_active_plan_and_strategy','result':{'results':rows}},
        {'name':'get_personal_asset_outlook','result':{
            'personal_asset_scope':dict(asset='SOL',market_scope='exact',pair='SOL/EUR'),
            'results':[rows[0],rows[1],inventory,dict(scope='read_review_history',status='completed',asset='SOL',
                data=dict(closed_trades=[]))]}})
    answer=render_personal_asset_outlook_answer(calls,asset='SOL',locale='nl',
        user_time_zone='Europe/Amsterdam',message='Mijn SOL-bot heeft niets gekocht. Is dat verstandig voor mij?')
    assert answer and 'hold' in answer and 'Voorwaarden niet vervuld' in answer
    assert 'geen eenduidig' not in answer


@pytest.mark.parametrize('asset,quote',[('SOL','EUR'),('MSFT','USD'),('SPY','USD')])
def test_score_outage_answers_buy_or_wait_with_the_known_plan_condition(asset,quote):
    from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback
    rows=deepcopy(list(evidence()))
    for row in rows:
        if row.get('asset')=='SOL':row['asset']=asset
        data=row['data']
        if data.get('symbol')=='SOL':data['symbol']=asset
        if 'pair' in data:data['pair']=f'{asset}/{quote}'
        if 'quote_currency' in data:data['quote_currency']=quote
        if 'market_id' in data and asset!='SOL':data['market_id']=None
    rows[1]['data']['bots'][0].update(symbol=asset,setup_name='Eigen plan',strategy_name='Eigen strategie')
    rows[-1].update(status='unavailable',data=dict(symbol=asset,source_status='unavailable',benchmark_score=None))
    rows.append(dict(scope='read_review_history',status='completed',asset=asset,data=dict(
        latest_bot_decisions=[dict(bot_id=7,symbol=asset,is_live=False,action='hold',
            pair=f'{asset}/{quote}',decision_at='2026-12-18T13:22:22+00:00',safety_reason='Benchmarkgegevens ontbreken')])))
    answer=render_coach_source_fallback(asset=asset,topics=('setup','score','bot'),evidence=tuple(rows),
        question=f'Mijn {asset}-bot 7 kocht niet. Zou jij nu kopen of wachten? Gebruik mijn bestaande plan.')
    assert answer and answer.startswith('Wacht met een nieuwe aankoop')
    assert f'{asset}/{quote}' in answer and '90–100' in answer and 'niet verifieerbaar' in answer
    assert 'De gelezen score is 50' not in answer and 'lees een verse' in answer


def test_assetless_owner_plan_reference_rebinds_fresh_targets_without_a_provider_cursor():
    from backend.services.finn_v2_verified_setup_reference import references_selected_setup
    from backend.services.finn_v2_turn_contract import build_turn_contract
    from backend.services.finn_v2_coach_evidence_plan import CoachEvidencePlan, coach_answer_gap
    question='En wat betekent dit voor mijn plan en bot? Waarom gebruikt hij niet die andere scoreband? Lees alleen.'
    rows=deepcopy(list(evidence()))
    rows.append(dict(scope='read_saved_setup_inventory',status='completed',asset='SOL',data=dict(
        complete=True,setups=[dict(setup_id=9,name='Eigen plan',symbol='SOL',pair='SOL/EUR'),
                              dict(setup_id=10,name='Ander plan',symbol='SOL',pair='SOL/EUR')])) )
    trace=({'result':{'results':rows}},)
    previous=dict(owner_id=7,setup_id=9,name='Eigen plan',symbol='SOL')
    assert references_selected_setup(question,'SOL')
    contract=build_turn_contract(message=question,tool_trace=trace,previous_subject=previous,
        previous_contract={'targets':[]})
    assert [target['setup_id'] for target in contract['targets']]==[9]
    for shifted in ('En is mijn andere plan beter?', 'En wat betekent BTC/EUR voor mijn plan?'):
        assert not references_selected_setup(shifted,'SOL')
        assert build_turn_contract(message=shifted,tool_trace=trace,previous_subject=previous,
            previous_contract={'targets':[]})['targets']==[]
    plan=CoachEvidencePlan(topics=('setup','score'),read_tools=(),next_step_required=True,personal_plan_advice=True)
    assert coach_answer_gap(plan,'Je plan en benchmarkscore zijn bekend. Houd voor deze bot de 90–100-band aan.') is None
    assert coach_answer_gap(plan,'Je plan en benchmarkscore zijn bekend. Houd moed.')=='coach_plan_check_missing'


def test_immediate_bot_plan_lineage_followup_requires_sources_not_trade_advice():
    from backend.services.finn_v2_responses_front_door import _coaching_plan_for_question
    previous=dict(owner_user_id=7,terminal_status='completed',read_focus_is_immediate=True,
        verified_setup_subject=dict(owner_id=7,setup_id=9,name='Eigen plan'),
        turn_contract={'coach_evidence_plan':dict(topics=['setup','score','bot'],
            personal_plan_advice=True,read_tools=['read_active_setup','read_asset_scores','read_review_history'])})
    question='En wat betekent dit voor mijn plan en bot? Waarom gebruikt hij niet die andere scoreband? Lees alleen.'
    plan=_coaching_plan_for_question(question,previous,named_asset_count=0,read_only=True)
    assert plan and not plan.personal_plan_advice and not plan.next_step_required
    assert plan.topics == ('setup','score','bot')
    assert 'read_review_history' in plan.read_tools
    advice=_coaching_plan_for_question('En moet ik nu bijkopen of wachten volgens mijn plan?',
        previous,named_asset_count=0,read_only=True)
    assert advice and advice.personal_plan_advice and advice.next_step_required

    mixed=_coaching_plan_for_question(question+' Moet ik bijkopen of mijn plan aanpassen?',
        previous,named_asset_count=0,read_only=True)
    assert mixed and mixed.personal_plan_advice and mixed.next_step_required

    for advice_question in (
        'Waarom gebruikt mijn bot deze setup, en wat is nu de volgende stap voor mijn plan?',
        'Waarom gebruikt mijn bot deze setup, en is instappen verstandig?',
    ):
        mixed=_coaching_plan_for_question(advice_question,previous,named_asset_count=0,read_only=True)
        assert mixed and mixed.personal_plan_advice and mixed.next_step_required


def test_requested_current_value_and_cost_cannot_be_omitted_from_cash_answer():
    from backend.services.finn_v2_coach_source_fallback import coach_source_coverage_gap
    rows=deepcopy(evidence()); rows[1]['data']['bots'][0]['valuation_available']=True
    question='Wat zijn mijn SOL-positiewaarde en kostprijs?'
    answer='Positie: 0,1 SOL. Botkas: €240,00.'
    def gap(text):
        return coach_source_coverage_gap(asset='SOL',topics=('portfolio',),evidence=rows,
                                         answer=text,question=question)
    assert gap(answer)=='paper_bot_position_value_eur_missing'
    answer+=' Positiewaarde: €8,00.'
    assert gap(answer)=='paper_bot_invested_eur_missing'
    assert gap(answer+' Kostprijs: €10,00.') is None


def test_unknown_current_valuation_is_explicit_not_a_zero_or_omission():
    from backend.services.finn_v2_coach_source_fallback import coach_source_coverage_gap
    rows=deepcopy(evidence()); rows[1]['data']['bots'][0]['valuation_available']=False
    question='Wat is mijn SOL-positiewaarde?'
    answer='Positie: 0,1 SOL. Botkas: €240,00. Positiewaarde: €0,00.'
    assert coach_source_coverage_gap(asset='SOL',topics=('portfolio',),evidence=rows,
        answer=answer,question=question)=='paper_bot_position_value_eur_unavailable_unspecified'
    assert coach_source_coverage_gap(asset='SOL',topics=('portfolio',),evidence=rows,
        answer='Positie: 0,1 SOL. Botkas: €240,00. Positiewaarde niet beschikbaar.',question=question) is None
