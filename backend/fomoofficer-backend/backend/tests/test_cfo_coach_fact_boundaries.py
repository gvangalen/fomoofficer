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
                price_as_of='2026-12-18T13:20:00+00:00',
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


def selected_choice_evidence():
    # Literal-name recovery proves uniqueness against the complete owner inventory.
    # Keep unrelated generic account/price fixtures unchanged.
    rows = list(deepcopy(evidence()))
    setup = next(row['data'] for row in rows if row['scope'] == 'read_active_setup')
    rows.append(dict(scope='read_saved_setup_inventory',status='completed',asset=None,
        data=dict(complete=True,asset_filter=None,quote_currency_filter=None,timeframe_filter=None,
            setup_count=1,setups=[deepcopy(setup)])))
    return rows


def selected_choice_contract():
    return {'question': 'Eigen plan', 'targets': [{'setup_id': 9, 'name': 'Eigen plan',
            'evidence': {'symbol': 'SOL'}}]}


def selected_choice_recovery(rows=None, contract=None, question='Eigen plan'):
    from backend.services.finn_v2_coach_source_fallback import render_selected_setup_read_recovery
    return render_selected_setup_read_recovery(question=question,
        evidence=selected_choice_evidence() if rows is None else rows,
        contract=selected_choice_contract() if contract is None else contract,
        user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('raw', [
    'De opgeslagen instap (€100), stop (€70) en doel (€120) hebben geen bevestigde prijsvaluta.',
    'Voor Eigen plan: de koers is €80 en ligt onder je instap (€100), dus je hebt nog ruimte tot het koersdoel (€120).',
    'De instap (€100) is opgeslagen. De koers van €80 ligt daaronder.',
    'De instap (€100) is opgeslagen. De koers is €80 en ligt onder de instap.',
    'De instap (€100) is hoger dan de koers van €80.',
    'De instap (€100) biedt korting ten opzichte van de koers.',
    'De instap (€100) is opgeslagen, dus koop nu.',
])
def test_selected_setup_recovery_rebuilds_facts_without_reusing_unsafe_model_relations(raw):
    prepared = SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(
        text=raw, tool_trace=({'result': {'results': selected_choice_evidence()}},),
        uses_previous_response=False, turn_contract=selected_choice_contract()))
    answer = _minimal_read_answer(message='Eigen plan', prepared=prepared, user_time_zone='Europe/Amsterdam')
    assert answer.status == 'completed', answer.reason
    for known in ('Eigen plan', '90–100', '50', 'valuta van de opgeslagen prijsniveaus is niet bevestigd'):
        assert known in answer.text
    for unsupported in ('€100', '€70', '€120', 'daaronder', 'korting', 'koop nu', 'ligt onder de instap'):
        assert unsupported not in answer.text
    assert FinnResponsesAnswerVerifier._price_relation_claim_supported(answer.text, evidence())


@pytest.mark.parametrize('change', ['missing_setup','other_setup','other_pair','other_market','bool_market',
    'missing_strategy','other_strategy_parent','bool_strategy_parent','conflicting_strategy','not_completed'])
def test_selected_setup_recovery_requires_exact_completed_parent_and_instrument(change):
    rows = selected_choice_evidence()
    assert selected_choice_recovery(rows)  # Prove the prerequisite before each safety mutation.
    setup = next(item for item in rows if item['scope'] == 'read_active_setup')
    strategy = next(item for item in rows if item['scope'] == 'read_linked_strategy')
    if change == 'missing_setup': rows.remove(setup)
    if change == 'other_setup': setup['data']['setup_id'] = 999
    if change == 'other_pair': strategy['data']['pair'] = 'SOL/USDT'
    if change == 'other_market': strategy['data']['market_id'] = 99
    if change == 'bool_market': setup['data']['market_id'] = True
    if change == 'missing_strategy': rows.remove(strategy)
    if change == 'other_strategy_parent': strategy['data']['setup_id'] = 999
    if change == 'bool_strategy_parent': strategy['data']['setup_id'] = True
    if change == 'conflicting_strategy':
        other = deepcopy(strategy); other['data']['entry'] = 999; rows.append(other)
    if change == 'not_completed': strategy['status'] = 'unavailable'
    assert selected_choice_recovery(rows) is None


@pytest.mark.parametrize('contract', [{}, {'targets': []}, {'targets': [{'setup_id': True}]},
    {'targets': [{'setup_id': 9}, {'setup_id': 10}]},
    {'question': 'Mijn BTC/EUR-plan?', 'targets': [{'setup_id': 9, 'name': 'Eigen plan', 'evidence': {'symbol': 'SOL'}}]}])
def test_selected_setup_recovery_requires_one_exact_current_name_choice(contract):
    assert selected_choice_recovery(contract=contract) is None


@pytest.mark.parametrize('question', ['Mijn BTC/EUR-plan?', 'Mijn SOL/USDC-plan?', 'Mijn SOL/JPY-plan?', 'Mijn SOL/1INCH-plan?', 'Mijn AAPL-plan?'])
def test_selected_setup_recovery_does_not_replace_another_instrument_question(question):
    assert selected_choice_recovery(question=question) is None


@pytest.mark.parametrize('goal', ['entry (€100)', '“entry (€100)”', 'instap (€100) is opgeslagen. De koers ligt daaronder.'])
def test_recovery_does_not_transform_or_reinterpret_quoted_profile_data(goal):
    rows = selected_choice_evidence(); rows[0]['data']['portfolio_goal'] = goal
    original = deepcopy(rows[0]['data'])
    answer = selected_choice_recovery(rows)
    assert answer and '€100' not in answer
    assert rows[0]['data'] == original



@pytest.mark.parametrize('asset,quote,market', [('BTC','EUR',2),('SOL','USDT',3),('AAPL','USD',None),('SPY','USD',None)])
def test_selected_setup_source_recovery_uses_catalog_identity_not_a_hardcoded_asset(asset,quote,market):
    rows = selected_choice_evidence()
    for item in rows:
        if item.get('asset') == 'SOL': item['asset'] = asset
        row = item['data']
        if 'symbol' in row: row['symbol'] = asset
        if 'pair' in row: row['pair'] = f'{asset}/{quote}'
        if 'quote_currency' in row: row['quote_currency'] = quote
        if 'market_id' in row: row['market_id'] = market
    next(item['data'] for item in rows if item['scope'] == 'read_saved_setup_inventory')['setups'] = [
        deepcopy(next(item['data'] for item in rows if item['scope'] == 'read_active_setup'))]
    contract = selected_choice_contract(); contract['targets'][0]['evidence']['symbol'] = asset
    answer = selected_choice_recovery(rows,contract)
    assert answer and f'{asset}/{quote}' in answer and '50' in answer


def calendar_choice_evidence():
    rows = selected_choice_evidence()
    setup = next(item['data'] for item in rows if item['scope'] == 'read_active_setup')
    setup.update(min_benchmark_score=None,max_benchmark_score=None,dca_trigger_mode='calendar',dca_frequency='daily',
        saved_market_condition={'kind':'none','effect':'no_score_filter','purchase_guaranteed':False})
    next(item['data'] for item in rows if item['scope'] == 'read_saved_setup_inventory')['setups'] = [deepcopy(setup)]
    strategy = next(item['data'] for item in rows if item['scope'] == 'read_linked_strategy')
    strategy.update(base_amount=10,currency='EUR',execution_mode='fixed')
    next(item['data'] for item in rows if item['scope'] == 'read_linked_bot').update(symbol='SOL',quote_currency='EUR')
    rows.append(dict(scope='read_bot_status',status='completed',asset='SOL',data=dict(
        bot_id=7,is_live=False,operational_status='paused',read_at='2026-12-18T13:22:22+00:00',
        latest_decision=dict(action='hold',decision_at='2026-12-18T13:00:00+00:00',
            decision_reason='Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.'))))
    return rows


