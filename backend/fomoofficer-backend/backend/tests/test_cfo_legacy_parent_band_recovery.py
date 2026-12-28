"""A saved parent rule remains known when the bot's trading pair is unknown."""

import asyncio
import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


FIXTURE = Path(__file__).parent / "fixtures" / "cfo_legacy_parent_band_public_reads.json"


@pytest.mark.parametrize("asset", ["BTC", "SOL"])
@pytest.mark.parametrize("route", ["legacy", "native_missing_band", "native_with_band"])
def test_unbound_bot_keeps_saved_parent_band_separate_from_named_pair_score(monkeypatch, asset, route):
    import backend.services.finn_v2_responses_front_door as front_module

    def replace_asset(value):
        if isinstance(value, str):
            return value.replace("BTC", asset)
        if isinstance(value, dict):
            return {key: replace_asset(item) for key, item in value.items()}
        if isinstance(value, list):
            return [replace_asset(item) for item in value]
        return value

    case = replace_asset(json.loads(FIXTURE.read_text()))
    trace = deepcopy(case["tool_trace"])
    inventory = next(row["data"] for call in trace for row in call["result"]["results"]
                     if row["scope"] == "read_saved_setup_inventory")
    for setup in inventory["setups"]:
        if not any(bot.get("bot_id") == 11956 for bot in setup.get("linked_bots", [])):
            setup.update(min_benchmark_score="44", max_benchmark_score="55")
    inventory["setups"].reverse()
    by_name = {call["name"]: call for call in trace}

    async def read(call):
        return deepcopy(by_name[call.name]["result"])

    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    draft = case["draft"]
    if route == "native_with_band":
        draft += (f" Het opgeslagen ouderplan van bot 11956 heeft scoreband 90–100. "
                  f"De afzonderlijke {asset}/EUR-benchmarkscore koppelt dit plan niet aan dat handelspaar.")
    fake = FakeResponses(
        response("read", calls=tuple(tool_call(str(index), call["name"], {
            key: value for key, value in call["arguments"].items()
            if not key.startswith("_") and key != "bot_id"})
            for index, call in enumerate(trace))),
        response("answer", text=draft))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake),
        session=object(), user_id=7, run_id="public-legacy-parent-band", model_led_coach=True)
    front.reads = read
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    result = asyncio.run(front.run(message=case["question"],
        instructions=front._model_led_instructions("nl"), conversation_context={},
        verified_asset=asset, workspace_hints={"page": "/bot", "symbol": asset,
                                               "quote_currency": "USDT", "bot_id": 11956},
        force_read_repair=route == "legacy"))
    inventory_rows = [row for call in result.response.tool_trace
                      for row in (call.get("result") or {}).get("results") or []
                      if row.get("scope") == "read_saved_setup_inventory"]
    assert len(inventory_rows) == 1
    assert any(setup.get("min_benchmark_score") == "90"
               and setup.get("max_benchmark_score") == "100"
               and any(bot.get("bot_id") == 11956 for bot in setup.get("linked_bots") or [])
               for setup in inventory_rows[0]["data"]["setups"])
    if route != "legacy":
        assert result.proposal_analysis is None
        assert result.model_owned_read_admission is not None
        assert result.response.text == draft
        assert ("90–100" in result.response.text) is (route == "native_with_band")
        assert f"{asset}/EUR" in result.response.text
        # A wrong scripted Main omission remains a QA content negative; the
        # native boundary does not invent the saved band or certify its prose.
        return
    answer = _minimal_read_answer(message=case["question"],
        prepared=SimpleNamespace(locale="nl", proposal_analysis=None,
                                 previous_response=None, response=result.response),
        owner_user_id=7, conversation_id="public-legacy-parent-band",
        user_time_zone="Europe/Amsterdam")
    assert answer.status in {"completed", "clarification_required"}, (answer.reason, answer.text)
    assert "90–100" in answer.text, answer.text
    assert "44–55" not in answer.text
    assert "11956" in answer.text
    assert f"{asset}/EUR" in answer.text and "50" in answer.text
    assert "niet" in answer.text.lower() and any(
        word in answer.text.lower() for word in ("gekoppeld", "binding", "bevestigd"))
    assert "wacht" in answer.text.lower()
    assert "bron" in answer.text.lower()
