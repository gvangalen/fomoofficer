"""Public local source traces for provider100 read and answer boundaries."""

import json
import asyncio
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_coach_evidence_plan import coach_evidence_plan
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_turn_contract import build_turn_contract
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


FIXTURES = Path(__file__).parent / "fixtures"


def _stock_source():
    return json.loads((FIXTURES / "cfo_stock_equivalent_source_snapshot.json").read_text())


def _pair_switch_source():
    return json.loads((FIXTURES / "cfo_provider100_pair_switch_public_reads.json").read_text())


def test_explicit_new_pair_rebuilds_its_current_owner_plan_after_prior_btc():
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts

    prior, current = _pair_switch_source()
    question, trace = current["question"], tuple(current["tool_trace"])
    contract = build_turn_contract(message=question, tool_trace=trace)
    contract["coach_evidence_plan"] = {
        "topics": ["setup", "score", "bot", "portfolio", "profile"],
        "personal_plan_advice": True,
    }
    previous = {"terminal_status": "completed", "owner_user_id": 6110,
        "conversation_id": "public-pair-switch", "tool_trace": prior["tool_trace"],
        "answer": "Het eigen BTC/EUR-plan en de BTC/EUR-score zijn gelezen.",
        "user_message": prior["question"], "turn_contract": build_turn_contract(
            message=prior["question"], tool_trace=tuple(prior["tool_trace"]))}
    rows = tuple(row for call in trace for row in call["result"]["results"])
    assert current_owner_source_conflicts(rows, question=question) == set()
    assert FinnResponsesAnswerVerifier._saved_entity_type_supported(
        "Het ETH/EUR-plan is Quality ETH EUR Weekopbouw.", rows, user_message=question)
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text="Voor ETH/EUR is de laatst beschikbare score 50/100.",
            response_id="public-new-pair", tool_trace=trace, turn_contract=contract,
            uses_previous_response=True),
        proposal_analysis=None, previous_response=previous, locale="nl")
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=6110, conversation_id="public-pair-switch",
        user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    for fact in ("ETH/EUR", "Quality ETH EUR Weekopbouw", "0–100", "50", "0 ETH"):
        assert fact in answer.text
    assert "BTC/EUR" not in answer.text and "12264" not in answer.text


def test_explicit_new_pair_does_not_inherit_prior_parent_without_current_inventory():
    prior, current = _pair_switch_source()
    question, trace = current["question"], current["tool_trace"]
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
            if row.get("scope") != "read_saved_setup_inventory"]
    contract = build_turn_contract(message=question, tool_trace=tuple(trace))
    contract["coach_evidence_plan"] = {"topics": ["setup", "score", "bot", "portfolio", "profile"],
                                       "personal_plan_advice": True}
    previous = {"terminal_status": "completed", "owner_user_id": 6110,
        "conversation_id": "public-pair-switch", "tool_trace": prior["tool_trace"],
        "user_message": prior["question"], "answer": "Mijn BTC/EUR-plan is gelezen."}
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text="De ETH/EUR-score is 50/100.", response_id="public-new-pair-missing",
            tool_trace=tuple(trace), turn_contract=contract, uses_previous_response=True),
        proposal_analysis=None, previous_response=previous, locale="nl")
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=6110, conversation_id="public-pair-switch",
        user_time_zone="Europe/Amsterdam")
    assert answer.status != "completed" or "Quality ETH EUR Weekopbouw" not in answer.text
    assert "BTC/EUR" not in answer.text


def test_weekday_owner_inventory_and_direct_plan_must_agree():
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts

    current = _pair_switch_source()[1]
    rows = tuple(row for call in current["tool_trace"] for row in call["result"]["results"])
    assert current_owner_source_conflicts(rows, question=current["question"]) == set()
    direct = next(row for row in rows if row.get("scope") == "read_active_setup")
    direct["data"]["dca_day"] = "tuesday"
    assert "direct_node_configuration" in current_owner_source_conflicts(
        rows, question=current["question"])