def test_calendar_choice_recovery_preserves_known_amount_schedule_bot_reason_and_separate_clocks():
    rows = calendar_choice_evidence(); answer = selected_choice_recovery(rows)
    for fact in ('geen opgeslagen scorefilter','dagelijkse planning','10 EUR','gepauzeerd','hold',
                 '14:22:22 CET','14:00:00 CET','setupvoorwaarden','niet een gevulde order'):
        assert fact in answer
    assert '€100' not in answer and 'vergelijk de gelezen benchmark met de voorwaarden' not in answer
    assert current_source_moments_supported(answer,rows,question='Eigen plan',typed_recovery=True,user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('change',['other_bot','live','bool_bot','conflicting_status'])
def test_calendar_choice_does_not_inherit_foreign_or_conflicting_bot_status(change):
    rows = calendar_choice_evidence()
    assert selected_choice_recovery(rows)
    status = rows[-1]
    if change == 'other_bot': status['data']['bot_id'] = 999
    if change == 'live': status['data']['is_live'] = True
    if change == 'bool_bot': status['data']['bot_id'] = True
    if change == 'conflicting_status':
        other=deepcopy(status);other['data']['operational_status']='active';rows.append(other)
    answer = selected_choice_recovery(rows)
    assert answer and 'gepauzeerd' not in answer and 'hold op' not in answer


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


@pytest.mark.parametrize('draft', [
    'De score is opnieuw gecontroleerd op 18 december 2026 om 14:22:22 UTC.',
    'De benchmarkscore voor SOL/EUR is 50. De metingen eronder dateren van 18 december 2026 om 14:02:08 UTC. De oudste indicatorbron is van 18 december 2026 om 14:02:08 CET.',
])
def test_assetless_followup_recovers_after_wrong_utc_score_clock(draft):
    prepared=SimpleNamespace(locale='nl',previous_response=None,response=SimpleNamespace(
        text=draft,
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


def current_strategy_readback_fixture(asset='BTC',pair=None,market=None,currency='EUR'):
    setup=dict(setup_id=91,name='Actueel ouderplan',symbol=asset,pair=pair,
               quote_currency=pair.split('/')[1] if pair else None,market_id=market)
    strategy=dict(strategy_id=92,setup_id=91,name='Huidige strategie',symbol=asset,pair=pair,
        quote_currency=setup['quote_currency'],market_id=market,base_amount=120,currency=currency,
        entry=100,stop_loss=90,targets=[130],price_currency=None,price_currency_status='unconfirmed')
    rows=(dict(scope='read_active_setup',status='completed',data=setup),
          dict(scope='read_linked_strategy',status='completed',data=strategy))
    contract={'targets':[dict(setup_id=91,name=setup['name'],evidence={'symbol':asset})],
              'answer_type':'explain','question':'Wat heb je zojuist veranderd en wat bleef gelijk? Controleer de opgeslagen strategie.'}
    return rows,contract


@pytest.mark.parametrize('asset,pair,market',[('BTC',None,None),('SOL','SOL/USDT',2),('AAPL','AAPL/USD',None),('SPY','SPY/USD',None)])
@pytest.mark.parametrize('currency',['EUR','USD','USDT'])
def test_current_strategy_readback_keeps_saved_amount_without_inventing_level_units_or_change_history(asset,pair,market,currency):
    rows,contract=current_strategy_readback_fixture(asset,pair,market,currency)
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,
        recent_action_result={'owner_user_id':999,'operation_id':'update_strategy','entity_id':'999','result_status':'succeeded','canonical_entity':{'base_amount':1}},
        response=SimpleNamespace(text='De instap (€100) en stop (€90) bleven gelijk.',
            tool_trace=({'result':{'results':list(rows)}},),turn_contract=contract,uses_previous_response=False))
    answer=_minimal_read_answer(message=contract['question'],prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',answer.reason
    assert f'120 {currency}' in answer.text and 'Huidige strategie' in answer.text and 'Actueel ouderplan' in answer.text
    assert 'instap 100' in answer.text and 'stop 90' in answer.text and 'doelen 130' in answer.text
    assert '€100' not in answer.text and '€90' not in answer.text and 'bleven gelijk' not in answer.text
    assert '1 naar 120' not in answer.text and 'eerdere configuratie nodig' in answer.text
    assert answer.text.startswith('Uit deze actuele uitlezing kan ik niet vaststellen of en welke strategie zojuist is gewijzigd.')
    assert 'valuta van deze prijsniveaus is niet bevestigd' in answer.text


@pytest.mark.parametrize('change',['missing_setup','missing_strategy','unavailable','other_parent','wrong_symbol','wrong_pair','wrong_quote','wrong_market',
    'bool_parent','bool_strategy','bool_market','other_target','empty_target','multiple_targets','conflicting_read','invalid_amount','unknown_currency'])
def test_current_strategy_readback_refuses_missing_or_ambiguous_owned_configuration(change):
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2);rows=list(deepcopy(rows))
    setup=rows[0]['data'];strategy=rows[1]['data']
    if change=='missing_setup':rows.pop(0)
    if change=='missing_strategy':rows.pop(1)
    if change=='unavailable':rows[1]['status']='unavailable'
    if change=='other_parent':strategy['setup_id']=999
    if change=='wrong_symbol':strategy['symbol']='ETH'
    if change=='wrong_pair':strategy['pair']='SOL/USDT'
    if change=='wrong_quote':strategy['quote_currency']='USDT'
    if change=='wrong_market':strategy['market_id']=3
    if change=='bool_parent':strategy['setup_id']=True
    if change=='bool_strategy':strategy['strategy_id']=True
    if change=='bool_market':setup['market_id']=strategy['market_id']=True
    if change=='other_target':contract['targets'][0]['setup_id']=999
    if change=='empty_target':contract['targets']=[]
    if change=='multiple_targets':contract['targets'].append(deepcopy(contract['targets'][0]))
    if change=='conflicting_read':
        other=deepcopy(rows[1]);other['data']['base_amount']=999;rows.append(other)
    if change=='invalid_amount':strategy['base_amount']='NaN'
    if change=='unknown_currency':strategy['currency']=None
    assert render_strategy_configuration_source_readback(question=contract['question'],evidence=rows,contract=contract) is None


@pytest.mark.parametrize('question',['Wat is de basisinleg van mijn ETH/EUR-strategie?',
    'Wat is de basisinleg van mijn SOL/USDT-strategie?','Wat is het tijdframe van de opgeslagen strategie?',
    'Past mijn opgeslagen strategie bij mijn risicoprofiel?','Moet ik nu kopen met mijn strategie?',
    'Werk mijn strategie bij en zet de basisinleg op 500.'])
def test_strategy_readback_does_not_replace_other_instrument_advice_or_mutation_question(question):
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    assert render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract) is None


def test_current_amount_question_does_not_recite_unasked_price_levels():
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture()
    answer=render_strategy_configuration_source_readback(question='Wat is de huidige basisinleg van mijn strategie?',evidence=rows,contract=contract)
    assert '120 EUR' in answer and 'instap' not in answer and 'doelen' not in answer
    assert 'zojuist' not in answer and 'gewijzigd' not in answer


def test_style_question_still_explains_fresh_profile_and_plan_when_model_promotes_old_score():
    from backend.tests.test_cfo_score_temporality import score_evidence
    rows=list(deepcopy(evidence()))
    setup=next(item['data'] for item in rows if item['scope']=='read_active_setup')
    inventory=dict(scope='read_saved_setup_inventory',status='completed',asset='SOL',data=dict(
        complete=True,asset_filter='SOL',quote_currency_filter='EUR',timeframe_filter=None,setup_count=1,setups=[setup]))
    current=[item for item in rows if item['scope'] in {'read_profile','read_portfolio'}]+[inventory]
    contract={'question':'Waarom past dat bij mijn voorzichtige handelsstijl?','answer_type':'explain',
        'targets':[{'setup_id':9,'name':'Eigen plan','evidence':{'symbol':'SOL'},'asset_alias_unique':True}]}
    prior_trace=({'result':{'results':list(score_evidence(pair='SOL/EUR'))}},)
    previous=dict(terminal_status='completed',tool_trace=prior_trace,turn_contract=contract,
        user_message='Wat betekent mijn SOL/EUR-plan?',answer='De laatst beschikbare score was 41,7.')
    prepared=SimpleNamespace(locale='nl',previous_response=previous,response=SimpleNamespace(
        text='De actuele SOL/EUR-score is 41,7 en je profiel past daar goed bij.',
        tool_trace=({'result':{'results':current}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=contract['question'],prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',answer.reason
    assert 'Eigen plan' in answer.text and '90–100' in answer.text
    assert 'profiel' in answer.text and 'actuele SOL/EUR-score is 41,7' not in answer.text
    assert not answer.text.startswith('Wil je de laatst beschikbare score')


@pytest.mark.parametrize('kind', ['explicit_id','explicit_id_label','explicit_id_hash','focused_id','boolean_focus',
    'string_focus','target_id','target_evidence_id','focused_parent','excluded_pair','excluded_separate',
    'positive_and_excluded_pair','unbound_excluded_pair'])
def test_current_strategy_readback_cannot_cross_requested_identity_or_pair_exclusion(kind):
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    rows=list(deepcopy(rows))
    question='Wat is de huidige basisinleg van mijn strategie?'
    if kind=='explicit_id':question='Wat is de huidige basisinleg van mijn strategie 999?'
    if kind=='explicit_id_label':question='Wat is de huidige basisinleg van mijn strategie ID: 999?'
    if kind=='explicit_id_hash':question='Wat is de huidige basisinleg van mijn strategie #999?'
    if kind=='focused_id':contract['focused_strategy_id']=999
    if kind=='boolean_focus':contract['focused_strategy_id']=True
    if kind=='string_focus':contract['focused_strategy_id']='92'
    if kind=='target_id':contract['targets'][0]['strategy_id']=999
    if kind=='target_evidence_id':contract['targets'][0]['evidence']['strategy_id']=999
    if kind=='focused_parent':contract['focused_setup_id']=999
    if kind=='excluded_pair':question='Wat is de huidige basisinleg van mijn strategie, niet SOL/EUR?'
    if kind=='excluded_separate':question='Wat is de huidige basisinleg van mijn strategie? Niet SOL/EUR.'
    if kind=='positive_and_excluded_pair':question='Wat is de huidige basisinleg van mijn SOL/EUR-strategie, niet SOL/EUR?'
    if kind=='unbound_excluded_pair':
        question='Wat is de huidige basisinleg van mijn strategie, niet SOL/EUR?'
        for row in rows:
            row['data']['pair']=row['data']['quote_currency']=row['data']['market_id']=None
    contract['question']=question
    assert render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract) is None
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text='De instap (€100) is opgeslagen.',uses_previous_response=False,
        tool_trace=({'result':{'results':rows}},),turn_contract=contract))
    answer=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.reason != 'saved_strategy_current_readback'
    assert 'Huidige strategie' not in answer.text


@pytest.mark.parametrize('question', ['Wat is de huidige basisinleg van mijn strategie 92?',
    'Wat is de huidige basisinleg van mijn strategie ID: 92?',
    'Wat is de huidige basisinleg van mijn strategie #92?'])
def test_current_strategy_readback_accepts_matching_explicit_and_focused_identity(question):
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    contract.update(question=question,focused_setup_id=91,focused_strategy_id=92)
    contract['targets'][0]['strategy_id']=92
    assert '120 EUR' in render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract)


@pytest.mark.parametrize('reference', ['“Andere strategie”','Andere strategie',"'Andere strategie'",
    'genaamd Andere strategie','met de naam “Andere strategie”'])
def test_current_strategy_readback_refuses_a_different_explicit_strategy_name(reference):
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    question=f'Wat is de huidige basisinleg van mijn strategie {reference}?'
    contract['question']=question
    assert render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract) is None
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text='De instap (€100) is opgeslagen.',uses_previous_response=False,
        tool_trace=({'result':{'results':rows}},),turn_contract=contract))
    answer=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.reason != 'saved_strategy_current_readback'
    assert 'Huidige strategie' not in answer.text


