"""Public synthetic regressions from focused 569 provider evidence.

No production data, provider calls, DB writes or inferred historical joins.
The contract is built from the reads, not from an invented selected parent.
"""

import asyncio
from copy import deepcopy
from dataclasses import asdict
import re
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_coach_evidence_plan import (
    coach_evidence_plan,
    ordinary_coach_recovery_subject,
)
from backend.services.finn_v2_guided_read_scope import (
    _inventory_projection_conflicts,
    known_read_facts,
)
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
from backend.services.finn_v2_turn_contract import build_turn_contract
from backend.tests.test_cfo_live_partial_context_regressions import (
    B05, B26, B27, B31, historical_rows, known_rows,
)
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


def position_reads(*, sibling_active=True, filtered=True):
    rows = known_rows()
    inventory = next(row for row in rows if row['scope'] == 'read_saved_setup_inventory')
    inventory['data']['timeframe_filter'] = None
    parent, sibling = inventory['data']['setups']
    sibling.update(name='Losse sibling zonder bot', min_benchmark_score=45,
                   max_benchmark_score=60)
    assert parent['setup_id'] == 9 and parent['min_benchmark_score'] == 90
    assert parent['max_benchmark_score'] == 100
    assert parent['linked_bots'][0]['bot_id'] == 304
    if sibling_active:
        for row in rows:
            if row['scope'] == 'read_active_setup':
                row['data'] = deepcopy(sibling)
            elif row['scope'] in {'read_linked_strategy', 'read_linked_bot'}:
                row.update(status='unavailable', data=None, reason='strategy_not_resolved')
        rows.append(dict(scope='read_bot_status', status='unavailable', asset='BTC',
                         data=None, reason='strategy_not_resolved'))
    if filtered:
        subset = deepcopy(inventory)
        subset['data']['asset_filter'] = 'BTC'
        rows.append(subset)
    score = next(row for row in rows if row['scope'] == 'read_asset_scores')
    score['data']['benchmark_score'] = 50
    rows.append(dict(scope='read_review_history', status='completed', asset='BTC', data=dict(
        latest_bot_decisions=[dict(bot_id=304, symbol='BTC', pair='BTC/EUR',
            is_live=False, bot_pair_bound=True, action='hold', persistence_status='skipped',
            decision_at='2026-12-18T13:12:22+00:00',
            decision_reason='Opgeslagen voorwaarden passen niet bij de benchmark.')],
        paper_fills=[])))
    portfolio = next(row['data'] for row in rows if row['scope'] == 'read_portfolio')
    assert portfolio['bots'][0]['setup_id'] == 9
    assert portfolio['bots'][0]['strategy_id'] == 11
    assert portfolio['bots'][0]['position_value_eur'] == 8
    assert portfolio['bots'][0]['valuation_available'] is True
    assert inventory['data']['complete'] is True
    assert inventory['data']['setup_count'] == len(inventory['data']['setups']) == 2
    return rows


def read_call(name, rows):
    status = 'completed' if all(row['status'] == 'completed' for row in rows) else 'partial'
    return dict(name=name, arguments={}, status=status,
                result=dict(tool=name, status=status, results=deepcopy(rows)))


def prepared_read(question, draft, calls):
    trace = tuple(calls)
    contract = build_turn_contract(message=question, tool_trace=trace)
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    if plan is not None:
        contract['coach_evidence_plan'] = asdict(plan)
    return SimpleNamespace(locale='nl', previous_response=None, proposal_analysis=None,
        response=SimpleNamespace(text=draft, uses_previous_response=False,
            tool_trace=trace, turn_contract=contract))


def answer_for(question, draft, calls):
    return _minimal_read_answer(message=question,
        prepared=prepared_read(question, draft, calls), owner_user_id=7,
        conversation_id='public-runtime-parent', user_time_zone='Europe/Amsterdam')


def assert_known_position(text):
    assert 'BTC/EUR' in text
    assert re.search(r'50(?:[,.]0)?(?:/100)?', text)
    assert '€8' in text and '0,1 BTC' in text
    assert '2026-12-17' in text or '17 december 2026' in text


@pytest.mark.parametrize('filtered', [False, True])
def test_coherent_owner_collections_do_not_become_a_false_inventory_conflict(filtered):
    rows = position_reads(filtered=filtered)
    assert _inventory_projection_conflicts(rows) == set()
    facts = '\n'.join(known_read_facts(B05, tuple(rows), 'nl', 'Europe/Amsterdam'))
    assert not re.search(r'niet eenduidig|tegenstrijdig|spreken elkaar tegen', facts, re.I), facts


@pytest.mark.parametrize('question', [B05, B27])
def test_known_held_parent_is_not_a_supplied_unknown_bot_name(question):
    rows = position_reads()
    assert not FinnResponsesFrontDoor._page_bot_reference_is_unqualified(question)
    result = answer_for(question, 'Welk opgeslagen plan wil je bespreken?',
                        [read_call('get_portfolio_and_exposure', rows)])
    assert_known_position(result.text)
    assert 'Eigen plan' in result.text and '304' in result.text, result.text
    assert not re.search(r'Welke opgeslagen bot|opgegeven naam|welke bot bedoel', result.text, re.I)
    assert result.status in {'completed', 'clarification_required'}
    assert 'koop nu' not in result.text.casefold()


