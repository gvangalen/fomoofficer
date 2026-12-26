"""Query provenance contracts, not correctness of Main's source selection."""
import asyncio
from dataclasses import replace
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_read_source_binding import ReadSourceScope, bind_current_read_source
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor


@pytest.mark.parametrize('tool,inputs,scope', [
    ('get_portfolio_and_exposure', {'environment': 'live'},
     ReadSourceScope(frozenset(), frozenset(), frozenset({'paper'}))),
    ('get_market_snapshot', {'asset': 'ETH', 'quote_currency': 'EUR'},
     ReadSourceScope(frozenset({'BTC'}), frozenset({('BTC', 'USDT')}), frozenset())),
    ('get_market_snapshot', {'asset': 'BTC', 'quote_currency': 'USDT'},
     ReadSourceScope(frozenset({'BTC'}), frozenset({('BTC', 'EUR')}), frozenset())),
])
def test_explicit_main_query_survives_question_hint_disagreement(tool, inputs, scope):
    call = FinnResponsesToolCatalog().validate(tool, inputs)
    bound = bind_current_read_source(call, scope)
    assert bound.reason is None
    assert bound.call.inputs == call.inputs
    # The question hint may be wrong OR Main may have chosen the wrong source.
    # This proves neither intent nor content quality; it prevents relabeling.


class Source:
    def __init__(self, environment='live'):
        self.environment = environment
        self.calls = []

    async def execute_tool(self, **kwargs):
        self.calls.append(kwargs)
        portfolio = kwargs['tool_name'] == 'read_portfolio'
        data = {'environment': self.environment, 'global': {}, 'bots': []} if portfolio else None
        return SimpleNamespace(success=portfolio, result=data, as_of=None,
                               availability='available' if portfolio else 'unavailable',
                               freshness_status='unknown', source='owned-test-source', asset=None,
                               error_codes=[] if portfolio else ['source_unavailable'],
                               selector=kwargs['selector'])


def executor(source):
    result = FinnResponsesReadExecutor(session=object(), user_id=7, run_id='selector-contract')
    result.reads = source
    return result


@pytest.mark.parametrize('actual,expected', [('live', 'completed'), ('paper', 'unavailable'), (None, 'unavailable')])
def test_portfolio_mode_must_match_executed_query(actual, expected):
    source = Source(actual)
    call = FinnResponsesToolCatalog().validate('get_portfolio_and_exposure', {'environment': 'live'})
    result = asyncio.run(executor(source)(call))
    assert source.calls[0]['selector']['environment'] == 'live'
    row = next(row for row in result['results'] if row['scope'] == 'read_portfolio')
    assert row['effective_read_selector']['environment'] == 'live'
    assert row['status'] == expected
    if expected == 'unavailable':
        assert row['data'] is None
        assert row['reason'] == 'portfolio_environment_unverified'
    else:
        assert row['data']['environment'] == 'live'


def test_paper_only_outlook_refuses_live_instead_of_fetching_paper():
    source = Source('paper')
    call = FinnResponsesToolCatalog().validate('get_personal_asset_outlook', {'asset': 'BTC'})
    call = replace(call, inputs={**call.inputs, 'environment': 'live'})
    result = asyncio.run(executor(source)(call))
    assert not any(row['tool_name'] == 'read_portfolio' for row in source.calls)
    row = next(row for row in result['results'] if row['scope'] == 'read_portfolio')
    assert row['status'] == 'unavailable' and row['data'] is None
    assert row['reason'] == 'read_environment_not_supported'


def test_personal_question_cannot_replace_explicit_live_query_with_paper():
    source = Source('live')
    reads = executor(source)
    reads.account_plan_question = 'Mijn kleine rode positie in mijn Paper-portefeuille; welk plan geldt?'
    call = FinnResponsesToolCatalog().validate('get_personal_coaching_context', {})
    call = replace(call, inputs={'environment': 'live'})
    result = asyncio.run(reads(call))
    calls = [row for row in source.calls if row['tool_name'] == 'read_portfolio']
    assert len(calls) == 1 and calls[0]['selector']['environment'] == 'live'
    row = next(row for row in result['results'] if row['scope'] == 'read_portfolio')
    assert row['status'] == 'completed' and row['data']['environment'] == 'live'


def test_confirmed_lessons_keep_explicit_asset_instead_of_question_hint():
    source = Source()
    reads = executor(source)
    reads.named_personal_asset = 'BTC'
    reads.named_personal_pair = 'BTC/USDT'
    call = FinnResponsesToolCatalog().validate('get_personal_asset_outlook', {'asset': 'ETH', 'quote_currency': 'EUR'})
    asyncio.run(reads(call))
    calls = [row for row in source.calls if row['tool_name'] == 'read_confirmed_lessons']
    assert len(calls) == 1
    assert calls[0]['selector']['asset'] == 'ETH'
    assert calls[0]['selector'].get('pair') != 'BTC/USDT'