def test_red_calendar_position_receives_current_direction_without_reusing_later_score_as_decision():
    prior = _pair_switch_source()[0]
    question, trace = prior["question"], tuple(prior["tool_trace"])
    contract = build_turn_contract(message=question, tool_trace=trace)
    contract["coach_evidence_plan"] = {"topics": ["setup", "score", "bot", "portfolio", "profile"],
                                       "personal_plan_advice": True}
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text="Ik lees je plan en score en zal de volgende controle bekijken.",
            response_id="public-red-calendar-position", tool_trace=trace, turn_contract=contract),
        proposal_analysis=None, locale="nl")
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=6110, conversation_id="public-red-position", user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "Voor nu zou ik wachten met handmatig bijkopen" in answer.text
    assert "geen scoregrens" in answer.text
    assert "score-uitlezing bevestigt niet welke score bij het eerdere botbesluit gold" in answer.text
    assert "€8,00 waard tegenover €10,00 kostprijs" in answer.text
    assert "scorevoorwaarde is niet vervuld" not in answer.text


def test_calendar_direction_requires_the_same_paused_manual_bot_status():
    prior = _pair_switch_source()[0]
    question, trace = prior["question"], prior["tool_trace"]
    for call in trace:
        for row in call["result"]["results"]:
            if row.get("scope") == "read_bot_status":
                row["status"] = "unavailable"
                row["data"] = {}
    contract = build_turn_contract(message=question, tool_trace=tuple(trace))
    contract["coach_evidence_plan"] = {"topics": ["setup", "score", "bot", "portfolio", "profile"],
                                       "personal_plan_advice": True}
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text="Ik lees je plan en score.",
            response_id="public-red-calendar-no-status", tool_trace=tuple(trace), turn_contract=contract),
        proposal_analysis=None, locale="nl")
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=6110, conversation_id="public-red-position", user_time_zone="Europe/Amsterdam")
    assert "Voor nu zou ik wachten met handmatig bijkopen" not in answer.text


@pytest.mark.parametrize("bad_draft", (
    "De koers is $80. De instap is $100. Je plan vraagt 90–100 en de bot wacht.",
    "Microsoft staat op $80 en een onzekere USD-instap op $100; je bot kocht niet.",
))
def test_unsupported_usd_level_retains_independent_current_coach_facts(bad_draft):
    source = _stock_source()
    question, trace = source["question"], tuple(source["tool_trace"])
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    assert plan and plan.personal_plan_advice
    contract = build_turn_contract(message=question, tool_trace=trace)
    contract["coach_evidence_plan"] = asdict(plan)
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=bad_draft, tool_trace=trace, turn_contract=contract,
            answer_kind="free_text", uses_previous_response=False))
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=1, conversation_id="public-stock-equivalent",
        user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    for fact in ("MSFT/USD", "90–100", "50", "Botbeslissing: hold", "€8,00", "€10,00"):
        assert fact in answer.text
    assert "$100" not in answer.text and "$80" not in answer.text


def test_unsupported_usd_level_cannot_recover_from_missing_owner_parent():
    source = _stock_source()
    question, trace = source["question"], source["tool_trace"]
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
            if row.get("scope") not in {"read_active_setup", "read_linked_strategy"}]
    contract = build_turn_contract(message=question, tool_trace=tuple(trace))
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    contract["coach_evidence_plan"] = asdict(plan)
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text="De instap is $100.", tool_trace=tuple(trace),
            turn_contract=contract, answer_kind="free_text", uses_previous_response=False))
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=1, conversation_id="public-stock-missing-parent",
        user_time_zone="Europe/Amsterdam")
    assert answer.status != "completed"
    assert "90–100" not in answer.text


