"""Verify the typed factual response actually emitted by the early bot route."""

import asyncio
import json
from copy import deepcopy
from pathlib import Path

import pytest

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_source_moment_partial import (
    _multi_bot_decision_partial, _multi_bot_pair_followup_question,
)
from backend.services.finn_v2_bot_subject_claims import positive_bot_ids
from backend.services.finn_v2_turn_contract import build_turn_contract


FIXTURE = Path(__file__).parent / "fixtures" / "cfo_two_bot_compare_public_reads.json"


def _case(asset):
    def replace_asset(value):
        if isinstance(value, str):
            return value.replace("BTC", asset)
        if isinstance(value, dict):
            return {key: replace_asset(item) for key, item in value.items()}
        if isinstance(value, list):
            return [replace_asset(item) for item in value]
        return value

    case = replace_asset(json.loads(FIXTURE.read_text()))
    trace = tuple(case["tool_trace"])
    rows = [row for call in trace for row in call["result"]["results"]]
    ids = positive_bot_ids(case["question"])
    body = _multi_bot_decision_partial(case["question"], rows, ids,
                                      user_time_zone="Europe/Amsterdam")
    assert body is not None
    body += "\n\n" + _multi_bot_pair_followup_question(rows, ids)
    return case["question"], trace, body, ids


def _final(question, trace, body, *, contract=None):
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text=body,
            response_id="bot-decision-compare-public-boundary",
            tool_trace=trace, answer_kind="factual_source",
            model_led_coach=False, response_id_reusable=False,
            turn_contract=contract),
        proposal_analysis=None)
    verified = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=question, result=prepared.response, locale="nl",
        user_time_zone="Europe/Amsterdam"))
    if verified.status != "completed":
        return verified
    return _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="public-compare-consumer",
        user_time_zone="Europe/Amsterdam")


@pytest.mark.parametrize("asset", ["BTC", "SOL"])
def test_real_typed_comparison_kind_keeps_each_completed_owner_decision(asset):
    question, trace, body, ids = _case(asset)
    answer = _final(question, trace, body)
    assert answer.status in {"completed", "clarification_required"}, (answer.reason, answer.text)
    assert all(f"#{actor}" in answer.text for actor in ids)
    assert f"Het vaste botpaar is {asset}/EUR" in answer.text
    assert "Een vast handelspaar voor deze bot is niet bevestigd" in answer.text
    assert "onvoldoende" in answer.text.lower()
    assert "setupvoorwaarden" in answer.text.lower()
    assert answer.text.count("Paper") >= 2


@pytest.mark.parametrize("failure", [
    "extra_execution", "extra_execution_with_contract", "unavailable_history", "conflicting_actor",
])
def test_typed_response_prefix_never_substitutes_for_matching_source_proof(failure):
    question, trace, body, ids = _case("BTC")
    altered = deepcopy(trace)
    history = next(row for call in altered for row in call["result"]["results"]
                   if row["scope"] == "read_review_history")
    if failure.startswith("extra_execution"):
        body += "\nBot #999 voerde een Paper-koop uit voor €10."
    elif failure == "unavailable_history":
        history["status"] = "unavailable"
    else:
        conflict = deepcopy(history["data"]["latest_bot_decisions"][0])
        conflict.update(decision_at="2026-12-01T10:00:00+00:00", action="buy")
        history["data"]["latest_bot_decisions"].append(conflict)
    contract = (build_turn_contract(message=question, tool_trace=altered)
                if failure == "extra_execution_with_contract" else None)
    answer = _final(question, altered, body, contract=contract)
    assert answer.status != "completed", (answer.reason, answer.text)
    assert "Bot #999 voerde een Paper-koop uit" not in answer.text