@pytest.mark.parametrize('reference', ['“Huidige strategie”','Huidige strategie',
    'genaamd Huidige strategie','met de naam “Huidige strategie”'])
def test_current_strategy_readback_accepts_the_exact_current_strategy_name(reference):
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    question=f'Wat is de huidige basisinleg van mijn strategie {reference}?'
    contract['question']=question
    assert '120 EUR' in render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract)


@pytest.mark.parametrize('name', ['Huidige strategie!','Huidige strategie.','Huidige strategie;','Huidige strategie?',
    'Huidige strategie:'])
def test_current_strategy_readback_preserves_punctuation_inside_explicit_quoted_identity(name):
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    question=f'Wat is de huidige basisinleg van mijn strategie “{name}”?'
    contract['question']=question
    assert render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract) is None
    rows=list(deepcopy(rows));rows[1]['data']['name']=name
    assert '120 EUR' in render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract)


def test_current_strategy_readback_does_not_normalize_away_contract_name_punctuation():
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    contract['focused_strategy_name']='Huidige strategie!'
    assert render_strategy_configuration_source_readback(question='Wat is de huidige basisinleg van mijn strategie?',
        evidence=rows,contract=contract) is None


@pytest.mark.parametrize('question', [
    'Wat is de huidige basisinleg van mijn ‘Andere strategie’?',
    'Wat is de huidige basisinleg van mijn strategie? Ik bedoel ‘Andere strategie’.',
    'Wat is de huidige basisinleg van mijn Andere strategie?',
    'Wat is de huidige basisinleg van mijn strategie? Ik bedoel Andere strategie.',
])
def test_current_strategy_readback_does_not_ignore_possessive_names_or_separate_corrections(question):
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    contract.update(question=question,focused_strategy_id=92)
    assert render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract) is None
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text='De instap (€100) is opgeslagen.',uses_previous_response=False,
        tool_trace=({'result':{'results':rows}},),turn_contract=contract))
    answer=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.reason != 'saved_strategy_current_readback'
    assert 'Huidige strategie' not in answer.text


def test_current_strategy_readback_accepts_the_exact_quoted_possessive_subject():
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    question='Wat is de huidige basisinleg van mijn ‘Huidige strategie’?'
    contract['question']=question
    assert '120 EUR' in render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract)


@pytest.mark.parametrize('question', [
    'Wat is de huidige basisinleg van mijn andere opgeslagen strategie?',
    'Wat is de huidige basisinleg van mijn strategie? De naam is Andere opgeslagen strategie.',
    'Wat is de huidige basisinleg van mijn onbekende huidige strategie?',
    'Wat is de huidige basisinleg van mijn strategie? Gebruik een andere naam.',
])
def test_current_strategy_readback_requires_the_entire_request_reference_to_be_understood(question):
    from backend.services.finn_v2_guided_read_scope import render_strategy_configuration_source_readback
    rows,contract=current_strategy_readback_fixture('SOL','SOL/EUR',2)
    contract.update(question=question,focused_strategy_id=92)
    assert render_strategy_configuration_source_readback(question=question,evidence=rows,contract=contract) is None
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text='De instap (€100) is opgeslagen.',uses_previous_response=False,
        tool_trace=({'result':{'results':rows}},),turn_contract=contract))
    answer=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.reason != 'saved_strategy_current_readback'
    assert 'Huidige strategie' not in answer.text


@pytest.mark.parametrize('message,accepted',[
    ('Apple is vandaag goedkoper, maar mijn Paper-bot 77 koopt niet.',False),
    ('Mijn budget is $100 voor AAPL.',False),
    ('Ik bedoel een koers van $100 voor AAPL.',True),
    ('Ik bedoel een koers van 100 USD voor AAPL.',True),
    ('Ik bedoel een koers van €100 voor AAPL.',False),
    ('Ik bedoel een koers van $60 voor AAPL.',False),
    ('De koers is onbekend; mijn budget is $100.',False),
    ('De koers is onbekend. Reserveer $100.',False),
    ('De koers is -$100 voor AAPL.',False),
])
def test_numeric_comparison_cannot_invent_a_user_price_from_qualitative_price_or_budget(message,accepted):
    quote=({'scope':'read_market_snapshot','status':'completed','data':dict(symbol='AAPL',pair=None,market_id=None,quote_currency='USD',price=80)},)
    assert FinnResponsesAnswerVerifier._price_relation_claim_supported('De AAPL-quote was $80; dat is lager dan je zegt.',quote,user_message=message) is accepted


def test_bad_user_price_attribution_reuses_current_personal_coach_sources():
    rows=evidence()
    draft='De quote is €80; dat is lager dan je zegt. Je moet dus bijkopen.'
    from backend.tests.test_cfo_ordinary_source_recovery import current_rows,contract
    q='Wat zou jij doen met mijn SOL/EUR-plan? Lees alleen.'
    rows=current_rows();c=contract(q)
    prepared=SimpleNamespace(response=SimpleNamespace(text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=c),previous_response=None,locale='nl',proposal_analysis=None)
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',answer.reason
    assert 'lager dan je zegt' not in answer.text
    assert 'Eigen plan' in answer.text and '90–100' in answer.text


@pytest.mark.parametrize('user_price,accepted',[('0.00000010',True),('0,00000010',True),('0.00000006',False),('80,000',False)])
def test_user_quote_comparison_preserves_fractional_crypto_price_precision(user_price,accepted):
    quote=({'scope':'read_market_snapshot','status':'completed','data':dict(symbol='BTC',pair='BTC/USDT',market_id=3,quote_currency='USDT',price='0.00000008')},)
    assert FinnResponsesAnswerVerifier._price_relation_claim_supported('De BTC/USDT-koers is 0.00000008 USDT; dat is lager dan je zegt.',quote,user_message=f'De BTC/USDT-koers is {user_price} USDT.') is accepted


@pytest.mark.parametrize('message,answer',[
    ('MSFT koers is $100. Wat vind je van AAPL?','De AAPL-quote is $80; dat is lager dan je zegt.'),
    ('Wat is mijn BTC/EUR-positie? De ETH/EUR-prijs is €80.','De BTC/EUR-koers is €50; dat is lager dan je zegt.'),
    ('Wat is BTC/USDT? De BTC-prijs is €80.','De BTC/EUR-koers is €50; dat is lager dan je zegt.'),
    ('De AAPL-koers is $90.','De AAPL-quote is $100; dat is lager dan je zegt.'),
    ('De BTC/USDT-koers is USDT 1e-8.','De BTC/USDT-koers is $0.00000008; dat is lager dan je zegt.'),
    ('De BTC/USDT-koers is 100 USDTX.','De BTC/USDT-koers is 0.00000008 USDT; dat is lager dan je zegt.'),
])
def test_user_price_comparison_never_borrows_another_instrument_or_unmatched_answer_value(message,answer):
    quote=({'scope':'read_market_snapshot','status':'completed','data':dict(symbol='AAPL',pair=None,market_id=None,quote_currency='USD',price=80)},
        {'scope':'read_market_snapshot','status':'completed','data':dict(symbol='BTC',pair='BTC/EUR',market_id=2,quote_currency='EUR',price=50)},
        {'scope':'read_market_snapshot','status':'completed','data':dict(symbol='BTC',pair='BTC/USDT',market_id=3,quote_currency='USDT',price='0.00000008')})
    assert not FinnResponsesAnswerVerifier._price_relation_claim_supported(answer,quote,user_message=message)