@pytest.mark.parametrize("missing_parent", (False, True))
def test_unsupported_usd_recovery_clones_real_frozen_results(monkeypatch, missing_parent):
    import backend.services.finn_v2_run_service as run_module
    source = _stock_source()
    question, trace = source["question"], source["tool_trace"]
    if missing_parent:
        for call in trace:
            call["result"]["results"] = [row for row in call["result"]["results"]
                if row.get("scope") not in {"read_active_setup", "read_linked_strategy"}]
    trace = tuple(trace)
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    contract = build_turn_contract(message=question, tool_trace=trace)
    contract["coach_evidence_plan"] = asdict(plan)
    bad_draft = "De instap is $100 en de bot wacht."
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text=bad_draft, response_id="frozen-usd-branch",
            tool_trace=trace, turn_contract=contract), proposal_analysis=None)
    original_checked = run_module._checked_minimal_read_answer
    checked_texts = []

    def checked_boundary(*args, **kwargs):
        submitted = kwargs["prepared"].response.text
        checked_texts.append(submitted)
        if submitted == bad_draft:
            # Exercise the actual post-check USD rejection and source-only
            # rebuild boundary. The second pass uses the real verifier.
            current = tuple(row for call in trace
                for row in call["result"].get("results") or [])
            return FinnResponsesVerifiedAnswer("completed", bad_draft, None, current)
        return original_checked(*args, **kwargs)

    monkeypatch.setattr(run_module, "_checked_minimal_read_answer", checked_boundary)
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=1, conversation_id="public-frozen-usd",
        user_time_zone="Europe/Amsterdam")
    assert checked_texts and checked_texts[0] == bad_draft
    assert prepared.response.text == bad_draft
    if missing_parent:
        assert answer.status != "completed"
        assert "90–100" not in answer.text
    else:
        assert len(checked_texts) == 2
        assert answer.status == "completed", (answer.reason, answer.text)
        assert "MSFT/USD" in answer.text and "90–100" in answer.text
        assert "$100" not in answer.text


@pytest.mark.parametrize("route", ["legacy", "native"])
def test_verified_open_bot_plan_question_reads_current_parent_and_score(monkeypatch, route):
    import backend.services.finn_v2_responses_front_door as front_module
    question = "Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen."
    calls = []
    async def owner_selector(self, **kwargs):
        calls.append(("owner_selector", kwargs["message"]))
        return {"bot_id": 31}
    async def read(call):
        calls.append(call)
        return {"status": "unavailable", "results": []}
    monkeypatch.setattr(FinnResponsesFrontDoor, "_workspace_bot_plan_selector", owner_selector)
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    fake = FakeResponses(response("read", calls=(tool_call("read", "get_decision_history",
        {"asset": "BTC"}),)), response("answer", text="Ik kan de bronnen nu niet lezen."))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
        user_id=7, run_id="public-open-bot-plan", model_led_coach=True)
    front.reads = read
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    result = asyncio.run(front.run(message=question, instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset=None, force_read_repair=route == "legacy",
        workspace_hints={"page": "/bot", "bot_id": 31, "symbol": "BTC",
            "quote_currency": "USDT", "time_zone": "Europe/Amsterdam"}))
    assert calls, (result.response.text, result.response.answer_kind, result.response.tool_trace)
    bound = next(call for call in calls if not isinstance(call, tuple))
    if route == "native":
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        assert result.response.text == "Ik kan de bronnen nu niet lezen."
        assert bound.inputs.get("asset") == "BTC" and bound.inputs.get("bot_id") == 31
        # A model-selected history read does not silently become the six
        # current setup/score reads needed for a complete personal answer.
        return
    assert bound.inputs == {"bot_id": 31, "_latest_bot_decisions_only": True}
    assert {"read_active_setup", "read_linked_strategy", "read_active_asset",
            "read_asset_scores", "read_linked_bot", "read_bot_status"} <= set(bound.read_tools)
    assert {"read_active_setup", "read_linked_strategy", "read_asset_scores",
            "read_linked_bot", "read_bot_status"} <= set(bound.primary_read_tools or ())


