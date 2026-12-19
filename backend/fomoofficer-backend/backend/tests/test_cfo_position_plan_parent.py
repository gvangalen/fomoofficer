"""A position's current parent wins over a newer unrelated same-pair setup."""
from copy import deepcopy
import asyncio
import pytest
from backend.services.finn_v2_bot_position_coach_answer import position_plan_inventory_target


def parent_reads(asset="BTC", quote="EUR", market=2):
    pair=f"{asset}/{quote}"
    bot=dict(bot_id=31,setup_id=77,strategy_id=12,symbol=asset,is_live=False,position_qty=0.1)
    parent=dict(setup_id=77,name="Eigen gekoppeld dagplan",symbol=asset,pair=pair,
        quote_currency=quote,market_id=market,
        linked_bots=[dict(bot_id=31,strategy_id=12,is_live=False)],
        linked_strategies=[dict(strategy_id=12,name="Eigen gekoppelde strategie")])
    unrelated=dict(parent,setup_id=78,name="Nieuw plan zonder positie",linked_bots=[],linked_strategies=[])
    return {"status":"completed","results":[
        dict(scope="read_active_asset",status="completed",data=dict(symbol=asset,quote_currency=quote,
            market_id=market,pair=pair if market else None)),
        dict(scope="read_saved_setup_inventory",status="completed",data=dict(complete=True,asset_filter=asset,
            quote_currency_filter=quote,timeframe_filter=None,setup_count=2,setups=[unrelated,parent])),
        dict(scope="read_portfolio",status="completed",data=dict(environment="paper",bots=[bot]))]}


def target(reads, message="Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.", asset="BTC", quote="EUR"):
    return position_plan_inventory_target(message,reads,asset=asset,quote=quote)


@pytest.mark.parametrize("asset,quote,market",[("BTC","EUR",2),("BTC","USDT",3),("SOL","EUR",4),("AAPL","USD",None)])
def test_unique_position_parent_is_proved_by_inventory_not_pairless_portfolio(asset,quote,market):
    result=target(parent_reads(asset,quote,market),f"Wat betekent mijn {asset}/{quote}-positie voor mijn plan?",asset,quote)
    assert result==dict(asset=asset,quote_currency=quote,environment="paper",setup_id=77,strategy_id=12,bot_id=31)


@pytest.mark.parametrize("bad",["live","mixed_environment","multiple_bots","zero_qty","nan_qty","bool_id",
    "missing_strategy","wrong_strategy","wrong_bot","duplicate_parent","wrong_pair","wrong_market",
    "wrong_quote","incomplete","filter","count","filtered_timeframe","conflicting_bot_pair",
    "conflicting_bot_symbol","conflicting_bot_market","unavailable","duplicate_read","named_setup","named_strategy"])
def test_parent_selection_refuses_missing_ambiguous_or_conflicting_proof(bad):
    reads=parent_reads();instrument,inventory,portfolio=[r["data"] for r in reads["results"]]
    bot=portfolio["bots"][0];parent=inventory["setups"][1]
    message="Wat betekent mijn BTC/EUR-positie voor mijn plan?"
    if bad=="live":bot["is_live"]=True
    if bad=="mixed_environment":portfolio["environment"]=None
    if bad=="multiple_bots":portfolio["bots"].append(dict(bot,bot_id=32))
    if bad=="zero_qty":bot["position_qty"]=0
    if bad=="nan_qty":bot["position_qty"]="NaN"
    if bad=="bool_id":bot["setup_id"]=True
    if bad=="missing_strategy":parent["linked_strategies"]=[]
    if bad=="wrong_strategy":parent["linked_bots"][0]["strategy_id"]=13
    if bad=="wrong_bot":parent["linked_bots"][0]["bot_id"]=32
    if bad=="duplicate_parent":inventory["setups"].append(deepcopy(parent));inventory["setup_count"]=3
    if bad=="wrong_pair":parent["pair"]="BTC/USDT"
    if bad=="wrong_market":parent["market_id"]=3
    if bad=="wrong_quote":parent["quote_currency"]="USDT"
    if bad=="incomplete":inventory["complete"]=False
    if bad=="filter":inventory["quote_currency_filter"]="USDT"
    if bad=="count":inventory["setup_count"]=3
    if bad=="filtered_timeframe":inventory["timeframe_filter"]="4H"
    if bad=="conflicting_bot_pair":bot["pair"]="BTC/USDT"
    if bad=="conflicting_bot_symbol":bot["symbol"]="BTC/USDT"
    if bad=="conflicting_bot_market":bot["market_id"]=3
    if bad=="unavailable":reads["results"][2]["status"]="unavailable"
    if bad=="duplicate_read":reads["results"].append(deepcopy(reads["results"][2]))
    if bad=="named_setup":message+=" Vergelijk met Nieuw plan zonder positie."
    if bad=="named_strategy":message+=" Gebruik Eigen gekoppelde strategie."
    assert target(reads,message) is None


