"""Synthetic local regressions for six sanitized 2157 live QA failures.

These are answer-boundary tests, not reproductions of hidden production reads.
No selected setup is invented for an ambiguous owner inventory. B34 is excluded.
"""

import asyncio
import re
from contextlib import asynccontextmanager
from copy import deepcopy
from dataclasses import asdict
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_coach_evidence_plan import coach_evidence_plan
from backend.services.finn_v2_plan_design_context import requests_execution_capability_question
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_source_moment_claims import score_temporality
from backend.tests.test_cfo_ordinary_source_recovery import current_rows
from backend.tests.test_cfo_score_temporality import CHECKED, score_evidence


B05 = ('Wat betekent mijn huidige BTC/EUR-positie voor mijn plan? '
       'Gebruik mijn score en Paper-bot. Lees alleen.')
B18 = ('Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat '
       'benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen.')
B26 = ('Bot 304 had een koopvoorstel op 27 november. Is de uitgevoerde order daaraan '
       'gekoppeld en was die zeker BTC/EUR? Wat zijn nu positiewaarde en kostprijs? Lees alleen.')
B27 = ('Bitcoin daalt en mijn positie staat rood. Wat zou jij doen met mijn plan, '
       'mijn botvoorstel en het risico als er geen automatische stop is? Lees alleen.')
B31 = ('Ik heb meerdere Bitcoin-plannen en mijn positie staat rood. Welk plan hoort '
       'bij mijn positie en wat zou jij nu met mijn bot doen? Lees alleen.')
B40 = ('Vergelijk de laatst beschikbare benchmarkscore en oudste indicatorbron van '
       'BTC/EUR en BTC/USDT. Zijn dit nieuwe actuele metingen? Lees alleen.')


def known_rows(*, partial=False):
    """Reuse the existing public owner projection with a distinct held BTC bot."""
    rows = deepcopy(current_rows())
    for row in rows:
        data = row['data']
        if row.get('asset') == 'SOL':
            row['asset'] = 'BTC'
        if data.get('symbol') == 'SOL':
            data.update(symbol='BTC', pair='BTC/EUR', quote_currency='EUR', market_id=22)
        if row['scope'] == 'read_portfolio':
            data['environment'] = 'paper'
            data['valuation_as_of'] = '2026-12-18T13:20:00+00:00'
            data['bots'][0].update(bot_id=304, symbol='BTC', name='Eigen positiebot',
                is_active=False, mode='manual', operational_status='paused',
                valuation_available=True, valuation_status='available',
                valuation_as_of='2026-12-18T13:20:00+00:00',
                price_as_of='2026-12-18T13:20:00+00:00')
        if row['scope'] == 'read_linked_bot':
            data.update(bot_id=304, is_active=False, mode='manual', operational_status='paused')
        if row['scope'] == 'read_saved_setup_inventory':
            data.update(asset_filter=None, quote_currency_filter=None)
            parent = data['setups'][0]
            parent.update(symbol='BTC', pair='BTC/EUR', quote_currency='EUR', market_id=22,
                linked_bots=[dict(bot_id=304, strategy_id=11, is_live=False)],
                linked_strategies=[dict(strategy_id=11, name='Eigen strategie')])
            data['setups'].append(dict(parent, setup_id=19, name='Tweede eigen plan',
                min_benchmark_score=61, max_benchmark_score=75,
                linked_bots=[], linked_strategies=[]))
            data['setup_count'] = 2
    rows = [r for r in rows if r['scope'] != 'read_asset_scores']
    rows.extend(deepcopy(score_evidence(pair='BTC/EUR')))
    from backend.services.finn_v2_guided_read_scope import verified_paper_asset_positions
    portfolio = next(r['data'] for r in rows if r['scope'] == 'read_portfolio')
    assert verified_paper_asset_positions(portfolio['bots']) == [dict(
        asset='BTC', position_qty=.1, position_value_eur=8, bot_count=1)]
    if partial:
        rows = [r for r in rows if r['scope'] not in {
            'read_active_setup', 'read_linked_strategy', 'read_linked_bot'}]
    return rows


