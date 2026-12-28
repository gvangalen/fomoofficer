"""Keep the real front-door contract for a completed two-owner-bot read.

Earlier source regressions replaced that contract before finalization.  This
control retains the actual producer output and does not require an order fill.
"""

import asyncio
import re
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.tests.test_cfo_shared_owner_remaining_context import public_turns
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


@pytest.mark.parametrize("asset", ["BTC", "SOL"])
def test_two_completed_owner_decisions_keep_real_frontdoor_contract(monkeypatch, asset):
    import backend.services.finn_v2_responses_front_door as front_module

    turn = public_turns("shared_owner_unbound_vs_bound_bot")[0]
    question = turn["question"].replace("BTC", asset)
    trace = deepcopy(turn["tool_trace"])
    history = next(row["data"] for call in trace
                   for row in call["result"]["results"]
                   if row["scope"] == "read_review_history")
    second = deepcopy(history["latest_bot_decisions"][0])
    second.update(bot_id=11117, decision_id=1111700,
                  bot_name="Eigen tweede bot", bot_pair_bound=True,
                  bot_pair_configured=True, pair="BTC/EUR",
                  decision_reason="Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.",
                  safety_reason="Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.")
    history["latest_bot_decisions"].append(second)

    def replace_asset(value):
        if isinstance(value, str):
            return value.replace("BTC", asset)
        if isinstance(value, dict):
            return {key: replace_asset(item) for key, item in value.items()}
        if isinstance(value, list):
            return [replace_asset(item) for item in value]
        return value

    trace = replace_asset(trace)
    calls = []

    async def read(call):
        calls.append(call)
        return deepcopy(trace[0]["result"])

    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    fake = FakeResponses(
        response("read", calls=(tool_call("read", "get_decision_history", {
                "asset": asset}),)),
        response("answer", text="Ik kan dit nog niet onderbouwen met betrouwbare gegevens."))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake),
        session=object(), user_id=7, run_id="public-real-two-bot-contract",
        model_led_coach=True)
    front.reads = read
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    result = asyncio.run(front.run(message=question,
        instructions=front._model_led_instructions("nl"), conversation_context={},
        verified_asset=None, workspace_hints={"page": "/asset", "symbol": asset,
                                              "quote_currency": "USDT"}))
    assert calls and calls[0].name == "get_decision_history"
    assert calls[0].inputs.get("asset") == asset
    assert calls[0].inputs.get("quote_currency") == "EUR"
    assert "bot_id" not in calls[0].inputs
    completed = [row for item in result.response.tool_trace
                 for row in (item.get("result") or {}).get("results", [])
                 if row.get("scope") == "read_review_history" and row.get("status") == "completed"]
    assert len(completed) == 1
    decisions = completed[0]["data"]["latest_bot_decisions"]
    assert {row["bot_id"] for row in decisions} == {11115, 11117}
    assert result.model_owned_read_admission is not None
    assert result.response.text == "Ik kan dit nog niet onderbouwen met betrouwbare gegevens."
    # Native publication remains that unverified Main answer. The direct
    # minimal renderer below is the still-reachable legacy repair contract.
    answer = _minimal_read_answer(message=question,
        prepared=SimpleNamespace(locale="nl", proposal_analysis=None,
                                 previous_response=None, response=result.response),
        owner_user_id=7, conversation_id="public-real-two-bot-contract",
        user_time_zone="Europe/Amsterdam")
    assert answer.status in {"completed", "clarification_required"}, (answer.reason, answer.text)
    assert "11115" in answer.text and "11117" in answer.text
    assert "onvoldoende" in answer.text.lower()
    assert "setupvoorwaarden" in answer.text.lower()
    assert "Een vast handelspaar voor deze bot is niet bevestigd" in answer.text
    assert f"Het vaste botpaar is {asset}/EUR" in answer.text
    assert not re.search(r"\bbot\s*#?\s*(?:11115|11117)\s+(?:heeft\s+)?(?:gekocht|kocht|uitgevoerd)\b",
                         answer.text, re.I)
    assert "50/100" not in answer.text
