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


@pytest.mark.parametrize('other_qty,other_parent,expected', [
    ('NaN', 'valid', False), (None, 'missing', False),
    (0, 'wrong_strategy', True), (0, 'valid', True),
])
def test_explicit_pair_read_subject_counts_other_same_pair_actor_before_graph_filter(other_qty, other_parent, expected):
    reads = parent_reads()
    inventory = reads['results'][1]['data']
    portfolio = reads['results'][2]['data']
    portfolio['covered_scopes'] = ['paper_bot_portfolio_valuation']
    portfolio['bots'].append(dict(bot_id=32, setup_id=78, strategy_id=13,
        symbol='BTC', pair='BTC/EUR', is_live=False, position_qty=other_qty))
    other = inventory['setups'][0]
    if other_parent != 'missing':
        other['linked_bots'] = [dict(bot_id=32, strategy_id=13 if other_parent == 'valid' else 99,
                                    is_live=False)]
        other['linked_strategies'] = [dict(strategy_id=13, name='Andere strategie')]
    result = position_plan_inventory_target('Wat betekent mijn BTC/EUR-positie voor mijn plan?',
        reads, asset='BTC', quote='EUR', read_subject_only=True)
    assert (result is not None) is expected
    if expected:
        assert result['bot_id'] == 31 and result['setup_id'] == 77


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


def parent_executor(reads=None, *, changed_scope=None):
    from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
    from types import SimpleNamespace
    source=reads or parent_reads()
    projections={row["scope"]:row for row in source["results"]}
    parent=parent_reads()["results"][1]["data"]["setups"][1]
    common={key:parent[key] for key in ("symbol","pair","quote_currency","market_id")}
    projections.update({
        "read_active_setup":dict(data=parent),
        "read_linked_strategy":dict(data=dict(common,setup_id=77,strategy_id=12)),
        "read_linked_bot":dict(data=dict(common,setup_id=77,strategy_id=12,bot_id=31,is_live=False)),
        "read_bot_status":dict(data=dict(bot_id=31,is_live=False)),
        "read_asset_scores":dict(data=dict(common,benchmark_score=50,as_of="2026-12-19")),
        "read_market_snapshot":dict(data=dict(common,price=80)),
        "read_review_history":dict(data=dict(latest_bot_decisions=[dict(bot_id=31,is_live=False)])),
    })
    calls=[]
    async def execute_tool(**kwargs):
        calls.append(kwargs)
        row=projections.get(kwargs["tool_name"],dict(data={}))
        data=deepcopy(row["data"])
        if changed_scope==kwargs["tool_name"]:data["setup_id"]=88
        success=row.get("status","completed")=="completed"
        return SimpleNamespace(result=data,success=success,as_of=None,selector=kwargs["selector"],
            availability="available" if success else "unavailable",freshness_status="fresh",
            source="owner_fixture",asset="BTC",error_codes=[] if success else ["fixture_unavailable"])
    executor=FinnResponsesReadExecutor(session=object(),user_id=7,run_id="position-source")
    executor.reads=SimpleNamespace(execute_tool=execute_tool)
    executor.named_personal_asset="BTC";executor.named_personal_pair="BTC/EUR"
    executor.position_plan_request=dict(asset="BTC",quote="EUR",message="Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.")
    return executor,calls


def test_frontdoor_reads_position_parent_and_bot_decision_before_answering():
    # The same normal source call retains its full contract. The real owner
    # prelude runs before any default/newest setup can be resolved.
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
    from dataclasses import replace
    executor,calls=parent_executor()
    call=FinnResponsesToolCatalog().validate("get_active_plan_and_strategy",dict(asset="BTC",quote_currency="USDT"))
    call=replace(call,inputs=dict(asset="BTC",quote_currency="USDT",setup_id=78),
        read_tools=(*call.read_tools,"read_review_history"))
    result=asyncio.run(executor(call))
    assert [row["tool_name"] for row in calls[:3]]==["read_active_asset","read_saved_setup_inventory","read_portfolio"]
    assert sum(row["tool_name"]=="read_portfolio" for row in calls)==1
    assert all(row["user_id"]==7 for row in calls)
    bound=[row for row in calls if row["tool_name"] in {"read_active_setup","read_linked_strategy","read_review_history"}]
    assert len(bound)==3
    assert all(row["selector"]["setup_id"]==77 and row["selector"]["strategy_id"]==12
        and row["selector"]["bot_id"]==31 and row["selector"]["quote_currency"]=="EUR" for row in bound)
    assert result["position_plan_resolution"]["status"]=="resolved_current_parent"
    assert result["turn_request"]["target_ids"]==[77]
    assert {"read_active_setup","read_asset_scores","read_market_snapshot"} <= {r["scope"] for r in result["results"]}