def test_b31_completed_answer_cannot_attach_sibling_eligibility_to_held_bot():
    rows = position_reads()
    draft = (
        'Je opgeslagen BTC/EUR-plan vraagt een benchmarkscore van 45–60. '
        'De gelezen score is 50, dus binnen die band: de scorevoorwaarde is wel vervuld.\n'
        '- Plan: opgeslagen setup ‘Losse sibling zonder bot’, scoreband 45–60.\n'
        '- Botbeslissing: hold op 2026-12-18 14:12:22 CET; opgeslagen reden: '
        'Opgeslagen voorwaarden passen niet bij de benchmark.\n'
        '- Deze Paper-bot staat nu gepauzeerd in handmatige modus.\n'
        '- Je huidige positie bij deze Paper-bot is 0,1 BTC, nu €8,00 waard '
        'tegenover €10,00 kostprijs.\n'
        '- Dit holdbesluit is een beoordeling, geen uitgevoerde order.\n'
        '- Benchmarkscore voor BTC/EUR: 50 volgens de gelezen scorebron; '
        'oudste indicatorbron 2026-12-17 01:00:00 CET.\n'
        'Volgende controle: toets of de BTC/EUR-benchmark binnen 45–60 valt.'
    )
    result = answer_for(B31, draft, [read_call('get_active_plan_and_strategy', rows)])
    assert not (result.status == 'completed' and '45–60' in result.text
                and 'scorevoorwaarde is wel vervuld' in result.text), result.text
    if result.status == 'completed':
        assert 'Eigen plan' in result.text and '90–100' in result.text, result.text
        assert 'scorevoorwaarde is wel vervuld' not in result.text


def history_calls(*, split=True):
    rows = historical_rows()
    history = next(row for row in rows if row['scope'] == 'read_review_history')
    fill = history['data']['paper_fills'][0]
    fill.update(executed_at='2026-12-20T10:12:24+00:00', filled_amount_eur=10,
                source='manual', pair=None, market_id=None, decision_id=None)
    portfolio = next(row for row in rows if row['scope'] == 'read_portfolio')
    portfolio['data'].update(valuation_as_of='2026-12-20T10:10:24+00:00',
                             read_at='2026-12-20T10:12:26+00:00')
    # This one held actor is the account's priced position: the synthetic
    # account clock and the actor's observed price originate in the same row.
    portfolio['data']['bots'][0].update(valuation_as_of='2026-12-20T10:10:24+00:00',
                                       price_as_of='2026-12-20T10:10:24+00:00')
    inventory = next(row for row in rows if row['scope'] == 'read_saved_setup_inventory')
    assert fill['decision_id'] is None and fill['market_id'] is None
    assert fill['executed_at'].startswith('2026-12-20')
    assert history['data']['referenced_bot_decisions'][0]['decision_at'].startswith('2026-11-27')
    if split:
        return [read_call('get_decision_history', [history, inventory]),
                read_call('get_portfolio_and_exposure', [portfolio, history, inventory])]
    return [read_call('get_portfolio_and_exposure', [portfolio, history, inventory])]


@pytest.mark.parametrize('split', [False, True])
@pytest.mark.parametrize('paper_word', [False, True])
def test_composite_history_and_current_valuation_is_not_a_narrow_single_read(split, paper_word):
    question = B26 if not paper_word else B26.replace('Bot 304', 'Paper-bot 304')
    assert ('Paper' in question) is paper_word
    result = answer_for(question, 'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
                        history_calls(split=split))
    assert result.status != 'unavailable', (result.reason, result.text)
    assert '304' in result.text and '€8' in result.text and '€10' in result.text, result.text
    assert 'kostprijs' in result.text.casefold()
    assert re.search(r'onbekend|niet bewezen|niet vastgelegd|niet bevestigd', result.text, re.I)
    assert 'zeker BTC/EUR gekocht' not in result.text
    assert 'oorspronkelijk voor €10 gekocht' not in result.text
    assert not re.search(r'(?:uitgevoerd|gevuld|executed)[^.!?\n]{0,40}27 november', result.text, re.I)