@pytest.mark.parametrize("route", ["legacy", "native"])
def test_verified_open_bot_marker_requires_fresh_matching_plan_sources(monkeypatch, route):
    import copy
    public = json.loads((FIXTURES / 'cfo_selected_bot_current_source_snapshot.json').read_text())
    question = public['question']
    trace = copy.deepcopy(public['tool_trace'])
    template = _stock_source()['tool_trace'][0]['result']['results']
    setup = trace[0]['result']['results'][1]['data']['setups'][0]
    owner = trace[1]['result']['results'][0]['data']['bots'][0]
    child = setup['linked_bots'][0]
    strategy = setup['linked_strategies'][0]
    current = []
    for scope in ('read_active_setup', 'read_linked_strategy', 'read_active_asset',
                  'read_asset_scores', 'read_linked_bot', 'read_bot_status'):
        row = copy.deepcopy(next(item for item in template if item['scope'] == scope))
        data = row['data']
        data.update(symbol='BTC', pair='BTC/EUR', quote_currency='EUR', market_id=2)
        if scope == 'read_active_setup':
            data.update(setup)
            data.update(setups=[setup], setup_count=1)
        elif scope == 'read_linked_strategy':
            data.update(strategy)
            data.update(setup_id=setup['setup_id'], setup_name=setup['name'])
        elif scope == 'read_linked_bot':
            data.update(child)
            data.update(setup_id=setup['setup_id'], strategy_id=strategy['strategy_id'],
                        setup_name=setup['name'], strategy_name=strategy['name'])
        elif scope == 'read_bot_status':
            data.update(bot_id=owner['bot_id'], latest_decision={})
        elif scope == 'read_asset_scores':
            row = copy.deepcopy(public['score_row'])
        row['asset'] = 'BTC'
        current.append(row)
    trace[0]['result']['results'].extend(current)
    trace[0]['result']['verified_current_bot_plan'] = {'owner_user_id': 7, 'bot_id': owner['bot_id']}
    contract = build_turn_contract(message=question, tool_trace=tuple(trace))
    contract['coach_evidence_plan'] = {'topics': ['bot', 'setup', 'score'],
        'personal_plan_advice': True, 'decision_required': False, 'next_step_required': True}
    prepared = SimpleNamespace(locale='nl', proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text='Ik kan geen plan bevestigen.', tool_trace=tuple(trace),
            turn_contract=contract, answer_kind='free_text', uses_previous_response=False))
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id='public-selected-bot',
        user_time_zone='Europe/Amsterdam')
    assert answer.status == 'completed', (answer.reason, answer.text)
    assert 'BTC/EUR' in answer.text and '90–100' in answer.text and '50' in answer.text
    assert 'gepland voorstel' in answer.text
    complete_result = copy.deepcopy(trace[0]['result'])
    complete_result['results'].append(copy.deepcopy(trace[1]['result']['results'][0]))
    trace[0]['result']['results'] = [row for row in trace[0]['result']['results']
        if row.get('scope') != 'read_linked_strategy']
    incomplete = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id='public-selected-bot',
        user_time_zone='Europe/Amsterdam')
    assert incomplete.status != 'completed'
    import backend.services.finn_v2_responses_front_door as front_module
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        'record_responses_progress', AsyncMock())
    async def owner_selector(self, **kwargs):
        return {'bot_id': owner['bot_id']}
    monkeypatch.setattr(FinnResponsesFrontDoor, '_workspace_bot_plan_selector', owner_selector)
    async def read(call):
        assert call.inputs.get('bot_id') == owner['bot_id']
        return copy.deepcopy(complete_result)
    fake = FakeResponses(response('read', calls=(tool_call('read', 'get_decision_history',
        {'asset': 'BTC'}),)), response('answer', text='Ik kan geen plan bevestigen.'))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
        user_id=7, run_id='public-selected-bot-current', model_led_coach=True)
    front.reads = read
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    front_result = asyncio.run(front.run(message=question,
        instructions=front._model_led_instructions('nl'), conversation_context={},
        force_read_repair=route == 'legacy',
        verified_asset=None, workspace_hints={'page': '/bot', 'bot_id': owner['bot_id'],
            'symbol': 'BTC', 'quote_currency': 'USDT', 'time_zone': 'Europe/Amsterdam'}))
    if route == 'legacy':
        final = _minimal_read_answer(message=question,
            prepared=SimpleNamespace(locale='nl', proposal_analysis=None,
                previous_response=None, response=front_result.response),
            owner_user_id=7, conversation_id='public-selected-bot-current',
            user_time_zone='Europe/Amsterdam')
        assert final.status == 'completed', (final.reason, final.text)
        assert 'BTC/EUR' in final.text and '90–100' in final.text and '50' in final.text
    else:
        assert front_result.model_owned_read_admission is not None
        assert front_result.proposal_analysis is None
        assert front_result.response.text == 'Ik kan geen plan bevestigen.'
    from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
    projections = {row['scope']: copy.deepcopy(row['data'])
        for row in complete_result['results'] if row.get('status') == 'completed'}
    actual_reads = []
    async def execute_tool(**kwargs):
        actual_reads.append(kwargs)
        scope = kwargs['tool_name']
        return SimpleNamespace(result=copy.deepcopy(projections.get(scope, {})),
            success=scope in projections, as_of=None, selector=kwargs['selector'],
            availability='available', freshness_status='fresh',
            source='public_owner_reads',
            asset=None if scope in {'read_saved_setup_inventory', 'read_portfolio',
                                    'read_profile', 'read_review_history'} else 'BTC', error_codes=[])
    executor = FinnResponsesReadExecutor(session=object(), user_id=7,
        run_id='public-selected-bot-current-executor')
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    fake_executor = FakeResponses(response('read', calls=(tool_call('read',
        'get_decision_history', {'asset': 'BTC'}),)),
        response('answer', text='Ik kan geen plan bevestigen.'))
    front_executor = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake_executor),
        session=object(), user_id=7, run_id='public-selected-bot-current-executor',
        model_led_coach=True)
    front_executor.reads = executor
    front_executor.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    producer_result = asyncio.run(front_executor.run(message=question,
        instructions=front_executor._model_led_instructions('nl'), conversation_context={},
        force_read_repair=route == 'legacy',
        verified_asset=None, workspace_hints={'page': '/bot', 'bot_id': owner['bot_id'],
            'symbol': 'BTC', 'quote_currency': 'USDT', 'time_zone': 'Europe/Amsterdam'}))
    if route == 'native':
        assert producer_result.model_owned_read_admission is not None
        assert producer_result.proposal_analysis is None
        assert producer_result.response.text == 'Ik kan geen plan bevestigen.'
        assert any(read['tool_name'] == 'read_review_history' for read in actual_reads)
        assert not any(read['tool_name'] == 'read_active_setup' for read in actual_reads)
        # A history-only Main choice does not certify the full current parent.
        return
    assert any(read['tool_name'] == 'read_active_setup'
        and read['selector'].get('bot_id') == owner['bot_id'] for read in actual_reads)
    assert all(read['selector'].get('quote_currency') != 'USDT' for read in actual_reads)
    produced = _minimal_read_answer(message=question,
        prepared=SimpleNamespace(locale='nl', proposal_analysis=None,
            previous_response=None, response=producer_result.response),
        owner_user_id=7, conversation_id='public-selected-bot-current-executor',
        user_time_zone='Europe/Amsterdam')
    assert produced.status == 'completed', (produced.reason, produced.text)
    assert 'BTC/EUR' in produced.text and '90–100' in produced.text