@pytest.mark.parametrize('message,answer',[
    ('De AAPL-koers is $1 000.','De AAPL-koers is $80; dat is hoger dan je zegt.'),
    ('De AAPL-koers is 1\u202f200 USD.','De AAPL-koers is $80; dat is lager dan je zegt.'),
    ('De AAPL-prijs is $90.','De AAPL-quote is $80. De koers is $100; dat is lager dan je zegt.'),
    ('De AAPL-prijs is $90.','De AAPL-quote is $80; 100 is lager dan je zegt.'),
])
def test_user_comparison_cannot_borrow_a_price_from_another_clause_or_partial_group(message,answer):
    quote=({'scope':'read_market_snapshot','status':'completed','data':dict(symbol='AAPL',pair=None,market_id=None,quote_currency='USD',price=80)},)
    assert not FinnResponsesAnswerVerifier._price_relation_claim_supported(answer,quote,user_message=message)


@pytest.mark.parametrize('message,answer',[
    ('De AAPL-prijs is $90.','De AAPL-quote is $80; dat is lager dan je zegt. De AAPL/EUR-koers is €70; dat is ook lager dan je zegt.'),
    ('De AAPL-prijs is $90.','De AAPL-quote is $80; dat is lager dan je zegt. AAPL is $100; dat is lager dan je zegt.'),
    ('De AAPL-prijs is niet $100 maar $70.','De AAPL-quote is $80; dat is lager dan je zegt.'),
    ('De AAPL-prijs is $100. Nee, die is $70.','De AAPL-quote is $80; dat is lager dan je zegt.'),
])
def test_every_user_and_answer_price_proposition_must_be_fully_bound(message,answer):
    quote=({'scope':'read_market_snapshot','status':'completed','data':dict(symbol='AAPL',pair=None,market_id=None,quote_currency='USD',price=80)},)
    assert not FinnResponsesAnswerVerifier._price_relation_claim_supported(answer,quote,user_message=message)


@pytest.mark.parametrize('bad',[None,'two_plans','filtered','other_parent','other_quote','other_bot','other_strategy','conflicting_inventory','bool_count','bool_parent','child_parent','named_plan','explicit_bot','two_bots','implicit_correction','renamed_correction','use_other','excluded_plan'])
def test_account_inventory_plan_is_named_without_inventing_unread_score_or_decision(bad):
    rows=selected_choice_evidence()
    rows=[row for row in rows if row['scope'] in {'read_profile','read_portfolio','read_saved_setup_inventory'}]
    inventory=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')
    setup=inventory['setups'][0]
    setup.update(linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],linked_strategies=[dict(strategy_id=11)])
    if bad=='two_plans':inventory['setups'].append(dict(setup,setup_id=10,name='Andere setup'));inventory['setup_count']=2
    if bad=='filtered':inventory['asset_filter']='SOL'
    if bad=='other_parent':setup['setup_id']=999
    if bad=='other_quote':setup.update(pair='SOL/USDT',quote_currency='USDT')
    if bad=='other_bot':setup['linked_bots'][0]['bot_id']=999
    if bad=='other_strategy':setup['linked_strategies'][0]['strategy_id']=999
    if bad=='conflicting_inventory':
        other=deepcopy(rows[-1]);other['data']['setups'][0]['name']='Ander plan';rows.append(other)
    if bad=='bool_count':inventory['setup_count']=True
    if bad=='bool_parent':setup['setup_id']=True
    if bad=='child_parent':setup['linked_bots'][0]['setup_id']=999
    if bad=='two_bots':rows[1]['data']['bots'].append(dict(rows[1]['data']['bots'][0],bot_id=8))
    q='Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan?'
    if bad=='named_plan':q=q.replace('handelsplan','plan groei')
    if bad=='explicit_bot':q+=' Ik bedoel bot 999.'
    if bad=='implicit_correction':q+=' Ik bedoel Groei.'
    if bad=='renamed_correction':q+=' Het heet Groei.'
    if bad=='use_other':q+=' Gebruik daarvoor Groei.'
    if bad=='excluded_plan':q+=' Niet dit plan.'
    answer=render_account_portfolio_source_fallback(question=q,evidence=rows,user_time_zone='Europe/Amsterdam')
    assert answer and '€248,00' in answer and 'vooral in kas' in answer
    if bad:
        assert 'gelezen planinventaris' not in answer
    else:
        assert 'Eigen plan' in answer and 'SOL/EUR' in answer and '90–100' in answer
        assert 'gelezen planinventaris' in answer
        assert 'actuele score en het botbesluit' in answer and 'ontbreken in deze uitlezing' in answer
        assert 'Wil je eerst' not in answer
        assert 'score is 50' not in answer and 'hold' not in answer


@pytest.mark.parametrize('mentions_name',[False,True])
@pytest.mark.parametrize('score_read',[False,True])
def test_generic_account_answer_uses_the_known_inventory_plan_in_the_full_controller(mentions_name,score_read):
    rows=selected_choice_evidence()
    rows=[row for row in rows if row['scope'] in {'read_profile','read_portfolio','read_saved_setup_inventory'}]
    setup=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['setups'][0]
    setup.update(linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],linked_strategies=[dict(strategy_id=11)])
    if score_read:rows.append(deepcopy(next(row for row in evidence() if row['scope']=='read_asset_scores')))
    q='Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan?'
    draft='Je Paper-portefeuille is €248,00 waard, met €240,00 kas en €8,00 huidige positiewaarde bij €10,00 kostprijs. Je profiel is conservatief. De verdeling is vooral in kas. Toets de voorwaarden aan je profiel. Welk plan wil je bekijken?'
    if mentions_name:draft+=' Eigen plan.'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=None))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',answer.reason
    assert 'Eigen plan' in answer.text and '90–100' in answer.text
    if score_read:
        assert 'ontbreekt in deze uitlezing het botbesluit' in answer.text
        assert 'ontbreken in deze uitlezing de actuele score' not in answer.text
    else:
        assert 'ontbreken in deze uitlezing de actuele score en het botbesluit' in answer.text
    assert 'Welk plan wil je bekijken?' not in answer.text


@pytest.mark.parametrize('extra',['Ik bedoel Groei.','Het heet Groei.','Gebruik daarvoor Groei.','Niet dit plan.'])
def test_account_correction_does_not_make_sole_parent_the_requested_plan(extra):
    rows=selected_choice_evidence()
    rows=[row for row in rows if row['scope'] in {'read_profile','read_portfolio','read_saved_setup_inventory'}]
    setup=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['setups'][0]
    setup.update(linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],linked_strategies=[dict(strategy_id=11)])
    q='Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? '+extra
    draft='Je Paper-portefeuille is €248,00 waard, met €240,00 kas en €8,00 huidige positiewaarde bij €10,00 kostprijs. Je profiel is conservatief. De verdeling is vooral in kas. Toets de voorwaarden aan je profiel. Welk plan wil je bekijken?'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=None))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert 'Eigen plan' not in answer.text
    assert '€248' in answer.text or answer.status=='clarification_required'


@pytest.mark.parametrize('q',[
    'Wat betekent mijn Paper-portefeuille voor mijn handelsplan? Lees alleen.',
    'Hoe is mijn Paper-portfolio? Wat zegt dit over mijn opgeslagen plan? Betrek mijn voorkeuren.',
    'Past mijn Paper-portefeuille bij mijn plan? Houd rekening met mijn profiel.',
])
def test_sole_inventory_account_plan_supports_generic_question_variants(q):
    rows=selected_choice_evidence()
    rows=[row for row in rows if row['scope'] in {'read_profile','read_portfolio','read_saved_setup_inventory'}]
    setup=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['setups'][0]
    setup.update(linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],linked_strategies=[dict(strategy_id=11)])
    answer=render_account_portfolio_source_fallback(question=q,evidence=rows,user_time_zone='Europe/Amsterdam')
    assert answer and 'Eigen plan' in answer and '90–100' in answer
    assert 'ontbreken in deze uitlezing de actuele score en het botbesluit' in answer


@pytest.mark.parametrize('scope',['read_asset_scores','read_setup_market_matches'])
@pytest.mark.parametrize('variant',['same','other_pair','other_market','other_asset','unavailable','bool_score'])
def test_partial_account_score_coverage_requires_the_same_inventory_instrument(scope,variant):
    rows=selected_choice_evidence()
    rows=[row for row in rows if row['scope'] in {'read_profile','read_portfolio','read_saved_setup_inventory'}]
    setup=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['setups'][0]
    setup.update(linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],linked_strategies=[dict(strategy_id=11)])
    score=deepcopy(next(row for row in evidence() if row['scope']=='read_asset_scores'));score['scope']=scope
    if variant=='other_pair':score['data'].update(pair='SOL/USDT',quote_currency='USDT')
    if variant=='other_market':score['data']['market_id']=99
    if variant=='other_asset':score['data']['symbol']='BTC'
    if variant=='unavailable':score['status']='unavailable'
    if variant=='bool_score':score['data']['benchmark_score']=True
    rows.append(score)
    q='Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan?'
    answer=render_account_portfolio_source_fallback(question=q,evidence=rows,user_time_zone='Europe/Amsterdam')
    assert 'Eigen plan' in answer and '90–100' in answer
    assert 'ontbreekt in deze uitlezing het botbesluit' in answer if variant=='same' else 'ontbreken in deze uitlezing de actuele score en het botbesluit' in answer
    assert 'score is 50' not in answer and 'hold' not in answer


