"""Synthetic turns exercise actual collector boundaries, without model or conversation storage."""
from datetime import datetime, timezone
from types import SimpleNamespace
import asyncio
import json

import pytest
from pydantic import ValidationError

from backend.services.cfo_turn_signals import begin, end, observe, terminal, safe_signals
from backend.services.admin_cfo_quality_service import serialize_technical_case
from backend.api.finn_v2_api import TurnReceipt

RAW = "PRIVATE α\n**dag**\r\n"
RUN = SimpleNamespace(id="one", user_id=18, quality_metadata_json={}, visibility="visible")


def project(answer=RAW, run=RUN):
    return {"content": answer, "_runtime_contract_projection": {
        "run_id": run.id, "terminal_status": "completed", "response": {"content": answer}}}


def proof():
    return {"bot_snapshot": {"read_clock": {"zone_verified": True, "utc": "private time"},
            "last_execution": {"coverage": "linked_ledger_fill", "source": "bot_ledger.execute",
                               "booking_clock": {"zone_verified": False}}}}


def turn(content=RAW, draft=RAW, ref="r", accepted=True, reduced=False, bound=True):
    key = begin("one", 18)
    try:
        row = {"scope": "read_saved_setup_inventory", "asset": "PRIVATE", "status": "completed",
               "data": {"setups": [{"linked_bots": [{**proof(), "observation_coverage": "owner_statement"}]}]}}
        result = {"status": "completed", "results": [row]}
        sent = {"results":[{"scope":"read_saved_setup_inventory","data":{}}]} if reduced else result
        output = json.dumps(sent)
        observe("read", result, sent, output)
        observe("request")
        observe("accepted", [{"type": "function_call_output", "output": output if accepted else "other"}])
        observe("answer", draft, "r")
        if bound:
            observe("commit", ref)
        return terminal(RUN, "completed", project(content))
    finally:
        end(key)


def test_separate_proofs_no_private_data_or_semantic_grade():
    facts = turn()
    assert facts["reads"] == {"read_saved_setup_inventory": "complete"}
    assert facts["sources"] == "returned" and facts["handoff"] == "submitted"
    assert facts["clock"] == "attested" and facts["execution"] == "linked"
    assert facts["booking_time"] == "missing"
    assert facts["client"] == "unknown" and facts["publication"] == "equal"
    case = serialize_technical_case({"id":"one","quality_signals_json":facts,"content":RAW})
    assert case["technical"]["signals"] == facts and "PRIVATE" not in json.dumps(case)
    assert case["outcome"] == "UNKNOWN" and all(x["status"]=="UNKNOWN" for x in case["steps"])
    for row in ({**facts, "content": RAW}, {**facts,"reads": {RAW:"complete"}},
                {**facts,"clock":RAW}, {**facts,"reads":{"read_portfolio":RAW}}, {"v":"turn.v2"}):
        assert safe_signals(row) == {}
        assert RAW not in str(serialize_technical_case({"id":"one","quality_signals_json":row}))


def test_exact_publication_and_handoff():
    for value in (RAW+" ", RAW.replace("\r",""), RAW[1:], RAW.lower()):
        assert turn(content=value)["publication"] == "different"
    assert turn(ref="stale")["publication"] == "unknown"
    assert turn(bound=False)["publication"] == "unknown"
    assert turn(draft=None)["publication"] == "unknown"
    assert turn(accepted=False)["handoff"] == "reduced"
    assert turn(accepted=False)["clock"] == "unknown"
    assert turn(reduced=True)["handoff"] == "reduced"
    assert turn(reduced=True)["clock"] == turn(reduced=True)["execution"] == "unknown"


@pytest.mark.parametrize("status,data,expected", [
    ("completed", {"setups":[]}, "empty"), ("unavailable",None,"unavailable"),
    ("completed", {"complete": False}, "partial"), ("other",{}, "unknown")])
def test_read_contract(status, data, expected):
    token = begin("one", 18)
    try:
        result = {"results":[{"scope":"read_saved_setup_inventory","status":status,"data":data}]}
        observe("read",result,result,"dummy")
        assert terminal(RUN,"completed",project())["reads"]["read_saved_setup_inventory"] == expected
        observe("refresh",proof())
        assert terminal(RUN,"completed",project())["continuity"] == "refreshed"
        observe("read",{"results":RAW},None,None)
        assert terminal(RUN,"completed",project()) is None
    finally:
        end(token)