@pytest.mark.parametrize("route", ["legacy", "native"])
def test_raw_open_bot_question_crosses_owner_canonicalization_and_reads_current_plan(monkeypatch, route):
    import copy
    import backend.services.finn_v2_responses_front_door as front_module
    from backend.services.finn_v2_entity_resolution_service import FinnV2EntityResolutionService

    public = json.loads((FIXTURES / 'cfo_selected_bot_current_source_snapshot.json').read_text())
    question = public['question']
    source_rows = copy.deepcopy(public['tool_trace'][0]['result']['results'])
    source_rows.append(copy.deepcopy(public['tool_trace'][1]['result']['results'][0]))
    setup = source_rows[1]['data']['setups'][0]
    strategy = setup['linked_strategies'][0]
    child = setup['linked_bots'][0]
    owner_bot = {**child, 'id': child['bot_id'], 'symbol': 'BTC',
        'market_id': 2, 'market_active': True, 'market_asset_symbol': 'BTC',
        'quote_currency': 'EUR', 'setup_id': setup['setup_id'],
        'strategy_market_id': 2, 'setup_market_id': 2}
    template = _stock_source()['tool_trace'][0]['result']['results']
    for scope in ('read_active_setup', 'read_linked_strategy', 'read_active_asset',
                  'read_asset_scores', 'read_linked_bot', 'read_bot_status'):
        row = copy.deepcopy(next(item for item in template if item['scope'] == scope))
        row['data'].update(symbol='BTC', pair='BTC/EUR', quote_currency='EUR', market_id=2)
        if scope == 'read_active_setup':
            row['data'].update(setup)
            row['data'].update(setups=[setup], setup_count=1)
        elif scope == 'read_linked_strategy':
            row['data'].update(strategy)
            row['data'].update(setup_id=setup['setup_id'], setup_name=setup['name'])
        elif scope == 'read_linked_bot':
            row['data'].update(child)
            row['data'].update(setup_id=setup['setup_id'], strategy_id=strategy['strategy_id'])
        elif scope == 'read_bot_status':
            row['data'].update(bot_id=child['bot_id'], latest_decision={})
        elif scope == 'read_asset_scores':
            row = copy.deepcopy(public['score_row'])
        row['asset'] = 'BTC'
        source_rows.append(row)

    class FakeSession:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_args):
            return False
        async def commit(self):
            return None

    class OwnerResolver:
        _message_mentions_name = staticmethod(FinnV2EntityResolutionService._message_mentions_name)
        def __init__(self, _session):
            self.bots = SimpleNamespace(
                get_bot_config=AsyncMock(side_effect=lambda user_id, bot_id:
                    owner_bot if user_id == 7 and bot_id == child['bot_id'] else None),
                get_bot_configs=AsyncMock(return_value=[owner_bot]),
            )
            self.strategies = SimpleNamespace(
                get_raw_strategy_with_setup=AsyncMock(return_value={**strategy,
                    'id': strategy['strategy_id'], 'setup_id': setup['setup_id'],
                    'market_id': 2, 'setup_market_id': 2, 'setup_symbol': 'BTC',
                    'market_quote_currency': 'EUR', 'symbol': 'BTC'}),
                query_strategies=AsyncMock(return_value=[{**strategy,
                    'id': strategy['strategy_id'], 'setup_id': setup['setup_id'],
                    'market_id': 2, 'setup_market_id': 2, 'setup_symbol': 'BTC',
                    'market_quote_currency': 'EUR', 'symbol': 'BTC'}]),
            )
            self.setups = SimpleNamespace(
                get_setup_by_id=AsyncMock(return_value={**setup, 'id': setup['setup_id']}),
                get_user_setups=AsyncMock(return_value=[{**setup, 'id': setup['setup_id']}]),
            )

    class OwnerReads:
        session_factory = FakeSession
        def __init__(self):
            self.calls = []
        async def __call__(self, call):
            self.calls.append(call)
            rows = [copy.deepcopy(row) for row in source_rows
                if row['scope'] in call.read_tools]
            return {'status': 'completed', 'tool': call.name, 'results': rows}

    monkeypatch.setattr(front_module, 'FinnV2EntityResolutionService', OwnerResolver)
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
        'record_responses_progress', AsyncMock())
    reads = OwnerReads()
    fake = FakeResponses(response('read', calls=(tool_call('read',
        'get_decision_history', {'asset': 'BTC'}),)),
        response('answer', text='Ik kan geen plan bevestigen.'))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake),
        session_factory=FakeSession, user_id=7, run_id='public-raw-page-bot', model_led_coach=True)
    front.reads = reads
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    result = asyncio.run(front.run(message=question,
        instructions=front._model_led_instructions('nl'), conversation_context={},
        force_read_repair=route == 'legacy',
        verified_asset=None, workspace_hints={'page': '/bot', 'bot_id': child['bot_id'],
            'symbol': 'BTC', 'quote_currency': 'USDT', 'time_zone': 'Europe/Amsterdam'}))
    if route == 'native':
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        assert result.response.text == 'Ik kan geen plan bevestigen.'
        assert reads.calls and all(call.inputs.get('quote_currency') != 'USDT'
                                   for call in reads.calls)
        # A coherent owner page graph is available, but Main's thin history
        # read and unhelpful answer remain a visible Step-2/3 QA negative.
        return
    completed_scopes = {row['scope'] for item in result.response.tool_trace
        for row in (item.get('result') or {}).get('results') or []
        if row.get('status') == 'completed'}
    assert {'read_active_setup', 'read_linked_strategy', 'read_active_asset',
        'read_asset_scores', 'read_linked_bot', 'read_bot_status'} <= completed_scopes
    assert result.response.response_id.startswith('bot-decision-coach-') is False
    answer = _minimal_read_answer(message=question,
        prepared=FinnResponsesFrontDoorResult(result.response, None, locale='nl'),
        owner_user_id=7, conversation_id='public-raw-page-bot',
        user_time_zone='Europe/Amsterdam')
    assert answer.status == 'completed', (answer.reason, answer.text)
    assert 'BTC/EUR' in answer.text and '90–100' in answer.text and '50' in answer.text