@pytest.mark.parametrize("bad",["incomplete","multiple","unavailable"])
def test_same_call_never_reads_newest_setup_when_position_parent_is_unproved(bad):
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
    source=parent_reads()
    if bad=="incomplete":source["results"][1]["data"]["complete"]=False
    if bad=="multiple":source["results"][2]["data"]["bots"].append(dict(source["results"][2]["data"]["bots"][0],bot_id=32))
    if bad=="unavailable":source["results"][2]["status"]="unavailable"
    executor,calls=parent_executor(source)
    result=asyncio.run(executor(FinnResponsesToolCatalog().validate("get_active_plan_and_strategy",dict(asset="BTC",quote_currency="EUR"))))
    assert not any(row["tool_name"] in {"read_active_setup","read_linked_strategy","read_linked_bot","read_bot_status"} for row in calls)
    assert result["status"]=="partial"
    assert result["position_plan_resolution"]["status"]=="unresolved"
    assert not result.get("turn_request")
    assert any(row["reason"]=="position_plan_parent_unresolved" for row in result["results"])


@pytest.mark.parametrize("scope",["read_active_setup","read_linked_strategy","read_linked_bot"])
def test_same_call_parent_drift_is_unavailable_not_completed_evidence(scope):
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
    executor,calls=parent_executor(changed_scope=scope)
    result=asyncio.run(executor(FinnResponsesToolCatalog().validate("get_active_plan_and_strategy",dict(asset="BTC",quote_currency="EUR"))))
    row=next(row for row in result["results"] if row["scope"]==scope)
    assert row["status"]=="unavailable" and row["data"] is None
    assert row["reason"]=="position_plan_parent_changed"
    assert result["position_plan_resolution"]["status"]=="parent_changed"
    assert not result.get("turn_request")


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
    monkeypatch.setattr(FinnResponsesLoop,"run",AsyncMock(return_value=FinnResponsesResult(
        text="Bronkeuze nodig.",response_id="normal-route",tool_trace=(),model_led_coach=True)))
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


def test_native_inventory_only_does_not_certify_an_unread_position_parent():
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses,response,tool_call
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    executor,_calls=parent_executor()
    fake=FakeResponses(response('read',calls=[tool_call('inventory','get_saved_setup_inventory',
        dict(asset='BTC',quote_currency='EUR',answer_mode='explain'))]),
        response('answer',text='Het huidige gekoppelde plan Eigen gekoppeld dagplan is gelezen.'))
    front=FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake),session=object(),user_id=7,
        run_id='inventory-parent-contract',model_led_coach=True)
    front.reads=executor
    front.relevance_guard=SimpleNamespace(is_relevant=AsyncMock(return_value=True),requested_action_contract=AsyncMock(return_value=None))
    result=asyncio.run(front.run(message='Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.',
        instructions=front._model_led_instructions('nl'),conversation_context={},verified_asset='BTC'))
    trace=result.response.tool_trace[0]['result']
    # Quality-negative witness: Main claimed a held-parent relation after only
    # reading inventory. Delivery is faithful, not a certificate for that claim.
    assert result.response.text == 'Het huidige gekoppelde plan Eigen gekoppeld dagplan is gelezen.'
    assert result.model_owned_read_admission is not None
    assert not trace.get('position_plan_resolution') and not trace.get('turn_request')
    assert not any(row['tool_name'] in {'read_portfolio','read_active_setup','read_linked_strategy'}
                   for row in _calls)
    assert target({'results':trace['results']}) is None
    assert result.proposal_analysis is None