@pytest.mark.parametrize('variant',['same','other_bot','live','other_pair','bool_bot','empty','null'])
def test_partial_account_decision_coverage_requires_the_same_paper_bot(variant):
    rows=selected_choice_evidence()
    rows=[row for row in rows if row['scope'] in {'read_profile','read_portfolio','read_saved_setup_inventory'}]
    setup=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['setups'][0]
    setup.update(linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],linked_strategies=[dict(strategy_id=11)])
    status=dict(scope='read_bot_status',status='completed',data=dict(bot_id=7,is_live=False,
        latest_decision=dict(decision_id=101,action='hold',decision_at='2026-12-18T13:10:00+00:00')))
    if variant=='other_bot':status['data']['bot_id']=999
    if variant=='live':status['data']['is_live']=True
    if variant=='other_pair':status['data']['pair']='SOL/USDT'
    if variant=='bool_bot':status['data']['bot_id']=True
    if variant=='empty':status['data'].pop('latest_decision')
    if variant=='null':status['data']['latest_decision']=None
    rows.append(status)
    q='Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan?'
    answer=render_account_portfolio_source_fallback(question=q,evidence=rows,user_time_zone='Europe/Amsterdam')
    assert 'Eigen plan' in answer and '90–100' in answer
    assert 'ontbreekt in deze uitlezing de actuele score' in answer if variant=='same' else 'ontbreken in deze uitlezing de actuele score en het botbesluit' in answer
    assert 'hold' not in answer


def _partial_account_parent_rows():
    rows=[row for row in selected_choice_evidence() if row['scope'] in {'read_profile','read_portfolio','read_saved_setup_inventory'}]
    setup=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['setups'][0]
    setup.update(linked_bots=[dict(bot_id=7,strategy_id=11,is_live=False)],linked_strategies=[dict(strategy_id=11)])
    return rows


def _account_controller_probe(rows):
    q='Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan?'
    draft='Je Paper-portefeuille is €248,00 waard, met €240,00 kas en €8,00 huidige positiewaarde bij €10,00 kostprijs. Je profiel is conservatief. De verdeling is vooral in kas. Toets de voorwaarden aan je profiel. Welk plan wil je bekijken?'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=dict(question=q,targets=[])))
    return _minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')


def test_active_setup_and_strategy_without_linked_bot_cannot_strand_the_inventory_parent():
    rows=_partial_account_parent_rows()
    rows.extend(deepcopy([row for row in evidence() if row['scope'] in {'read_active_setup','read_linked_strategy'}]))
    rows.append(dict(scope='read_linked_bot',status='unavailable',asset='SOL',data={}))
    answer=_account_controller_probe(rows)
    assert answer.status=='completed',answer.reason
    assert 'Eigen plan' in answer.text and '90–100' in answer.text
    assert 'Welk plan wil je bekijken?' not in answer.text


def test_actual_nested_history_decision_is_not_reported_unread_in_partial_account_answer():
    rows=_partial_account_parent_rows()
    rows.append(dict(scope='read_review_history',status='completed',asset='SOL',data=dict(
        latest_bot_decisions=[dict(bot_id=7,is_live=False,decision_id=101,symbol='SOL',pair='SOL/EUR',
            action='hold',decision_at='2026-12-18T13:10:00+00:00',decision_reason='Saved reason',
            persistence_status='skipped',bot_pair_bound=True,bot_pair_configured=True)])))
    answer=_account_controller_probe(rows)
    assert answer.status=='completed',answer.reason
    assert 'Eigen plan' in answer.text and '90–100' in answer.text
    assert 'ontbreekt in deze uitlezing de actuele score' in answer.text
    assert 'en het botbesluit' not in answer.text


def _position_value_cost_context():
    rows=_partial_account_parent_rows()
    portfolio=next(row['data'] for row in rows if row['scope']=='read_portfolio')
    portfolio['environment']='paper'
    portfolio['bots'][0].update(name='Eigen Paper-bot',valuation_available=True,valuation_status='available')
    q='Is dat de huidige waarde of wat ik oorspronkelijk heb ingelegd? Welke bot hoort bij die positie?'
    previous=dict(owner_user_id=7,conversation_id='portfolio-values',terminal_status='completed',read_focus_is_immediate=True,
        verified_setup_subject=dict(owner_id=7,setup_id=9,name='Eigen plan',symbol='SOL'))
    previous['tool_trace']=({'result':{'results':[deepcopy(next(row for row in rows if row['scope']=='read_portfolio')),
        deepcopy(next(row for row in rows if row['scope']=='read_saved_setup_inventory'))]}},)
    contract=dict(question=q,targets=[dict(setup_id=9,name='Eigen plan',evidence=dict(symbol='SOL'))])
    return rows,q,previous,contract


@pytest.mark.parametrize('bad',[False,True])
@pytest.mark.parametrize('wording',[
    'Is dat de huidige waarde of wat ik oorspronkelijk heb ingelegd? Welke bot hoort bij die positie?',
    'Is dit de actuele positiewaarde of mijn kostbasis? Welke bot hoort bij deze positie?',
    'Is dat de huidige waarde of wat ik oorspronkelijk heb geïnvesteerd? Lees alleen.',
])
def test_factual_value_cost_followup_projects_fields_instead_of_model_arithmetic(bad,wording):
    rows,q,previous,contract=_position_value_cost_context()
    q=wording;contract['question']=q
    draft='Je had €10 ingelegd; dat is €2 minder dan de huidige waarde.' if bad else 'De waarde is €8 bij een geregistreerde kostprijs van €10.'
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='completed',answer.reason
    assert answer.reason=='portfolio_value_cost_projected'
    assert 'Eigen Paper-bot' in answer.text and 'laatst berekende positiewaarde (Paper): €8,00' in answer.text
    assert 'geregistreerde kostprijs (Paper): €10,00' in answer.text
    assert 'minder dan de huidige waarde' not in answer.text and 'Controleer een verse score' not in answer.text


@pytest.mark.parametrize('bad',['owner','conversation','not_immediate','not_completed','no_previous','previous_parent',
    'current_target','parent','strategy','duplicate_bot','live','historical','missing_inventory','filtered_inventory',
    'unavailable','nan_value','nan_cost','inconsistent_total','conflicting_snapshot','prior_bot','prior_strategy','prior_no_portfolio','prior_multi'])
def test_factual_value_cost_projection_never_borrows_a_foreign_old_or_ambiguous_parent(bad):
    rows,q,previous,contract=_position_value_cost_context()
    portfolio=next(row['data'] for row in rows if row['scope']=='read_portfolio');bot=portfolio['bots'][0]
    use_previous=True
    if bad=='owner':previous['owner_user_id']=8
    if bad=='conversation':previous['conversation_id']='other'
    if bad=='not_immediate':previous['read_focus_is_immediate']=False
    if bad=='not_completed':previous['terminal_status']='clarification_required'
    if bad=='no_previous':use_previous=False
    if bad=='previous_parent':previous['verified_setup_subject']['setup_id']=999
    if bad=='current_target':contract['targets'][0]['setup_id']=999
    if bad=='prior_bot':previous['tool_trace'][0]['result']['results'][0]['data']['bots'][0]['bot_id']=999
    if bad=='prior_strategy':previous['tool_trace'][0]['result']['results'][0]['data']['bots'][0]['strategy_id']=999
    if bad=='prior_no_portfolio':previous['tool_trace']=()
    if bad=='prior_multi':
        old=previous['tool_trace'][0]['result']['results'][0]['data']['bots'];old.append(dict(old[0],bot_id=8))
    if bad=='parent':bot['setup_id']=999
    if bad=='strategy':bot['strategy_id']=999
    if bad=='duplicate_bot':portfolio['bots'].append(deepcopy(bot))
    if bad=='live':bot['is_live']=True
    if bad=='historical':portfolio['historical_snapshot']=dict(as_of='2026-12-01')
    if bad=='missing_inventory':rows=[row for row in rows if row['scope']!='read_saved_setup_inventory']
    if bad=='filtered_inventory':next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['asset_filter']='SOL'
    if bad=='unavailable':next(row for row in rows if row['scope']=='read_portfolio')['status']='unavailable'
    if bad=='nan_value':bot['position_value_eur']='NaN'
    if bad=='nan_cost':bot['invested_eur']='NaN'
    if bad=='inconsistent_total':portfolio['global']['total_equity']=999
    if bad=='conflicting_snapshot':
        other=deepcopy(next(row for row in rows if row['scope']=='read_portfolio'));other['data']['bots'][0]['invested_eur']=999;rows.append(other)
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='Je had €10 ingelegd; dat is €2 minder dan de huidige waarde.',
        tool_trace=({'result':{'results':rows}},),uses_previous_response=use_previous,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='clarification_required',answer.reason
    assert '€10' not in answer.text and 'minder dan' not in answer.text