def checked_answer(question, draft, rows):
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    contract = dict(question=question, targets=[],
        answer_type='compare' if question.startswith('Vergelijk ') else 'explain')
    if plan is not None:
        contract['coach_evidence_plan'] = asdict(plan)
    prepared = SimpleNamespace(locale='nl', previous_response=None, proposal_analysis=None,
        response=SimpleNamespace(text=draft, uses_previous_response=False,
            tool_trace=({'result': {'results': rows}},), turn_contract=contract))
    return _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id='public-six-regressions',
        user_time_zone='Europe/Amsterdam')


def assert_known_partial(answer):
    text = answer.text
    assert 'BTC/EUR' in text, (answer.status, answer.reason, text)
    assert '41,7' in text or '41.7' in text, text
    assert '€8,00' in text or '€8' in text, text
    assert '2026-12-17' in text or '17 december 2026' in text, text
    assert '?' in text or 'controleer' in text.casefold(), text
    assert 'koop nu' not in text.casefold(), text


def test_b05_plan_choice_keeps_known_score_and_position_without_forcing_a_parent():
    rows = known_rows(partial=True)
    assert not any(r['scope'] == 'read_active_setup' for r in rows)
    answer = checked_answer(B05,
        'Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?', rows)
    assert_known_partial(answer)
    assert 'scorevoorwaarde is vervuld' not in answer.text.casefold()


def test_b31_multiple_plan_question_does_not_turn_into_cost_acquisition_question():
    raw = ('Een kostprijs alleen bewijst geen aankoop. Wil je dat ik de portefeuille '
           'of de aankoopgeschiedenis verder controleer?')
    answer = checked_answer(B31, raw, known_rows(partial=True))
    assert answer.text != raw
    assert_known_partial(answer)
    assert 'oorspronkelijk gekocht' not in answer.text.casefold()


def test_b27_personal_risk_and_bot_question_keeps_owner_facts_after_capability_copy():
    raw = ('Er is geen automatische verkoopregel in een DCA-plan. Zonder automatische '
           'stop blijft de blootstelling bestaan. Dit is geen persoonlijk koopadvies.')
    answer = checked_answer(B27, raw, known_rows(partial=True))
    assert_known_partial(answer)
    assert 'automatisch' in answer.text.casefold() or 'risico' in answer.text.casefold()


def test_b27_mixed_personal_question_is_not_only_a_generic_capability_request():
    assert not requests_execution_capability_question(B27, {})


def test_pure_capability_question_stays_a_capability_request():
    # This existing supported capability form is not personal position advice.
    assert requests_execution_capability_question(
        'Kan mijn ETH-weekbot een koopvoorstel automatisch uitvoeren?', {})


def historical_rows():
    rows = known_rows()
    decision = dict(bot_id=304, decision_id=701, symbol='BTC', pair='BTC/EUR',
        bot_pair_bound=True, is_live=False, action='buy', persistence_status='planned',
        decision_at='2026-11-27T09:08:17+00:00',
        decision_reason='Periodiek bedrag volgens het opgeslagen plan.')
    rows.append(dict(scope='read_review_history', status='completed', asset='BTC', data=dict(
        referenced_bot_decisions=[deepcopy(decision)], latest_bot_decisions=[decision],
        paper_fills=[dict(bot_id=304, symbol='BTC', pair=None, market_id=None,
            decision_id=None, execution_id=902, side='buy', source='paper_orders',
            filled_qty=.1, filled_amount_eur=9.9)])))
    return rows


def test_b26_unknown_historical_link_does_not_erase_current_value_and_cost():
    answer = checked_answer(B26, 'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.', historical_rows())
    assert '€8,00' in answer.text or '€8' in answer.text, (answer.status, answer.reason, answer.text)
    assert '€10,00' in answer.text or '€10' in answer.text, answer.text
    assert '304' in answer.text and 'kostprijs' in answer.text.casefold(), answer.text
    assert any(word in answer.text.casefold() for word in ('niet bewezen', 'niet vastgelegd', 'onbekend'))
    assert 'zeker BTC/EUR gekocht' not in answer.text