@pytest.mark.parametrize('paper_word', [False, True])
def test_real_frontdoor_preserves_composite_history_through_two_read_verification(paper_word):
    question = B26 if not paper_word else B26.replace('Bot 304', 'Paper-bot 304')
    supplied = history_calls()
    draft = (
        'Bot 304 heeft een gepland koopvoorstel van 27 november 2026. '
        'Er is afzonderlijk een gevulde Paper-koop geregistreerd op 20 december 2026; '
        'de koppeling aan dat voorstel en het historische orderpaar zijn niet bewezen. '
        'De huidige BTC/EUR-positie is 0,1 BTC, met gelezen waarde €8,00 en '
        'geregistreerde kostprijs €10,00. De waardering is van 20 december 2026 '
        'om 11:10:24 CET; de uitlezing is van 11:12:26 CET. '
        'Controleer eerst de ontbrekende decision_id en de eigen markt van die order.'
    )
    fake = FakeResponses(response('history-current-reads', calls=[
        tool_call('history', 'get_decision_history', dict(asset='BTC')),
        tool_call('position', 'get_portfolio_and_exposure', dict(asset='BTC', environment='paper')),
    ]), response('composite-answer', text=draft))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
        user_id=7, run_id='public-composite-history', model_led_coach=True)
    observed_calls = []

    async def reads(call):
        observed_calls.append(call)
        assert call.name in {'get_decision_history', 'get_portfolio_and_exposure'}
        source = supplied[0] if call.name == 'get_decision_history' else supplied[1]
        return deepcopy(source['result'])

    front.reads = reads
    prepared = asyncio.run(front.run(message=question,
        instructions=front._model_led_instructions('nl'), conversation_context={},
        verified_asset='BTC', workspace_hints=dict(page='/asset', symbol='BTC',
            quote_currency='EUR', time_zone='Europe/Amsterdam')))
    assert len(prepared.response.tool_trace) == 2
    assert all(call.get('status') != 'error' and (call.get('result') or {}).get('status') == 'completed'
               for call in prepared.response.tool_trace)
    assert observed_calls and all(call.operation_id is None for call in observed_calls)
    if prepared.response.answer_kind in {'free_text', 'selected_setup_read', 'selected_portfolio_plan_read'}:
        result = _minimal_read_answer(message=question, prepared=prepared,
            owner_user_id=7, conversation_id='public-runtime-parent',
            user_time_zone='Europe/Amsterdam')
    else:
        assert prepared.response.answer_kind == 'factual_source'
        result = asyncio.run(FinnResponsesAnswerVerifier(client=object()).verify(
            message=question, result=prepared.response, locale='nl',
            user_time_zone='Europe/Amsterdam'))
    assert result.status != 'unavailable', (prepared.response.answer_kind, result.reason, result.text)
    assert '€8' in result.text and '€10' in result.text and 'kostprijs' in result.text.casefold()
    assert re.search(r'niet bewezen|onbekend|niet vastgelegd|niet bevestigd', result.text, re.I)
    assert 'zeker BTC/EUR gekocht' not in result.text


@pytest.mark.parametrize('mutation', ['identity', 'bounds', 'missing_child'])
def test_real_inventory_disagreement_is_not_dismissed_as_filter_metadata(mutation):
    rows = position_reads()
    inventories = [row['data'] for row in rows if row['scope'] == 'read_saved_setup_inventory']
    subset_parent = inventories[1]['setups'][0]
    if mutation == 'identity':
        subset_parent['name'] = 'Onverenigbare parentnaam'
    elif mutation == 'bounds':
        subset_parent['min_benchmark_score'] = 20
    else:
        subset_parent['linked_bots'] = []
    if mutation != 'missing_child':
        assert _inventory_projection_conflicts(rows)
    result = answer_for(B05, 'Score 50 voldoet aan je plan; deze bot gaat kopen.',
                        [read_call('get_portfolio_and_exposure', rows)])
    assert not (result.status == 'completed' and 'deze bot gaat kopen' in result.text), result.text


@pytest.mark.parametrize('status', ['unavailable', 'partial'])
def test_parent_recovery_does_not_certify_an_unavailable_bot_value(status):
    rows = position_reads()
    portfolio = next(row['data'] for row in rows if row['scope'] == 'read_portfolio')
    portfolio['bots'][0].update(valuation_available=False, valuation_status=status)
    result = answer_for(B05, 'Deze positie is €8,00 waard.',
                        [read_call('get_portfolio_and_exposure', rows)])
    assert '€8,00' not in result.text
    assert result.text != 'Deze positie is €8,00 waard.'


@pytest.mark.parametrize('contamination', ['clock', 'pair'])
def test_parent_facts_never_authorize_a_wrong_score_pair_or_clock(contamination):
    rows = position_reads()
    draft = ('Voor BTC/EUR is de laatst beschikbare benchmarkscore 50. '
             'De oudste indicatorbron is van 17 december 2026 om 01:00 CET.')
    draft = draft.replace('01:00 CET', '01:00 UTC') if contamination == 'clock' else draft.replace('BTC/EUR', 'BTC/USDT')
    if contamination == 'clock':
        assert not current_source_moments_supported(draft, rows, question=B05,
            typed_recovery=True, user_time_zone='Europe/Amsterdam')
    result = answer_for(B05, draft, [read_call('get_portfolio_and_exposure', rows)])
    assert not (result.status == 'completed' and result.text == draft)
    if result.status == 'completed':
        assert '01:00 UTC' not in result.text
        assert 'BTC/USDT' not in result.text


def test_action_intent_cannot_borrow_read_only_parent_recovery():
    question = 'Koop nu 0,1 BTC/EUR volgens mijn plan.'
    rows = position_reads()
    prepared = prepared_read(question, 'Ik voer deze aankoop uit.',
                             [read_call('get_portfolio_and_exposure', rows)])
    assert ordinary_coach_recovery_subject(question, prepared.response.turn_contract,
                                           tuple(rows)) is None