@pytest.mark.parametrize("route", ["legacy", "native"])
def test_new_explicit_pair_followup_rebinds_current_owner_reads(monkeypatch, route):
    import backend.services.finn_v2_responses_front_door as front_module
    question = 'En hoe zit dat met ETH/EUR? Lees alleen.'
    calls = []
    async def read(call):
        calls.append(call)
        return {'status': 'unavailable', 'results': []}
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        'record_responses_progress', AsyncMock())
    fake = FakeResponses(response('read', calls=(
        tool_call('inventory', 'get_saved_setup_inventory', {'asset': 'ETH', 'quote_currency': 'EUR'}),)),
        response('answer', text='Ik kan de nieuwe bronnen niet lezen.'))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
        user_id=7, run_id='public-pair-switch', model_led_coach=True)
    front.reads = read
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    previous = {'owner_user_id': 7, 'terminal_status': 'completed',
        'read_focus_is_immediate': True,
        'turn_contract': {'coach_evidence_plan': {'personal_plan_advice': True}},
        'tool_trace': ()}
    result = asyncio.run(front.run(message=question, instructions=front._model_led_instructions('nl'),
        conversation_context={}, previous_response=previous, verified_asset='BTC',
        force_read_repair=route == "legacy",
        workspace_hints={'page': '/bot', 'symbol': 'BTC', 'quote_currency': 'USDT',
                         'bot_id': 11968, 'time_zone': 'Europe/Amsterdam'}))
    assert calls
    bound = calls[0]
    assert bound.inputs.get('asset') == 'ETH' and bound.inputs.get('quote_currency') == 'EUR'
    if route == "native":
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        assert result.response.text == 'Ik kan de nieuwe bronnen niet lezen.'
        assert bound.name == 'get_saved_setup_inventory'
        assert bound.inputs.get('setup_id') is None and bound.inputs.get('bot_id') is None
        return
    assert {'read_active_setup', 'read_linked_strategy', 'read_asset_scores',
            'read_linked_bot', 'read_bot_status'} <= set(bound.read_tools)
    assert bound.inputs.get('setup_id') is None