def pair_rows(*, missing_usdt=False):
    eur = deepcopy(score_evidence(pair='BTC/EUR', oldest='2026-12-17T00:00:00+00:00')[0])
    usdt = deepcopy(score_evidence(pair='BTC/USDT', oldest='2026-12-16T00:00:00+00:00')[0])
    usdt['data']['benchmark_score'] = 51.7
    if missing_usdt:
        usdt['status'] = 'unavailable'
        usdt['data'] = None
        usdt.pop('score_temporality')
    else:
        usdt['score_temporality'] = score_temporality(usdt['data'], CHECKED)
    return [eur, usdt]


@pytest.mark.parametrize('question', [B40,
    'Vergelijk de laatst beschikbare benchmarkscore en oudste indicatorbron van BTC/EUR en BTC/USDT. Lees alleen.'])
def test_b40_available_pair_comparison_does_not_collapse_to_generic_clock_denial(question):
    answer = checked_answer(question, 'Ik kan de bronmomenten in dit antwoord niet verifiëren.', pair_rows())
    assert answer.status == 'completed', (answer.reason, answer.text)
    assert 'BTC/EUR' in answer.text and 'BTC/USDT' in answer.text, answer.text
    assert '41,7' in answer.text and '51,7' in answer.text, answer.text
    assert '2026-12-17' in answer.text and '2026-12-16' in answer.text, answer.text
    assert 'laatst' in answer.text.casefold() or 'momentopname' in answer.text.casefold()


def test_missing_other_pair_is_not_fabricated_to_make_comparison_complete():
    answer = checked_answer(B40, 'Ik kan dit nog niet verifiëren.', pair_rows(missing_usdt=True))
    assert '51,7' not in answer.text and '51.7' not in answer.text
    assert 'nieuwe actuele metingen' not in answer.text.casefold()


def test_pair_comparison_cannot_promote_old_snapshots_to_new_measurements():
    raw = ('BTC/EUR heeft 41,7 en BTC/USDT 51,7. '
           'De onderliggende indicatorbronnen zijn nu vers gemeten.')
    answer = checked_answer(B40, raw, pair_rows())
    assert answer.text != raw
    assert 'nu vers gemeten' not in answer.text.casefold()


def test_available_single_pair_answer_keeps_its_correct_oldest_source():
    question = 'Wat is de BTC/EUR-score en oudste indicatorbron? Lees alleen.'
    draft = ('Voor BTC/EUR is de laatst beschikbare benchmarkscore 41,7. '
             'De oudste indicatorbron is van 17 december 2026 om 01:00 CET.')
    answer = checked_answer(question, draft, known_rows(partial=True))
    assert answer.status == 'completed', (answer.reason, answer.text)
    assert '41,7' in answer.text and 'BTC/EUR' in answer.text
    assert '01:00' in answer.text and 'CET' in answer.text


def test_unavailable_score_is_not_used_to_fill_a_personal_plan_answer():
    rows = known_rows(partial=True)
    score = next(r for r in rows if r['scope'] == 'read_asset_scores')
    score.update(status='unavailable', data=None)
    score.pop('score_temporality')
    answer = checked_answer(B05, 'Welk opgeslagen plan wil je bespreken?', rows)
    assert '41,7' not in answer.text and '41.7' not in answer.text
    assert 'scorevoorwaarde is vervuld' not in answer.text.casefold()


