"""The native Main owns attribution and publication, including ambiguous plans."""

import asyncio
import json
from copy import deepcopy
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor


@pytest.mark.parametrize("locale,message", [
    ("nl", "Vergelijk mijn MSFT-plan met mijn SOL/EUR-plan. Lees alleen."),
    ("en", "Compare my MSFT plan with SOL bands. Read only."),
    ("de", "Welche Regeln hat der Paper-Bot SOL daily? Nur lesen."),
])
def test_native_main_gets_general_attribution_context_without_answer_repair(locale, message):
    # A deliberately unqualified model answer must still be published unchanged.
    # Whether Main actually attributes the facts correctly is a provider/QA test.
    original = "MSFT and SOL bands have different chart intervals."
    raw = {"status": "completed", "results": [{
        "scope": "read_saved_setup_inventory", "status": "completed",
        "data": {"complete": True, "setup_count": 3,
                 "coverage": {"owner_user_id": 7, "run_id": "attribution",
                              "source_head_count": 3, "query_limit": 200,
                              "heads_complete": True, "strategies_complete": True,
                              "bots_complete": True,
                              "filters": {"asset": None, "quote_currency": None,
                                          "timeframe": None, "setup_ids": None}},
                 "setups": [
                     {"setup_id": 1, "name": "MSFT plan", "symbol": "MSFT", "timeframe": "4H", "setup_type": "trade"},
                     {"setup_id": 2, "name": "SOL daily", "symbol": "SOL",
                      "pair": "SOL/EUR", "pair_identity": "verified",
                      "timeframe": "1D", "setup_type": "dca",
                      "min_benchmark_score": None, "max_benchmark_score": None,
                      "linked_strategies": [{"strategy_id": 12, "name": "Daily rule"}],
                      "linked_bots": [{"bot_id": 22, "name": "Daily bot", "strategy_id": 12}]},
                     {"setup_id": 3, "name": "SOL bands", "symbol": "SOL",
                      "pair": "SOL/EUR", "pair_identity": "verified",
                      "timeframe": "4H", "setup_type": "trade",
                      "min_benchmark_score": 50, "max_benchmark_score": 70,
                      "linked_strategies": [{"strategy_id": 13, "name": "Band rule"}],
                      "linked_bots": []}]}}]}
    before = deepcopy(raw)
    selected = []

    class Responses:
        def __init__(self):
            self.calls = []

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            if len(self.calls) == 1:
                return SimpleNamespace(
                    id="inventory", status="completed", output_text="",
                    output=[SimpleNamespace(
                        type="function_call", call_id="inventory-call",
                        name="get_saved_setup_inventory",
                        arguments=json.dumps({"selection_scope": "collection",
                                              "answer_mode": "list"}))])
            return SimpleNamespace(id="main-final", status="completed",
                                   output_text=original, output=[])

    async def read(call):
        selected.append(call)
        return raw

    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=7, run_id="attribution", conversation_id="conversation",
        model_led_coach=True)
    front.reads = read
    result = asyncio.run(front.run(
        message=message, locale=locale, conversation_context={},
        proposal_capability=False, instructions=front._model_led_instructions(locale)))

    assert len(responses.calls) == 2
    for request in responses.calls:
        assert "specific saved object's name" in request["instructions"]
        assert "independent completed reads" in request["instructions"]
        assert "within its stated coverage" in request["instructions"]
        assert "first read the exact owner-bound setup and linked strategy" not in request["instructions"]
        assert "does not establish which setup the trader meant" in request["instructions"]
        assert "without reopening that choice" in request["instructions"]
        assert request.get("tool_choice", "auto") == "auto"
    assert len(selected) == 1
    assert selected[0].read_tools == ("read_saved_setup_inventory",)
    shown = [item for item in responses.calls[1]["input"]
             if isinstance(item, dict) and item.get("type") == "function_call_output"]
    assert len(shown) == 1
    data = json.loads(shown[0]["output"])["results"][0]["data"]
    assert data["returned_setup_memberships"]["SOL/EUR"]["setup_ids"] == [2, 3]
    assert [row["name"] for row in data["setups"]] == ["MSFT plan", "SOL daily", "SOL bands"]
    comparison = data["saved_condition_comparison"]
    assert comparison["fields"]["timeframe"]["equal_value_groups"] == [
        {"value": "4H", "setup_ids": [1, 3]}, {"value": "1D", "setup_ids": [2]}]
    assert comparison["selects_setup"] is False
    assert raw == before
    assert result.response.text == original
    assert result.proposal_analysis is None