@pytest.mark.parametrize('asset,quote,market',[('BTC','EUR',2),('BTC','USDT',3),('SOL','USDT',4),('AAPL','USD',None)])
def test_current_position_advice_uses_same_complete_parent_proof_for_all_instruments(asset,quote,market):
    question=f'Hoe staat mijn {asset}/{quote} Paper-positie ervoor en wat zou jij in mijn situatie doen?'
    assert target(parent_reads(asset,quote,market),question,asset,quote)['setup_id']==77
    assert target(parent_reads(asset,quote,market),question+' Het heet Groei.',asset,quote) is None


@pytest.mark.parametrize('named,available',[(False,True),(True,True),(True,False)])
def test_named_plan_read_adds_owner_inventory_without_changing_primary_or_pair_selectors(named,available):
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
    executor,calls=parent_executor();executor.position_plan_request=None
    original=executor.reads.execute_tool
    async def execute_tool(**kwargs):
        result=await original(**kwargs)
        if kwargs['tool_name']=='read_saved_setup_inventory':
            result.result.update(asset_filter=None,quote_currency_filter=None,timeframe_filter=None)
            result.asset=None
            if not available:
                result.success=False;result.result=None;result.availability='unavailable';result.error_codes=['fixture_unavailable']
        return result
    executor.reads.execute_tool=execute_tool
    inputs=dict(asset='BTC',quote_currency='EUR',timeframe='4H')
    if named:inputs['setup_name']='Eigen gekoppeld dagplan'
    call=FinnResponsesToolCatalog().validate('get_active_plan_and_strategy',inputs)
    primary=call.primary_read_tools or call.read_tools
    result=asyncio.run(executor(call))
    inventory=[row for row in calls if row['tool_name']=='read_saved_setup_inventory']
    assert len(inventory)==int(named)
    if named:
        assert inventory[0]['selector']=={}
        assert result['primary_read_scopes']==list(primary)
        assert result['status']=='completed'
    assert all(row['user_id']==7 and row['run_id']=='position-source' for row in calls)
    assert all(row['selector'].get('asset')=='BTC' and row['selector'].get('quote_currency')=='EUR'
               for row in calls if row['tool_name'] in {'read_active_setup','read_asset_scores','read_linked_strategy'})


@pytest.mark.parametrize('duplicate',[False,True])
def test_named_plan_inventory_does_not_turn_duplicate_labels_into_an_arbitrary_contract_target(duplicate):
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
    from backend.services.finn_v2_turn_contract import build_turn_contract
    reads=parent_reads()
    if duplicate:reads['results'][1]['data']['setups'][0]['name']='EIGEN GEKOPPELD DAGPLAN'
    executor,_=parent_executor(reads=reads);executor.position_plan_request=None
    original=executor.reads.execute_tool
    async def execute_tool(**kwargs):
        result=await original(**kwargs)
        if kwargs['tool_name']=='read_saved_setup_inventory':
            result.result.update(asset_filter=None,quote_currency_filter=None,timeframe_filter=None);result.asset=None
        return result
    executor.reads.execute_tool=execute_tool
    q='Eigen gekoppeld dagplan'
    call=FinnResponsesToolCatalog().validate('get_active_plan_and_strategy',dict(asset='BTC',quote_currency='EUR',setup_name=q))
    result=asyncio.run(executor(call))
    contract=build_turn_contract(message=q,tool_trace=({'name':call.name,'result':result},))
    if duplicate:
        assert len(contract['targets'])!=1
        from types import SimpleNamespace
        from backend.services.finn_v2_run_service import _minimal_read_answer
        prepared=SimpleNamespace(locale='nl',previous_response=None,proposal_analysis=None,response=SimpleNamespace(
            text='Dit plan heeft een scoreband van 90–100.',tool_trace=({'result':result},),uses_previous_response=False,turn_contract=contract))
        answer=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
        assert answer.status=='clarification_required' and answer.reason=='selected_setup_name_ambiguous'
    else:assert [row['setup_id'] for row in contract['targets']]==[77]