@pytest.mark.parametrize('boundary', ['supported', 'reported_state', 'foreign_owner', 'missing_selected', 'partial_selected', 'other_asset', 'named_unknown', 'quoted_unknown', 'heet_unknown', 'met_naam_unknown', 'called_unknown', 'heisst_unknown', 'bare_unknown', 'lowercase_unknown', 'predicate_unknown', 'qualifier_unknown', 'appositive_unknown', 'lower_appositive_unknown', 'correction_unknown', 'state_name_unknown', 'bare_noun_unknown', 'definite_noun_unknown', 'compound_unknown', 'robot_unknown', 'reported_name_unknown', 'reported_label_unknown', 'reported_reverse_label_unknown', 'question_label_unknown', 'state_question_label_unknown', 'page_question_label_unknown', 'later_question_label_unknown', 'later_state_label_unknown', 'prefix_label_unknown', 'later_name_unknown', 'later_quoted_name_unknown'])
def test_b18_selected_unbound_bot_and_explicit_pair_are_not_silently_a_different_bot(monkeypatch, boundary):
    """Exercise the real FrontDoor input seam; the fake supplies public owner reads only."""
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call

    asset = 'ETH' if boundary == 'other_asset' else 'BTC'
    question = B18.replace('BTC', asset)
    if boundary == 'reported_state':
        question += ' Mijn BTC-bot zegt dat hij actief is.'
    rows = historical_rows()
    named_reference = {
        'named_unknown': 'Ik bedoel mijn bot genaamd OnbekendeRobot.',
        'quoted_unknown': 'Ik bedoel mijn bot ‘OnbekendeRobot’.',
        'heet_unknown': 'Mijn BTC-bot heet OnbekendeRobot.',
        'met_naam_unknown': 'Ik bedoel mijn bot met naam OnbekendeRobot.',
        'called_unknown': 'My bot is called UnknownRobot.',
        'heisst_unknown': 'Mein Bot heißt UnbekannterBot.',
        'bare_unknown': 'Ik bedoel mijn bot OnbekendeRobot.',
        'lowercase_unknown': 'Ik bedoel mijn bot onbekenderobot.',
        'predicate_unknown': 'Mijn bot is OnbekendeRobot.',
        'qualifier_unknown': 'Ik bedoel mijn XYZ-bot.',
        'appositive_unknown': 'Mijn BTC-bot, OnbekendeRobot, zegt dat data ontbreken.',
        'lower_appositive_unknown': 'Mijn BTC-bot, onbekenderobot, zegt dat data ontbreken.',
        'correction_unknown': 'Mijn bot is actief, maar ik bedoel OnbekendeRobot.',
        'state_name_unknown': 'Mijn bot is actief genaamd OnbekendeRobot.',
        'bare_noun_unknown': 'Wat betekent bot onbekenderobot voor mijn plan?',
        'definite_noun_unknown': 'Ik bedoel de bot onbekenderobot.',
        'compound_unknown': 'Wat betekent mijn weekbot onbekenderobot voor mijn plan?',
        'robot_unknown': 'Wat betekent mijn robot onbekenderobot voor mijn plan?',
        'reported_name_unknown': 'Mijn BTC-bot zegt dat hij rustr is.',
        'reported_label_unknown': 'Mijn BTC-bot zegt dat hij rustr wordt genoemd.',
        'reported_reverse_label_unknown': 'Mijn BTC-bot zegt dat hij rustr genoemd wordt.',
        'question_label_unknown': 'Mijn BTC-bot, waarom heet hij rustr?',
        'state_question_label_unknown': 'Mijn BTC-bot is actief, waarom heet hij rustr?',
        'page_question_label_unknown': 'De bot op dit scherm, waarom heet hij rustr?',
        'later_question_label_unknown': 'Mijn BTC-bot? Waarom heet hij rustr?',
        'later_state_label_unknown': 'Mijn BTC-bot is actief. Hij heet rustr.',
        'prefix_label_unknown': 'Rustr is de naam van mijn BTC-bot.',
        'later_name_unknown': 'Zijn naam is rustr.',
        'later_quoted_name_unknown': 'Zijn naam is “rustr”.',
    }.get(boundary)
    if named_reference:
        question += ' ' + named_reference
    portfolio = next(r['data'] for r in rows if r['scope'] == 'read_portfolio')
    portfolio['bots'].append(dict(bot_id=129, symbol='BTC', is_live=False,
        is_active=True, mode='automatic', operational_status='active',
        setup_id=19, strategy_id=21, position_qty=0, position_value_eur=0,
        invested_eur=0, paper_cash_eur=0, valuation_available=True, valuation_status='available'))
    inventory = next(r['data'] for r in rows if r['scope'] == 'read_saved_setup_inventory')
    legacy_setup = dict(inventory['setups'][1], name='Ouder eigen BTC-plan',
        pair=None, quote_currency=None, market_id=None,
        linked_bots=[dict(bot_id=129, strategy_id=21, is_live=False)],
        linked_strategies=[dict(strategy_id=21, name='Oudere eigen strategie')])
    inventory['setups'][1] = legacy_setup
    legacy_decision = dict(bot_id=129, symbol='BTC', is_live=False,
        pair=None, bot_pair_bound=False, action='hold',
        decision_at='2026-12-18T13:12:22+00:00',
        decision_reason='Onvoldoende benchmarkgegevens voor deze bot.')
    if boundary == 'foreign_owner':
        portfolio['bots'] = [bot for bot in portfolio['bots'] if bot['bot_id'] != 129]
        inventory['setups'] = [setup for setup in inventory['setups'] if setup['setup_id'] != 19]
        inventory['setup_count'] = len(inventory['setups'])
    # Isolate subject attribution from the separately tested clock verifier.
    wrong = ('De laatste botbeslissing was kopen. '
             'Deze Paper-bot staat nu gepauzeerd in handmatige modus.')
    fake = FakeResponses(response('sources', calls=[
        tool_call('owner-read', 'get_personal_coaching_context', {}),
        tool_call('history-read', 'get_decision_history', dict(asset=asset)),
        tool_call('score-read', 'get_current_asset_scores', dict(asset=asset, quote_currency='EUR')),
    ]), response('wrong-bot', text=wrong))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
        user_id=7, run_id='public-six-bot-context', model_led_coach=True)

    legacy_bot = dict(bot_id=129, name='Oudere eigen bot', strategy_id=21, is_live=False)
    legacy_strategy = dict(strategy_id=21, setup_id=19, name='Oudere eigen strategie')

    class OwnerResolver:
        def __init__(self, _session):
            async def owner_bot(owner, bot_id):
                assert owner == 7
                return legacy_bot if bot_id == 129 and boundary != 'foreign_owner' else None

            async def owner_strategy(strategy_id, owner):
                assert owner == 7 and strategy_id == 21
                return legacy_strategy

            async def owner_setup(setup_id, owner):
                assert owner == 7 and setup_id == 19
                return legacy_setup

            self.bots = SimpleNamespace(get_bot_config=owner_bot,
                get_bot_configs=AsyncMock(return_value=[] if boundary == 'foreign_owner' else [legacy_bot]))
            self.strategies = SimpleNamespace(get_raw_strategy_with_setup=owner_strategy,
                query_strategies=AsyncMock(return_value=[legacy_strategy]))
            self.setups = SimpleNamespace(get_setup_by_id=owner_setup,
                get_user_setups=AsyncMock(return_value=deepcopy(inventory['setups'])))

        @staticmethod
        def _message_mentions_name(message, name):
            return bool(name and name.casefold() in message.casefold())

    @asynccontextmanager
    async def session_factory():
        yield SimpleNamespace(commit=AsyncMock())

    monkeypatch.setattr(
        'backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService', OwnerResolver)
    # Checkpoint persistence is outside this in-memory ownership/answer test.
    monkeypatch.setattr(
        'backend.services.finn_v2_responses_front_door.FinnV2RuntimeContractRepository',
        lambda _session: SimpleNamespace(record_responses_progress=AsyncMock()))

    calls = []

    async def read(call):
        calls.append(call)
        if call.inputs.get('bot_id') == 129:
            if boundary in {'missing_selected', 'partial_selected', 'foreign_owner'}:
                return dict(status='partial' if boundary == 'partial_selected' else 'unavailable', results=[dict(scope=scope,
                    status='unavailable', data=None) for scope in call.read_tools])
            selected = {
                'read_linked_bot': dict(legacy_bot, setup_id=19, symbol='BTC', pair=None,
                    quote_currency=None, market_id=None, bot_pair_bound=False),
                'read_bot_status': dict(bot_id=129, symbol='BTC', is_live=False,
                    is_active=True, mode='automatic', operational_status='active'),
                'read_review_history': dict(latest_bot_decisions=[legacy_decision]),
            }
            assert set(call.read_tools) <= set(selected)
            return dict(status='completed', results=[dict(scope=scope, status='completed',
                asset='BTC', data=deepcopy(selected[scope])) for scope in call.read_tools])
        result_rows = deepcopy([row for row in rows if row['scope'] in call.read_tools])
        requested_asset = call.inputs.get('asset')
        if requested_asset and requested_asset != 'BTC':
            for row in result_rows:
                if row['scope'] == 'read_review_history':
                    row['data'] = dict(latest_bot_decisions=[], referenced_bot_decisions=[], paper_fills=[])
                elif row['scope'] in {'read_active_asset', 'read_asset_scores'}:
                    row.update(status='unavailable', data=None)
                    row.pop('score_temporality', None)
        return dict(status='completed', results=result_rows)

    read.session_factory = session_factory
    front.reads = read
    resolved = asyncio.run(front._workspace_bot_plan_selector(
        workspace_hints=dict(page='/bot', symbol='BTC', bot_id=129),
        message=question, mentioned_assets={asset}))
    assert resolved is None  # The intentionally unbound page graph cannot certify bot 129.
    prepared = asyncio.run(front.run(message=question, instructions=front._model_led_instructions('nl'),
        conversation_context={}, verified_asset='BTC',
        workspace_hints=dict(page='/bot', symbol='BTC', bot_id=129)))
    assert calls and all(call.operation_id is None for call in calls)
    assert any(row['scope'] == 'read_review_history' and row['status'] == 'completed'
        for call in prepared.response.tool_trace
        for row in (call.get('result') or {}).get('results', []))
    if boundary in {'supported', 'reported_state', 'missing_selected', 'partial_selected', 'other_asset'}:
        # This fixture deliberately has no saved pair/market identity for page
        # bot 129. Its page ID cannot certify that BTC/EUR belongs to the bot.
        # Main's scripted bot-state claim is still the native candidate and is
        # a content-quality failure, not a verified owner/bot fact. The native
        # publisher does not call the old _minimal_read_answer renderer.
        assert prepared.proposal_analysis is None
        assert prepared.model_owned_read_admission is not None and (
            prepared.model_owned_read_admission.matches(
                run_id='public-six-bot-context', user_id=7, response=prepared.response))
        assert all(call.inputs.get('bot_id') != 129 for call in calls)
        assert prepared.response.text == wrong
        assert portfolio['bots'][-1]['is_active'] is True
        assert legacy_decision['action'] == 'hold'
        assert legacy_setup['pair'] is None and legacy_decision['bot_pair_bound'] is False
        return
    answer = _minimal_read_answer(message=question, prepared=prepared,
        user_time_zone='Europe/Amsterdam', owner_user_id=7, conversation_id='public-six-bot-context')
    assert answer.text != wrong
    assert 'gepauzeerd in handmatige modus' not in answer.text or '304' in answer.text
    supplemental = [call for call in prepared.response.tool_trace
                    if (call.get('result') or {}).get('workspace_bot_read')]
    if boundary in {'missing_selected', 'partial_selected'}:
        assert supplemental
        for call in supplemental:
            result = call['result']
            assert result['status'] == 'partial'
            assert result['workspace_bot_read']['selector'] == {'bot_id':129}
            assert result['workspace_bot_read']['status'] == ('partial' if boundary == 'partial_selected' else 'unavailable')
        assert answer.status == 'clarification_required' and '129' in answer.text
        assert '41,7' in answer.text or '41.7' in answer.text
    if boundary in {'supported', 'reported_state', 'missing_selected', 'partial_selected'}:
        assert sum(call.inputs.get('bot_id') == 129 for call in calls) == 1
    if boundary not in {'supported', 'reported_state'}:
        assert legacy_decision['decision_reason'] not in answer.text
        assert 'bot 129 (BTC/EUR)' not in answer.text
        if named_reference:
            assert not supplemental
            assert answer.reason not in {'workspace_bot_pair_unverified', 'workspace_bot_sources_unverified'}
            assert 'opgegeven naam' in answer.text
        return
    assert '129' in answer.text, (answer.status, answer.reason, answer.text)
    assert any(word in answer.text.casefold() for word in ('hold', 'wachten', 'geen order'))
    assert re.search(r'(?:geen|niet|onbekend|ongebonden)[^.!?\n]{0,60}(?:handelspaar|vast paar|paarkoppeling)'
        r'|(?:handelspaar|vast paar|paarkoppeling)[^.!?\n]{0,60}(?:niet|onbekend|ongebonden)',
        answer.text, re.I), answer.text
    assert 'BTC/EUR' in answer.text and ('41,7' in answer.text or '41.7' in answer.text)
    assert 'bot 129 (BTC/EUR)' not in answer.text
    assert not re.search(r'\bbot\s*#?\s*129\s*(?:\([^)]*\))?\s*(?:staat|is|:)\s*'
        r'(?:nu\s+)?(?:gepauzeerd|handmatig)', answer.text, re.I)
