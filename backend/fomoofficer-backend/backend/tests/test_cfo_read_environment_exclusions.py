"""Explicit source exclusions are capabilities, not Main source corrections."""
import pytest

from backend.services.finn_v2_read_source_binding import (
    ReadSourceScope, bind_current_read_source, excluded_read_environments,
)
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog


@pytest.mark.parametrize('message,excluded', [
    ('Lees geen Live-gegevens.', {'live'}),
    ('Lees geen gegevens uit mijn Live-account.', {'live'}),
    ('Mijn Live-account moet buiten beschouwing blijven.', {'live'}),
    ('Ik bedoel mijn Live-account niet.', {'live'}),
    ('Alleen Paper, niet Live.', {'live'}),
    ('Geen Paper, alleen Live.', {'paper'}),
    ('Geen Paper alleen Live.', {'paper'}),
    ('Read no data from my Live account.', {'live'}),
    ('Without my Paper portfolio.', {'paper'}),
    ('Lees geen Paper en geen Live.', {'paper', 'live'}),
    ('Vergelijk Paper en Live.', set()),
    ('Ik heb geen ervaring met Live.', set()),
    ('Wat betekent de knop ‘Lees geen Live-gegevens’?', set()),
    ('Lees mijn Live-account pas nadat ik akkoord geef.', set()),
    ('Mijn BTC Paper-bot en ETH-positie staan los.', set()),
])
def test_only_explicit_account_exclusions_limit_read_modes(message, excluded):
    assert excluded_read_environments(message) == frozenset(excluded)


@pytest.mark.parametrize('tool', ['get_portfolio_and_exposure', 'evaluate_portfolio'])
@pytest.mark.parametrize('excluded,selected', [({'live'}, 'live'), ({'paper'}, 'paper'),
                                             ({'paper', 'live'}, None)])
def test_denied_main_read_returns_unavailable_without_relabeling(tool, excluded, selected):
    call = FinnResponsesToolCatalog().validate(tool,
                                              {'environment': selected} if selected else {})
    scope = ReadSourceScope(frozenset(), frozenset(), frozenset(), frozenset(excluded))
    bound = bind_current_read_source(call, scope)
    assert bound.reason == 'native_read_environment_mismatch'
    assert bound.call is call  # The trace still records Main's refused query.


@pytest.mark.parametrize('tool', ['get_portfolio_and_exposure', 'evaluate_portfolio'])
@pytest.mark.parametrize('selected', [None, 'live'])
def test_allowed_live_stays_live_despite_an_incompatible_soft_paper_hint(tool, selected):
    call = FinnResponsesToolCatalog().validate(tool,
                                              {'environment': selected} if selected else {})
    scope = ReadSourceScope(frozenset(), frozenset(), frozenset({'paper'}), frozenset({'paper'}))
    bound = bind_current_read_source(call, scope)
    assert bound.reason is None
    assert bound.call.inputs['environment'] == 'live'


def test_ordinary_wrong_main_mode_is_not_a_permission_exclusion():
    call = FinnResponsesToolCatalog().validate('get_portfolio_and_exposure', {'environment': 'live'})
    bound = bind_current_read_source(call, ReadSourceScope(frozenset(), frozenset(), frozenset({'paper'})))
    assert bound.reason is None and bound.call.inputs['environment'] == 'live'


def test_model_cannot_supply_or_clear_the_server_exclusion_tag():
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolError
    with pytest.raises(FinnResponsesToolError):
        FinnResponsesToolCatalog().validate('get_decision_history', {'excluded_read_environments': []})
    call = FinnResponsesToolCatalog().validate('get_decision_history', {})
    stamped = bind_current_read_source(call, ReadSourceScope(
        frozenset(), frozenset(), frozenset(), frozenset({'live'}),
    )).call
    assert stamped.excluded_read_environments == ('live',)
    rebound = bind_current_read_source(stamped, ReadSourceScope(frozenset(), frozenset(), frozenset())).call
    assert rebound.excluded_read_environments == ('live',)


@pytest.mark.parametrize('tool', ['get_decision_history', 'get_closed_trade_review'])
def test_mixed_history_is_not_fetched_under_an_explicit_account_exclusion(tool):
    import asyncio
    from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
    from backend.tests.test_cfo_explicit_read_selector_contract import Source
    call = FinnResponsesToolCatalog().validate(tool, {})
    call = bind_current_read_source(call, ReadSourceScope(
        frozenset(), frozenset(), frozenset(), frozenset({'live'}),
    )).call
    source = Source(environment='paper')
    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id='excluded-history')
    executor.reads = source
    result = asyncio.run(executor(call))
    assert all(row['tool_name'] not in {'read_review_history', 'read_latest_report'} for row in source.calls)
    refused = [row for row in result['results'] if row['scope'] == 'read_review_history']
    assert len(refused) == 1 and refused[0]['data'] is None
    assert refused[0]['reason'] == 'read_environment_scope_not_supported'
    if tool == 'get_closed_trade_review':
        portfolio = next(row for row in result['results'] if row['scope'] == 'read_portfolio')
        assert portfolio['status'] == 'completed' and portfolio['data']['environment'] == 'paper'
        assert source.calls[0]['selector']['environment'] == 'paper'


@pytest.mark.parametrize('scope', ['read_review_history', 'read_confirmed_lessons', 'read_latest_report',
                                    'read_saved_setup_inventory', 'read_bot_status'])
def test_unpartitioned_account_source_is_refused_before_any_adapter(scope):
    import asyncio
    from dataclasses import replace
    from unittest.mock import AsyncMock
    from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
    call = FinnResponsesToolCatalog().validate('get_decision_history', {})
    call = replace(call, read_tools=(scope,), primary_read_tools=(scope,), excluded_read_environments=('live',))
    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id='excluded-subsource')
    from types import SimpleNamespace
    executor.reads = SimpleNamespace(execute_tool=AsyncMock(side_effect=AssertionError('unpartitioned source fetched')))
    result = asyncio.run(executor(call))
    executor.reads.execute_tool.assert_not_awaited()
    row = result['results'][0]
    assert row['scope'] == scope and row['data'] is None and row['status'] == 'unavailable'
    assert row['reason'] == 'read_environment_scope_not_supported'


@pytest.mark.parametrize('requested,current,allowed', [
    ('paper', False, True), ('live', True, True), ('paper', True, False),
    ('live', False, False), ('paper', None, False), ('paper', 0, False),
])
def test_linked_bot_requires_a_fresh_matching_current_mode_before_payload(requested, current, allowed):
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
    service = object.__new__(FinnV2ToolExecutionService)
    bot = {'id': 31, 'is_live': current}
    service._ensure_strategy = AsyncMock(return_value={'strategy': {'id': 12}})
    service.resolver = SimpleNamespace(resolve_bot=AsyncMock(return_value={'bot': bot}))
    service.bot_adapter = SimpleNamespace(execute_linked_bot=AsyncMock(return_value={'data': {'is_live': current}}))
    invocation = service._dispatch_tool(tool_name='read_linked_bot', user_id=7,
        selector={'environment': requested}, run=SimpleNamespace(), shared_state={})
    if allowed:
        assert asyncio.run(invocation)['data']['is_live'] is current
        service.bot_adapter.execute_linked_bot.assert_awaited_once()
    else:
        with pytest.raises(LookupError, match='bot_environment_mismatch'):
            asyncio.run(invocation)
        service.bot_adapter.execute_linked_bot.assert_not_called()
    assert service.resolver.resolve_bot.await_args.kwargs['user_id'] == 7