def test_run_and_owner_isolation():
    async def one(user):
        token = begin("one",user)
        try:
            observe("request")
            observe("accepted", [])
            observe("answer", RAW, "r")
            await asyncio.sleep(0)
            observe("commit","r")
            return terminal(RUN, "completed", project())
        finally:
            end(token)
    async def check():
        a,b = await asyncio.gather(one(18),one(19))
        assert a["sources"]=="no_read" and b is None
    asyncio.run(check())
    assert terminal(RUN,"completed",project()) is None


def test_receipt_rejects_non_boolean_and_additional_content():
    body = dict(surface="web", completed_at=datetime.now(timezone.utc), equal=True)
    for extra in ({"equal":1},{"surface":RAW},{"content":RAW},{"owner":18},{"hash":RAW}):
        with pytest.raises(ValidationError):
            TurnReceipt(**{**body,**extra})

def test_only_projected_facts_are_visible_and_bookkeeping_preserves_zones():
    from backend.services.finn_v2_read_time_projection import project_read_time_provenance

    def signals(raw, visible, commit=True):
        token = begin("one", 18)
        try:
            wire = json.dumps(visible)
            observe("read",raw,visible,wire)
            observe("accepted", [{"type": "function_call_output", "output": wire}])
            observe("answer", RAW, "new")
            if commit:
                observe("commit","new")
            return terminal(RUN, "completed", project())
        finally:
            end(token)

    def source(stamp):
        return {"results":[{"scope":"read_bot_status", "status":"completed", "source":"bot_configs",
            "data":{"read_basis":"owner_statement", "read_at":"2026-12-29T04:05:32Z",
                    "last_execution":{**proof()["bot_snapshot"]["last_execution"],
                                      "recorded_at":stamp}}}]}
    row=source("2026-12-29T10:01:06+01:00")
    row["results"][0]["data"]["last_execution"].pop("booking_clock")
    projected=project_read_time_provenance(row)
    result=signals(row,projected)
    assert result["booking_time"]=="attested" and result["clock"]=="attested"
    assert result["handoff"]=="submitted"
    assert signals(row,projected,False)["publication"]=="unknown"
    row["results"][0]["data"]["last_execution"]["recorded_at"]="2026-12-29T10:01:06"
    assert signals(row,project_read_time_provenance(row))["booking_time"]=="missing"
    lost=signals(row, {"results":[{"scope":"read_bot_status","status":"completed","data":{}}]})
    assert lost["handoff"]=="reduced" and lost["execution"]!="linked" and lost["clock"]!="attested"
    lost=signals({"results":row["results"]*2},projected)
    assert lost["handoff"]=="reduced"
    group={"evidence_scope":"owner_scoped_setup_comparison",
           "setups":[{"linked_bots":[{**proof(),"observation_coverage":"owner_statement"}]}]}
    compared=signals({"results":[{"scope":"read_saved_setup_inventory", "status":"completed","data":{"setups":group["setups"]}}]},group)
    assert compared["clock"]=="attested" and compared["execution"]=="linked"
    assert compared["handoff"]=="reduced"


def test_real_response_loop_plus_terminal_status_write_does_not_change_content():
    from unittest.mock import AsyncMock
    from backend.services.finn_v2_responses_loop import FinnResponsesLoop
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository

    async def execute():
        call = SimpleNamespace(type="function_call", call_id="a", name="get_saved_setup_inventory", arguments="{}")
        provider = AsyncMock(side_effect=[
            SimpleNamespace(id="r1",output=[call],output_text="",status="completed"),
            SimpleNamespace(id="r2",output=[],output_text="Exact.",status="completed")])
        read = AsyncMock(return_value={"status":"completed","results":[{"scope":"read_saved_setup_inventory",
            "status":"completed","data":{"setups":[{"name":"PRIVATE"}]}}]})
        client = SimpleNamespace(responses=SimpleNamespace(create=provider))
        token=begin("one",18)
        try:
            answer=await FinnResponsesLoop(client=client,executor=read).run(
                message="Welke setups heb ik?",instructions="Gebruik de opgeslagen feiten.")
            observe("commit", answer.response_id)
            payload=project(answer.text)
            run=SimpleNamespace(**vars(RUN))
            repo=FinnV2RunRepository(AsyncMock())
            await repo.update_status(run=run, status="completed", response_json=payload, completed_at=datetime.now(timezone.utc))
            assert provider.await_count==2 and read.await_count==1 and run.response_json["content"]=="Exact."
            assert run.quality_signals_json["publication"]=="equal"
            assert run.quality_signals_json["sources"]=="returned"
            assert run.quality_signals_json["handoff"]=="submitted"
            assert "PRIVATE" not in json.dumps(run.quality_signals_json)
            run.visibility="hidden"
            assert terminal(run,"completed",payload) is None
        finally:
            end(token)
    asyncio.run(execute())