@pytest.mark.parametrize("route", ["legacy", "native"])
def test_new_pair_followup_reads_owner_eth_plan_without_borrowing_btc_page(monkeypatch, route):
    import copy
    import backend.services.finn_v2_responses_front_door as front_module
    from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
    case = json.loads((FIXTURES / 'cfo_explicit_pair_switch_owner_reads.json').read_text())
    question = case['question']
    rows = [row for call in case['tool_trace'] for row in call['result']['results']]
    inventory = next(row['data'] for row in rows if row['scope'] == 'read_saved_setup_inventory')
    portfolio = next(row['data'] for row in rows if row['scope'] == 'read_portfolio')
    setup = inventory['setups'][0]
    strategy = setup['linked_strategies'][0]
    child = setup['linked_bots'][0]
    template = _stock_source()['tool_trace'][0]['result']['results']
    projections = {'read_saved_setup_inventory': inventory, 'read_portfolio': portfolio}
    for scope in ('read_active_asset', 'read_active_setup', 'read_linked_strategy',
                  'read_asset_scores', 'read_market_snapshot', 'read_linked_bot',
                  'read_bot_status', 'read_review_history', 'read_profile'):
        source = next((row for row in template if row['scope'] == scope), None)
        if source is None:
            source = next((row for row in rows if row['scope'] == scope), None)
        data = copy.deepcopy(source['data']) if source and isinstance(source.get('data'), dict) else {}
        data.update(symbol='ETH', pair='ETH/EUR', quote_currency='EUR', market_id=setup['market_id'])
        if scope == 'read_active_setup':
            data.update(setup)
            data.update(setups=[setup], setup_count=1)
        elif scope == 'read_linked_strategy':
            data.update(strategy)
            data.update(setup_id=setup['setup_id'], setup_name=setup['name'])
        elif scope == 'read_linked_bot':
            data.update(child)
            data.update(setup_id=setup['setup_id'], strategy_id=strategy['strategy_id'],
                        setup_name=setup['name'], strategy_name=strategy['name'])
        elif scope == 'read_bot_status':
            data.update(bot_id=child['bot_id'], latest_decision={})
        elif scope == 'read_asset_scores':
            data.update(benchmark_score=50, source_status='available')
        elif scope == 'read_review_history':
            data.update(latest_bot_decisions=[], paper_fills=[])
        projections[scope] = data
    calls = []
    async def execute_tool(**kwargs):
        calls.append(kwargs)
        scope = kwargs['tool_name']
        selector = kwargs['selector']
        valid = (scope in {'read_saved_setup_inventory', 'read_portfolio', 'read_profile',
                           'read_review_history'} or selector.get('asset') == 'ETH')
        return SimpleNamespace(result=copy.deepcopy(projections.get(scope, {})),
            success=valid and scope in projections, as_of=None, selector=selector,
            availability='available', freshness_status='fresh',
            source='public_owner_reads', asset=None if scope in {'read_saved_setup_inventory',
                'read_portfolio', 'read_profile', 'read_review_history'} else 'ETH', error_codes=[])
    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id='eth-switch')
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    executor.named_personal_asset = 'ETH'
    executor.named_personal_pair = 'ETH/EUR'
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        'record_responses_progress', AsyncMock())
    fake = FakeResponses(response('read', calls=tuple(tool_call(str(index), call['name'],
        {key: value for key, value in call['arguments'].items() if not key.startswith('_')})
        for index, call in enumerate(case['tool_trace']))),
        response('answer', text='Welk plan wil je aan de scoreband toetsen?'))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
        user_id=7, run_id='eth-switch', model_led_coach=True)
    front.reads = executor
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    previous = {'owner_user_id': 7, 'terminal_status': 'completed',
        'read_focus_is_immediate': True,
        'turn_contract': {'coach_evidence_plan': {'personal_plan_advice': True}},
        'tool_trace': ()}
    response_result = asyncio.run(front.run(message=question,
        instructions=front._model_led_instructions('nl'), conversation_context={},
        force_read_repair=route == 'legacy',
        previous_response=previous, verified_asset='BTC',
        workspace_hints={'page': '/bot', 'symbol': 'BTC', 'quote_currency': 'USDT',
                         'bot_id': 11968, 'time_zone': 'Europe/Amsterdam'}))
    if route == 'native':
        assert response_result.model_owned_read_admission is not None
        assert response_result.proposal_analysis is None
        assert response_result.response.text == 'Welk plan wil je aan de scoreband toetsen?'
        assert calls and all(call['selector'].get('asset') != 'BTC' for call in calls)
        assert not any(call['selector'].get('bot_id') == 11968 for call in calls)
        assert not any(call['tool_name'] == 'read_active_setup' for call in calls)
        # Main's inventory/portfolio choice is incomplete for the requested
        # plan score; the server must not silently add an old BTC page parent.
        return
    assert any(call['tool_name'] == 'read_active_setup' for call in calls)
    assert all(call['selector'].get('asset') != 'BTC' for call in calls)
    current_scopes = {row['scope'] for call in response_result.response.tool_trace
        for row in (call.get('result') or {}).get('results') or []
        if row.get('status') == 'completed'}
    assert {'read_active_setup', 'read_linked_strategy', 'read_asset_scores',
            'read_linked_bot', 'read_bot_status'} <= current_scopes
    final = _minimal_read_answer(message=question,
        prepared=SimpleNamespace(locale='nl', proposal_analysis=None,
            previous_response=previous, response=response_result.response),
        owner_user_id=7, conversation_id='eth-switch', user_time_zone='Europe/Amsterdam')
    assert final.status == 'completed', (final.reason, final.text)
    assert 'ETH/EUR' in final.text and '25833' not in final.text
    assert 'BTC/EUR' not in final.text