def test_frontdoor_reads_position_parent_and_bot_decision_before_answering():
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    calls=[]
    async def reads(call):
        calls.append(call)
        if "read_saved_setup_inventory" in call.read_tools and "setup_id" not in call.inputs:
            return parent_reads()
        return {"status":"unavailable","results":[]}
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id="position-parent",model_led_coach=True)
    front.reads=reads
    result=asyncio.run(front.run(message="Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.",instructions="Read only.",locale="nl",conversation_context={},verified_asset=None))
    assert len(calls)==2
    assert calls[1].inputs==dict(asset="BTC",quote_currency="EUR",environment="paper",setup_id=77,strategy_id=12,bot_id=31)
    assert "read_review_history" in calls[1].read_tools
    assert result.response.answer_kind=="selected_portfolio_plan_read"
    assert len(result.response.tool_trace)==2
    assert result.proposal_analysis is None


@pytest.mark.parametrize("subject",["mijn andere plan","een nieuwe setup","my other strategy","een onbekend plan","mijn tweede plan",
    "mijn plan genaamd Onbekend","mijn setup met de naam Onbekend"])
def test_position_does_not_override_an_explicit_different_or_unknown_target(subject):
    assert target(parent_reads(),f"Wat betekent mijn BTC/EUR-positie voor {subject}?") is None


@pytest.mark.parametrize("message",[
    "Wat betekende mijn BTC/EUR-positie op 7 december voor mijn plan?",
    "Wat betekent mijn BTC/EUR-positie van gisteren voor mijn plan?",
    "Wat betekent mijn BTC/EUR-positie voor mijn plan van vorige week?",
    "Wat betekent mijn BTC/EUR-positie op 2026-12-07 voor mijn plan?",
    "Wat betekent mijn BTC/EUR-positie voor mijn Live-plan?",
    "Wat betekent mijn BTC/EUR-positie voor bot 123?",
    "Wat betekent mijn BTC/EUR-positie voor mijn botvoorstel?",
])
def test_current_parent_cannot_answer_a_historical_live_or_separately_selected_target(message):
    assert target(parent_reads(),message) is None


PARENT_SCOPE_REJECTIONS = [
    "Wat betekent mijn BTC/EUR-positie in 2025 voor mijn plan?",
    "Wat betekent mijn BTC/EUR-positie in december voor mijn plan?",
    "Wat betekent mijn BTC/EUR-positie vorig jaar voor mijn plan?",
    "Wat betekent mijn BTC/EUR-positie voor een niet bestaand plan?",
    "Wat betekent mijn BTC/EUR-positie voor mijn andere BTC/EUR-plan?",
    "Wat betekent mijn BTC/EUR-positie voor het alternatieve BTC/EUR-plan?",
    "Wat betekent mijn BTC/EUR-positie voor mijn tweede BTC/EUR-plan?",
    "Wat betekent mijn BTC/EUR-positie voor mijn plan Onbekend?",
    "Wat betekent mijn BTC/EUR-positie voor setup X?",
    "Wat betekent mijn BTC/EUR-positie voor een plan dat ik nog niet heb?",
]

@pytest.mark.parametrize("message",PARENT_SCOPE_REJECTIONS)
def test_parent_scope_never_defaults_an_unrecognized_whole_subject(message):
    assert target(parent_reads(),message) is None


@pytest.mark.parametrize("message",PARENT_SCOPE_REJECTIONS)
def test_frontdoor_does_not_take_over_a_different_or_historical_subject(message,monkeypatch):
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.services.finn_v2_responses_loop import FinnResponsesLoop,FinnResponsesResult
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    # Keep the existing model/read route available; this test asserts only
    # that the new implicit-parent preflight cannot preempt that route.
    monkeypatch.setattr(FinnResponsesLoop,"run",AsyncMock(return_value=FinnResponsesResult(text="Bronkeuze nodig.",response_id="normal-route",tool_trace=())))
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id="unrecognized-parent",model_led_coach=True)
    front.relevance_guard=SimpleNamespace(is_relevant=AsyncMock(return_value=True),requested_action_contract=AsyncMock(return_value=None))
    calls=[]
    async def reads(call):
        calls.append(call)
        return parent_reads()
    front.reads=reads
    result=asyncio.run(front.run(message=message,instructions="Read only.",locale="nl",conversation_context={},verified_asset=None))
    assert result.response.answer_kind!="selected_portfolio_plan_read"
    assert not any(call.inputs.get("setup_id")==77 for call in calls)
