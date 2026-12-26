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
