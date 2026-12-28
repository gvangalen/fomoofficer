"""A useful incomplete answer must not create subject or provenance authority."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from backend.tests.test_cfo_live_partial_context_regressions import B18, B26, known_rows, historical_rows, checked_answer
from backend.services.finn_v2_run_service import _minimal_read_answer


def selected_rows():
    rows = historical_rows()
    rows.append(dict(scope='read_linked_bot', status='completed', asset='BTC', data=dict(
        bot_id=129, symbol='BTC', setup_id=19, strategy_id=21, is_live=False,
        pair=None, market_id=None)))
    history=next(r['data'] for r in rows if r['scope']=='read_review_history')
    history['latest_bot_decisions'].append(dict(bot_id=129, symbol='BTC', is_live=False,
        action='hold', pair=None, bot_pair_bound=False, decision_at='2026-12-18T13:12:22+00:00'))
    return rows


def selected_answer(*, owner=7, bot_id=129, rows=None, question=B18):
    trace={'result':dict(results=rows if rows is not None else selected_rows(),
        workspace_bot_reference=dict(owner_user_id=owner,bot_id=bot_id))}
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Deze bot kocht en staat nu gepauzeerd in handmatige modus.',
            uses_previous_response=False,tool_trace=(trace,),turn_contract=dict(question=question,targets=[])))
    return _minimal_read_answer(message=question,prepared=prepared,owner_user_id=7,
        conversation_id='independent-subjects',user_time_zone='Europe/Amsterdam')


def test_owned_unbound_selected_bot_keeps_its_own_hold_separate_from_eur_score():
    answer=selected_answer()
    assert answer.status=='clarification_required'
    assert answer.reason=='workspace_bot_pair_unverified'
    assert '129' in answer.text and 'hold' in answer.text and 'BTC/EUR' in answer.text
    assert 'zonder bevestigd handelspaar' in answer.text
    assert 'gepauzeerd in handmatige modus' not in answer.text
    assert answer.clarification['question']==answer.text
    assert '?' in answer.text


@pytest.mark.parametrize('owner,bot_id',[(8,129),(None,129),(7,True),(7,-1),(7,999)])
def test_unverified_workspace_reference_is_not_a_new_subject_authority(owner,bot_id):
    answer=selected_answer(owner=owner,bot_id=bot_id)
    assert answer.reason!='workspace_bot_pair_unverified'


def test_selected_pair_conflict_cannot_replace_a_second_action_request():
    answer=selected_answer(question=B18+' Activeer nu de bot.')
    assert answer.reason!='workspace_bot_pair_unverified'


@pytest.mark.parametrize('change',['contradictory_value','missing_bot','live_copy','boolean_cost','negative_value'])
def test_current_named_bot_cost_does_not_ignore_contrary_or_incomplete_snapshots(change):
    rows=historical_rows()
    other=deepcopy(next(r for r in rows if r['scope']=='read_portfolio'))
    if change=='contradictory_value':other['data']['bots'][0]['position_value_eur']=19
    if change=='missing_bot':other['data']['bots']=[]
    if change=='live_copy':other['data']['bots'][0]['is_live']=True
    if change=='boolean_cost':other['data']['bots'][0]['invested_eur']=True
    if change=='negative_value':other['data']['bots'][0]['position_value_eur']=-1
    rows.append(other)
    answer=checked_answer(B26,'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',rows)
    assert not ('gelezen positiewaarde €8,00' in answer.text and 'geregistreerde kostprijs €10,00' in answer.text)
    assert 'oorspronkelijk gekocht' not in answer.text.casefold()


def test_partial_current_cost_remains_a_clarification_with_original_rejection():
    answer=checked_answer(B26,'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',historical_rows())
    assert answer.status=='clarification_required'
    assert answer.reason=='source_answer_unavailable'
    assert answer.clarification['question']==answer.text
    assert '€8,00' in answer.text and '€10,00' in answer.text
    assert '2026-12-18 14:20:00 CET' in answer.text
    assert 'niet bewezen' in answer.text


@pytest.mark.parametrize('available,status',[(False,'unavailable'),(True,'missing_price'),(False,'available'),(None,'available')])
def test_account_valuation_never_certifies_an_unavailable_bot_value(available,status):
    rows=historical_rows()
    portfolio=next(row['data'] for row in rows if row['scope']=='read_portfolio')
    portfolio['bots'][0].update(valuation_available=available,valuation_status=status)
    answer=checked_answer(B26,'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',rows)
    assert 'gelezen positiewaarde €8,00' not in answer.text
    assert 'gelezen waarde van €8,00' not in answer.text
    assert '€10,00' in answer.text and 'kostprijs' in answer.text
    assert 'Paper-waardering op' not in answer.text
    assert 'niet bewezen' in answer.text


@pytest.mark.parametrize("boundary", ["unique", "other_day", "ambiguous", "capped", "invalid_weekday", "other_lineage", "missing_lineage"])
@pytest.mark.parametrize("complete_graph", [True, False])
def test_weekday_only_page_plan_requires_complete_unique_owner_setup(monkeypatch, boundary, complete_graph):
    import asyncio
    from contextlib import asynccontextmanager
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor

    # Match the saved setup/strategy/bot market graph that the page selector
    # now requires; an ID plus a weekday alone cannot certify this lineage.
    setup = dict(id=11, name="Eigen weekplan", symbol="BTC", pair="BTC/EUR",
                 quote_currency="EUR", market_id=None, dca_frequency="weekly", dca_day=5)
    rows = [setup]
    if boundary in {"other_day", "ambiguous", "invalid_weekday", "other_lineage"}:
        other = dict(setup, id=12, name="Ander eigen weekplan")
        if boundary == "other_day": other["dca_day"] = 1
        if boundary == "invalid_weekday": other["dca_day"] = None
        rows.append(other)
    if boundary == "capped": rows += [dict(id=index, name="Ander plan") for index in range(12, 211)]
    if boundary == "other_lineage": rows = rows[1:]
    if boundary == "missing_lineage": rows = []
    strategy = dict(id=22, setup_id=11, setup_symbol="BTC", market_id=None)
    if not complete_graph:
        strategy.pop("setup_symbol")

    class Resolver:
        def __init__(self, _session):
            self.bots = SimpleNamespace(get_bot_config=AsyncMock(return_value=dict(
                                            id=33, strategy_id=22, setup_id=11, symbol="BTC",
                                            quote_currency="EUR", market_id=None)),
                                        get_bot_configs=AsyncMock(return_value=[]))
            self.strategies = SimpleNamespace(get_raw_strategy_with_setup=AsyncMock(return_value=strategy),
                                             query_strategies=AsyncMock(return_value=[]))
            self.setups = SimpleNamespace(get_setup_by_id=AsyncMock(return_value=setup),
                                          get_user_setups=AsyncMock(return_value=rows))
        _message_mentions_name = staticmethod(lambda message, name: False)

    @asynccontextmanager
    async def factory(): yield object()
    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    front = FinnResponsesFrontDoor(client=object(), session_factory=factory, user_id=7, run_id="unique-weekday")
    front.reads = SimpleNamespace(session_factory=factory)
    result = asyncio.run(front._workspace_bot_plan_selector(
        workspace_hints={"page": "/bot", "bot_id": 33},
        message="Hoe past mijn vrijdagplan bij de scores en mijn portfolio?", mentioned_assets={"BTC"}))
    assert result == ({"bot_id": 33} if complete_graph and boundary in {"unique", "other_day"} else None)