@pytest.mark.parametrize('asset,quote,market',[('BTC','EUR',2),('SOL','USDT',3),('AAPL','USD',None)])
def test_factual_value_cost_projection_uses_catalog_parent_for_each_asset(asset,quote,market):
    rows,q,previous,contract=_position_value_cost_context()
    portfolio=next(row['data'] for row in rows if row['scope']=='read_portfolio')
    portfolio['bots'][0].update(symbol=asset,price_quote_currency=quote)
    setup=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['setups'][0]
    setup.update(symbol=asset,pair=f'{asset}/{quote}',quote_currency=quote,market_id=market)
    previous['verified_setup_subject']['symbol']=asset;contract['targets'][0]['evidence']['symbol']=asset
    previous['tool_trace'][0]['result']['results'][0]['data']['bots'][0].update(symbol=asset,price_quote_currency=quote)
    previous['tool_trace'][0]['result']['results'][1]['data']['setups'][0].update(symbol=asset,pair=f'{asset}/{quote}',quote_currency=quote,market_id=market)
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='Je had €10 ingelegd; dat is €2 minder dan de huidige waarde.',
        tool_trace=({'result':{'results':rows}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='completed',answer.reason
    assert f'0,1 {asset}' in answer.text and 'geregistreerde kostprijs (Paper): €10,00' in answer.text


@pytest.mark.parametrize('variant',['same_pair','other_quote','other_asset','same_plan'])
def test_factual_value_cost_keeps_the_verified_bot_when_other_owned_bots_exist(variant):
    rows,q,previous,contract=_position_value_cost_context()
    portfolio=next(row['data'] for row in rows if row['scope']=='read_portfolio');bot=portfolio['bots'][0]
    inventory=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory');setup=inventory['setups'][0]
    asset='BTC' if variant=='other_asset' else 'SOL';quote='USDT' if variant=='other_quote' else 'EUR'
    market=3 if variant=='other_quote' else 2 if variant=='other_asset' else 1
    other=dict(bot,bot_id=8,setup_id=9 if variant=='same_plan' else 10,strategy_id=12,symbol=asset,
        name='Andere Paper-bot',setup_name='Eigen plan' if variant=='same_plan' else 'Ander plan',
        strategy_name='Andere strategie',position_qty=12.4875,position_value_eur=999,invested_eur=888,
        paper_cash_eur=50,price_quote_currency=quote)
    portfolio['bots'].append(other)
    portfolio['global'].update(total_equity=1297,cash_balance=290,current_position_value=1007,invested_value=898)
    if variant=='same_plan':
        setup['linked_bots'].append(dict(bot_id=8,strategy_id=12,is_live=False))
        setup['linked_strategies'].append(dict(strategy_id=12,name='Andere strategie'))
    else:
        inventory['setups'].append(dict(setup,setup_id=10,name='Ander plan',symbol=asset,pair=f'{asset}/{quote}',
            quote_currency=quote,market_id=market,linked_bots=[dict(bot_id=8,strategy_id=12,is_live=False)],
            linked_strategies=[dict(strategy_id=12,name='Andere strategie')]))
        inventory['setup_count']=2
        previous['tool_trace'][0]['result']['results'][0]['data']=deepcopy(portfolio)
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='De positie is €999 waard bij €888 kostprijs.',
        tool_trace=({'result':{'results':rows}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='completed',answer.reason
    assert 'Eigen Paper-bot' in answer.text and 'laatst berekende positiewaarde (Paper): €8,00' in answer.text
    assert 'geregistreerde kostprijs (Paper): €10,00' in answer.text
    assert 'Andere Paper-bot' not in answer.text and '999' not in answer.text and '888' not in answer.text
    assert 'Paper-portefeuille: kas' not in answer.text


def test_known_account_parent_never_falls_back_to_unverified_model_prose_when_projection_fails(monkeypatch):
    import backend.services.finn_v2_coach_source_fallback as sources
    monkeypatch.setattr(sources,'render_account_portfolio_source_fallback',lambda **kwargs:None)
    answer=_account_controller_probe(_partial_account_parent_rows())
    assert answer.status=='clarification_required' and answer.reason=='account_inventory_sources_unverified'
    assert 'Welk plan wil je bekijken?' not in answer.text

@pytest.mark.parametrize('bad',['quote','pair','market','missing_quote','conflicting_quote_alias','prior_inventory_changed','prior_inventory_missing'])
def test_factual_value_cost_rejects_reconfigured_previous_instrument(bad):
    rows,q,previous,contract=_position_value_cost_context()
    old=previous['tool_trace'][0]['result']['results'][0]['data']['bots'][0]
    if bad=='quote':old['price_quote_currency']='USDT'
    if bad=='pair':old['pair']='SOL/USDT'
    if bad=='market':old['market_id']=3
    if bad=='missing_quote':old.pop('price_quote_currency')
    if bad=='conflicting_quote_alias':old['quote_currency']='USDT'
    if bad=='prior_inventory_changed':
        old['price_quote_currency']='USDT'
        previous['tool_trace'][0]['result']['results'][1]['data']['setups'][0].update(pair='SOL/USDT',quote_currency='USDT',market_id=3)
    if bad=='prior_inventory_missing':previous['tool_trace'][0]['result']['results'].pop()
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='De positie is €8 waard bij €10 kostprijs.',tool_trace=({'result':{'results':rows}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='clarification_required' and answer.reason=='portfolio_value_cost_subject_unverified'
    assert '€8' not in answer.text


@pytest.mark.parametrize('moment',['2020-01-01T10:00:00+00:00',None,'not-a-moment'])
def test_factual_value_cost_never_uses_retrieval_clock_as_current_valuation(moment):
    rows,q,previous,contract=_position_value_cost_context()
    portfolio=next(row['data'] for row in rows if row['scope']=='read_portfolio')
    portfolio['valuation_as_of']=moment
    # This producer-compatible selected actor has the same dated valuation
    # observation as the account when present. The read_at stays unchanged.
    portfolio['bots'][0]['price_as_of']=moment
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='De huidige waarde is €8.',tool_trace=({'result':{'results':rows}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='completed',answer.reason
    assert 'laatst berekende positiewaarde (Paper): €8,00' in answer.text
    assert 'huidige positiewaarde (Paper)' not in answer.text
    if moment and moment!='not-a-moment':assert 'Waarderingsmoment: 2020-01-01 11:00:00 CET' in answer.text
    else:assert 'Waarderingsmoment onbekend' in answer.text
    assert 'Portefeuille uitgelezen' in answer.text

@pytest.mark.parametrize('same_id',[False,True])
@pytest.mark.parametrize('quote',['EUR','USDT'])
def test_factual_value_cost_real_contract_and_renderer_keep_same_position_boundary(same_id,quote):
    from backend.services.finn_v2_turn_contract import build_turn_contract
    rows,q,previous,_=_position_value_cost_context()
    portfolio=next(row['data'] for row in rows if row['scope']=='read_portfolio');bot=portfolio['bots'][0]
    inventory=next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory');setup=inventory['setups'][0]
    bid=7 if same_id else 8
    portfolio['bots'].append(dict(bot,bot_id=bid,setup_id=10,strategy_id=12,name='Andere Paper-bot',setup_name='Ander plan',
        strategy_name='Andere strategie',position_qty=1,position_value_eur=999,invested_eur=888,paper_cash_eur=50,price_quote_currency=quote))
    portfolio['global'].update(total_equity=1297,cash_balance=290,current_position_value=1007,invested_value=898)
    inventory['setups'].append(dict(setup,setup_id=10,name='Ander plan',pair=f'SOL/{quote}',quote_currency=quote,
        market_id=3 if quote=='USDT' else 1,linked_bots=[dict(bot_id=bid,strategy_id=12,is_live=False)],linked_strategies=[dict(strategy_id=12,name='Andere strategie')]))
    inventory['setup_count']=2
    trace=({'name':'get_personal_context','result':{'results':rows}},)
    contract=build_turn_contract(message=q,tool_trace=trace,previous_subject=previous['verified_setup_subject'],
        previous_contract={'question':'Hoe staat mijn SOL/EUR Paper-positie ervoor en wat zou jij doen?',
            'targets':[dict(setup_id=9,name='Eigen plan',evidence=dict(symbol='SOL'))]})
    assert [row['setup_id'] for row in contract['targets']]==[9]
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='De positie is €999 waard bij €888 kostprijs.',tool_trace=trace,uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert 'Andere Paper-bot' not in answer.text and '999' not in answer.text and '888' not in answer.text
    if same_id:assert answer.status=='clarification_required'
    else:
        assert answer.status=='completed' and answer.reason=='portfolio_value_cost_projected'
        assert '€8,00' in answer.text and '€10,00' in answer.text

@pytest.mark.parametrize('bad',['duplicate_other_asset','duplicate_other_parent','contradictory_snapshot','live_snapshot','unavailable_snapshot'])
def test_factual_value_cost_rejects_conflicting_prior_whole_account(bad):
    rows,q,previous,contract=_position_value_cost_context()
    prior_rows=previous['tool_trace'][0]['result']['results'];old=prior_rows[0]['data']
    if bad.startswith('duplicate'):
        old['bots'].append(dict(old['bots'][0],setup_id=10,strategy_id=12,
            symbol='BTC' if bad=='duplicate_other_asset' else 'SOL'))
    else:
        other=deepcopy(prior_rows[0]);prior_rows.append(other)
        if bad=='contradictory_snapshot':other['data']['bots'][0]['position_qty']=2
        if bad=='live_snapshot':other['data']['environment']='live'
        if bad=='unavailable_snapshot':other['status']='unavailable'
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='De positie is €8 waard bij €10 kostprijs.',tool_trace=({'result':{'results':rows}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='clarification_required' and answer.reason=='portfolio_value_cost_subject_unverified'
    assert '€8' not in answer.text


def test_factual_value_cost_prior_repeat_may_change_only_retrieval_time():
    rows,q,previous,contract=_position_value_cost_context()
    prior_rows=previous['tool_trace'][0]['result']['results'];other=deepcopy(prior_rows[0]);other['data']['read_at']='2026-12-18T14:00:00+00:00';prior_rows.append(other)
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='De positie is €8 waard bij €10 kostprijs.',tool_trace=({'result':{'results':rows}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='completed' and answer.reason=='portfolio_value_cost_projected'
    assert '€8,00' in answer.text and '€10,00' in answer.text

@pytest.mark.parametrize('filters',[('SOL',None,None),(None,'EUR',None),('SOL','EUR',None),('SOL','EUR','4h')])
def test_factual_value_cost_accepts_prior_inventory_scoped_to_same_verified_parent(filters):
    rows,q,previous,contract=_position_value_cost_context()
    inventory=previous['tool_trace'][0]['result']['results'][1]['data']
    inventory['setups'][0]['timeframe']='4h'
    next(row['data'] for row in rows if row['scope']=='read_saved_setup_inventory')['setups'][0]['timeframe']='4h'
    inventory.update(zip(('asset_filter','quote_currency_filter','timeframe_filter'),filters))
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='De positie is €8 waard bij €10 kostprijs.',tool_trace=({'result':{'results':rows}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='completed' and answer.reason=='portfolio_value_cost_projected'
    assert '€8,00' in answer.text and '€10,00' in answer.text


@pytest.mark.parametrize('bad',['prior_portfolio_asset','asset','quote','timeframe','missing_filter_key','boolean_filter','foreign_scope_member'])
def test_factual_value_cost_never_relabels_foreign_or_unknown_prior_scope_as_global(bad):
    rows,q,previous,contract=_position_value_cost_context()
    prior_rows=previous['tool_trace'][0]['result']['results'];inventory=prior_rows[1]['data']
    if bad=='prior_portfolio_asset':prior_rows[0]['asset']='SOL'
    if bad=='asset':inventory['asset_filter']='BTC'
    if bad=='quote':inventory['quote_currency_filter']='USDT'
    if bad=='timeframe':inventory['timeframe_filter']='1w'
    if bad=='missing_filter_key':inventory.pop('asset_filter')
    if bad=='boolean_filter':inventory['asset_filter']=True
    if bad=='foreign_scope_member':
        inventory['asset_filter']='SOL'
        inventory['setups'].append(dict(inventory['setups'][0],setup_id=10,symbol='BTC',pair='BTC/EUR'))
        inventory['setup_count']=2
    prepared=SimpleNamespace(locale='nl',previous_response=previous,proposal_analysis=None,response=SimpleNamespace(
        text='De positie is €8 waard bij €10 kostprijs.',tool_trace=({'result':{'results':rows}},),uses_previous_response=True,turn_contract=contract))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam',owner_user_id=7,conversation_id='portfolio-values')
    assert answer.status=='clarification_required' and answer.reason=='portfolio_value_cost_subject_unverified'
    assert '€8' not in answer.text


def test_plan_followup_cannot_keep_wrong_singular_source_utc_beside_correct_footer():
    from backend.services.finn_v2_source_moment_claims import score_temporality
    rows=deepcopy(evidence())
    for row in rows:
        if row['scope']=='read_asset_scores':
            row['data']['component_source_status']={name:'fresh' for name in ('market_score','macro_score','technical_score')}
            row['score_temporality']=score_temporality(row['data'],row['checked_at'])
    draft=('De eerste controle is de benchmarkscore voor SOL/EUR. Je opgeslagen plan vereist 90–100; de laatst beschikbare score was 50. '
        'De indicatorbron dateert van 18 december 2026 om 14:02:08 UTC. '
        'De oudste indicatorbron voor SOL/EUR is van 18 december 2026 om 14:02:08 CET.')
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,
        turn_contract={'targets':[dict(setup_id=9,name='Eigen plan')],'coach_evidence_plan':dict(topics=['setup','score'],personal_plan_advice=True)}))
    answer=_minimal_read_answer(message='Ik bedoel mijn SOL/EUR-plan. Wat is nu de eerste controle?',prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',answer.reason
    assert '14:02:08 UTC' not in answer.text
    assert '50' in answer.text and '90–100' in answer.text
    assert current_source_moments_supported(answer.text,rows,question='Mijn SOL/EUR-plan',user_time_zone='Europe/Amsterdam')

@pytest.mark.parametrize('quoting',['json','literal_multiline','single','curly'])
def test_score_clock_repair_never_changes_quoted_stored_portfolio_goal(quoting):
    import json
    from backend.tests.test_cfo_score_temporality import score_evidence
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    goal='Rustig handelen. '+ ('\n' if quoting=='literal_multiline' else '')+'De indicatorbron dateert van 17 december 2026 om 01:00:00 UTC.'
    rows=list(deepcopy(score_evidence()))
    rows.append(dict(scope='read_profile',status='completed',data=dict(has_profile=True,portfolio_goal=goal,
        trader_profile=dict(trader_types=['swing_trader'],risk_profiles=['conservative'],primary_timeframes=['4h']))))
    quoted=json.dumps(goal,ensure_ascii=False) if quoting=='json' else ('“'+goal+'”' if quoting=='curly' else "'"+goal+"'" if quoting=='single' else '"'+goal+'"')
    q='Wat is de BTC/USDT-score? Lees alleen.'
    raw='De laatst beschikbare BTC/USDT-score was 41,7. Je opgeslagen portefeuilledoel is '+quoted+'.'
    assert repair_score_source_clause(raw,tuple(rows),question=q,user_time_zone='Europe/Amsterdam')==raw
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=raw,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=dict(question=q,targets=[])))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed',answer.reason
    if 'Je opgeslagen portefeuilledoel is' in answer.text:assert quoted in answer.text
    assert 'Je opgeslagen portefeuilledoel is "Rustig handelen. De oudste' not in answer.text

@pytest.mark.parametrize('bad',[
    'Je plan noemt een vast bedrag van €10; een extra koop zou dus een afwijking van die regel zijn.',
    'Het vaste strategiebedrag is €10. Een extra aankoop is een afwijking van die regel.',
    'Het vaste bedrag betekent dat je geen extra aankoop mag doen.',
    'The fixed execution amount is €10. Any additional buy violates that rule.',
])
def test_fixed_execution_amount_does_not_prove_a_cumulative_purchase_ban(bad):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence());strategy=next(row['data'] for row in rows if row['scope']=='read_linked_strategy')
    strategy.update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap(bad,rows)=='fixed_execution_amount_extended_to_total_rule'
    assert not FinnResponsesAnswerVerifier._amounts_supported(answer=bad,message='Wat betekent mijn plan?',previous_answer='',evidence=rows)


@pytest.mark.parametrize('good',[
    'Het vaste bedrag is €10 per uitvoering. Dat is geen bewijs van een verbod op een extra aankoop.',
    'Je plan noemt een vast bedrag van €10. De score ligt buiten je koopzone; een extra koop zou dus een afwijking van die regel zijn.',
    'Een extra koop van €15 wijkt af van het vaste bedrag van €10 per uitvoering.',
    'Je hebt €10 geregistreerde kostprijs. Dat is niet automatisch je totale budget.',
    'Het vaste bedrag is €10. Een extra aankoop is geen afwijking van die regel.',
    'Het vaste bedrag betekent niet dat je geen extra aankoop mag doen.',
    'The fixed amount is €10. An additional buy is not a violation of that rule.',
])
def test_fixed_amount_scope_retains_real_per_execution_and_other_rule_explanations(good):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence());next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap(good,rows) is None


@pytest.mark.parametrize('draft',[
    'Het vaste bedrag is €10 per uitvoering. Daarom mag je geen extra aankoop doen.',
    'Je plan gebruikt een vast bedrag van €10. Bij iedere extra aankoop overtreed je dus de vaste bedragregel.',
])
def test_fixed_execution_size_does_not_authorize_a_causal_cumulative_ban(draft):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap(draft,rows)=='fixed_execution_amount_extended_to_total_rule'
    q='Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=dict(question=q,targets=[])))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.text!=draft


@pytest.mark.parametrize('claim', ['Alle drie zijn als actueel geverifieerd.', 'Alle 3 zijn actueel.', 'All three are verified current.'])
def test_component_policy_freshness_does_not_make_anaphoric_components_current(claim):
    from backend.tests.test_cfo_score_temporality import score_evidence
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported
    rows=score_evidence(pair='SOL/EUR')
    draft='De SOL/EUR-score is 41,7. De deelscores zijn markt 30, macro 20 en technisch 100. '+claim
    assert not score_snapshot_claims_supported(draft,rows)


@pytest.mark.parametrize('claim', [
    'De SOL/EUR-score is een momentopname. Alle drie zijn niet als actueel geverifieerd.',
    'De SOL/EUR-score is een momentopname. Zijn alle drie actueel geverifieerd?',
    'De SOL/EUR-score is een momentopname. De drie koersquotes staan apart. Alle drie zijn actueel geverifieerd.',
])
def test_component_anaphora_keeps_negation_questions_and_separate_quote_subjects(claim):
    from backend.tests.test_cfo_score_temporality import score_evidence
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported
    assert score_snapshot_claims_supported(claim,score_evidence(pair='SOL/EUR'))


@pytest.mark.parametrize('draft',[
    'Het vaste bedrag is €10 per uitvoering. Je mag daarom geen extra aankoop doen.',
    'Het vaste bedrag is €10 per uitvoering. Je mag geen extra aankoop doen dus.',
])
def test_fixed_amount_causal_connector_order_does_not_authorize_an_extra_buying_ban(draft):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap(draft,rows)=='fixed_execution_amount_extended_to_total_rule'
    q='Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=dict(question=q,targets=[])))
    assert _minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam').text!=draft


@pytest.mark.parametrize('draft',[
    'Het vaste bedrag is €10 per uitvoering. Je kunt daarom geen extra aankoop doen.',
    'Het vaste bedrag is €10 per uitvoering. Je mag daarom niet nog eens bijkopen.',
    'Het vaste bedrag is €10 per uitvoering. Daarom is elke extra aankoop verboden.',
    'Vanwege het vaste bedrag van €10 per uitvoering mag je geen extra aankoop doen.',
    'The fixed execution amount is €10. Therefore you may not make an additional purchase.',
])
def test_execution_size_does_not_prove_a_generic_additional_acquisition_rule(draft):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap(draft,rows)=='fixed_execution_amount_extended_to_total_rule'
    q='Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=dict(question=q,targets=[])))
    assert _minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam').text!=draft


@pytest.mark.parametrize('draft',[
    'Het vaste bedrag is €10. Bij een extra aankoop geldt dit bedrag per uitvoering.',
    'Het vaste bedrag is €10. Dit betekent niet dat je geen extra aankoop mag doen.',
    'Het vaste bedrag is €10. Je score ligt onder je koopgrens; daarom past een extra aankoop niet bij die scorevoorwaarde.',
    'The fixed execution amount is €10. An additional purchase does not violate that amount rule.',
])
def test_execution_size_relation_keeps_per_execution_denial_and_independent_rule_facts(draft):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap(draft,rows) is None


@pytest.mark.parametrize('draft',[
    'Het vaste bedrag is €10 per uitvoering. Een extra aankoop van €10 is daarom verboden.',
    'Het vaste bedrag is €10 per uitvoering. Een extra aankoop van €10 wijkt af van het vaste bedrag van €10 per uitvoering.',
    'Het vaste bedrag is €10 per uitvoering. Dit betekent niet dat extra aankopen verboden zijn, maar je mag daarom geen extra aankoop doen.',
])
def test_execution_size_scope_exceptions_cannot_launder_a_false_size_or_second_prohibition(draft):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap(draft,rows)=='fixed_execution_amount_extended_to_total_rule'


def test_execution_size_scope_does_not_invent_a_prohibition_in_a_plain_order_description():
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap('Het vaste bedrag is €10 per uitvoering. Een extra aankoop van €10 wordt ter bevestiging voorgelegd.',rows) is None


@pytest.mark.parametrize('draft',[
    'Het vaste bedrag is €10 per uitvoering. Je score ligt onder de koopgrens, maar daarom is elke extra aankoop volgens de vastebedragregel verboden.',
    'Het vaste bedrag is €10 per uitvoering. Dit betekent niet dat extra aankopen verboden zijn; daarom mag je geen extra aankoop doen.',
    'Het vaste bedrag is €10 per uitvoering. Een extra aankoop van €15 wijkt af van het vaste bedrag van €10 per uitvoering; iedere extra aankoop is verboden.',
])
def test_execution_scope_proof_binds_each_claim_instead_of_waiving_the_whole_clause(draft):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap(draft,rows)=='fixed_execution_amount_extended_to_total_rule'
    q='Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=dict(question=q,targets=[])))
    assert _minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam').text!=draft


@pytest.mark.parametrize('draft',[
    'Het vaste bedrag is €10. Een extra aankoop is geen afwijking van die regel en dat is daarom verboden.',
    'Het vaste bedrag is €10. Dit betekent niet dat extra aankopen verboden zijn en iedere extra aankoop is daarom verboden.',
    'Het vaste bedrag is €10. Een extra aankoop is geen afwijking van die regel en elke verdere aankoop is verboden.',
    'Het vaste bedrag is €10. Een extra aankoop van €15 wijkt af van het vaste bedrag van €10 per uitvoering, daarom is elke extra aankoop verboden.',
    'Het vaste bedrag is €10. Een extra aankoop van €10 is gelijk aan het vaste bedrag van €10 per uitvoering, daarom is elke extra aankoop verboden.',
])
def test_amount_scope_requires_a_complete_benign_proposition_for_each_exception(draft):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10)
    assert fixed_execution_amount_scope_gap(draft,rows)=='fixed_execution_amount_extended_to_total_rule'
    q='Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=dict(question=q,targets=[])))
    assert _minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam').text!=draft


@pytest.mark.parametrize('draft',[
    'Een extra aankoop van 10 USDT is gelijk aan het vaste bedrag van €10 per uitvoering.',
    'Een extra aankoop van 15 USDT wijkt af van het vaste bedrag van €10 per uitvoering.',
    'Een extra aankoop van $15 wijkt af van het vaste bedrag van €10 per uitvoering.',
    'Een extra aankoop van $15 wijkt af van het vaste bedrag van $10 per uitvoering.',
])
def test_execution_size_comparison_cannot_ignore_extra_reference_or_source_currency(draft):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10,currency='EUR')
    assert fixed_execution_amount_scope_gap(draft,rows)=='fixed_execution_amount_currency_unverified'
    q='Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=dict(question=q,targets=[])))
    answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.text!=draft
    assert answer.reason=='fixed_amount_currency_unverified' and 'valuta' in answer.text


@pytest.mark.parametrize('currency,extra,base',[('EUR','€15','€10'),('USD','$15','$10'),('USDT','15 USDT','10 USDT')])
def test_complete_size_comparison_preserves_natural_van_form_and_same_source_units(currency,extra,base):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10,currency=currency)
    assert fixed_execution_amount_scope_gap(f'Een extra aankoop van {extra} wijkt af van het vaste bedrag van {base} per uitvoering.',rows) is None


@pytest.mark.parametrize('defect',['unknown_source_unit','mixed_source_units'])
def test_size_comparison_does_not_pick_a_convenient_source_currency(defect):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=list(deepcopy(evidence()));strategy=next(row for row in rows if row['scope']=='read_linked_strategy')
    strategy['data'].update(execution_mode='fixed',base_amount=10,currency='EUR')
    if defect=='unknown_source_unit':strategy['data']['currency']=None
    else:
        other=deepcopy(strategy);other['data']['currency']='USDT';rows.append(other)
    assert fixed_execution_amount_scope_gap('Een extra koop van €15 wijkt af van het vaste bedrag van €10 per uitvoering.',rows)=='fixed_execution_amount_currency_unverified'


@pytest.mark.parametrize('draft',[
    'Het vaste bedrag is €10. Je score ligt onder de koopgrens; een extra aankoop overschrijdt daarom het maximum van €10 voor alle aankopen samen.',
    'Het vaste bedrag is €10. Je score ligt onder de koopgrens; vanwege die €10 is iedere extra aankoop verboden.',
    'Het vaste bedrag is €10. Je score ligt onder de koopgrens, maar elke extra aankoop is verboden omdat je daarmee die €10 per uitvoering overschrijdt.',
])
def test_a_previous_condition_does_not_prove_a_numeric_cumulative_amount_rule(draft):
    from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap
    rows=deepcopy(evidence())
    next(row['data'] for row in rows if row['scope']=='read_linked_strategy').update(execution_mode='fixed',base_amount=10,currency='EUR')
    assert fixed_execution_amount_scope_gap(draft,rows)=='fixed_execution_amount_extended_to_total_rule'
    q='Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.'
    prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
        text=draft,tool_trace=({'result':{'results':rows}},),uses_previous_response=False,turn_contract=dict(question=q,targets=[])))
    assert _minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam').text!=draft
