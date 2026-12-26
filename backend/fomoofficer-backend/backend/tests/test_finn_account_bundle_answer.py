import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from backend.services.finn_v2_account_bundle_answer import render_account_bundle_answer
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


def _trace():
    return ({"result": {"results": [
        {"scope": "read_active_setup", "status": "completed", "data": {
            "setup_id": 11, "symbol": "ETH", "dca_frequency": "weekly",
        }},
        {"scope": "read_linked_strategy", "status": "completed", "data": {
            "strategy_id": 22, "setup_id": 11, "symbol": "ETH", "base_amount": 10.5,
        }},
        {"scope": "read_bot_status", "status": "completed", "data": {
            "bot_id": 33, "is_active": False, "is_live": False,
            "latest_decision": {"action": "hold", "decision_at": "2026-11-07T09:12:00+00:00"},
        }},
        {"scope": "read_portfolio", "status": "completed", "data": {
            "bots": [{"bot_id": 33, "setup_id": 11, "strategy_id": 22, "is_live": False,
                      "symbol": "ETH", "position_qty": 0.01}],
        }},
    ]}},)


def test_account_bundle_answer_uses_exact_source_instant_and_paper_state():
    answer = render_account_bundle_answer(_trace(), locale="nl")
    assert "weekly" in answer
    assert "10.5 EUR" in answer
    assert "gepauzeerd" in answer
    assert "Paper (niet live)" in answer
    assert "0.01 ETH" in answer
    assert "hold (aanhouden) op 2026-11-07 09:12:00 UTC" in answer
    assert "2026-11-07 10:12:00 CET" in answer


def test_account_bundle_answer_fails_closed_on_mismatched_or_missing_sources():
    trace = _trace()
    trace[0]["result"]["results"][3]["data"]["bots"][0]["strategy_id"] = 99
    assert render_account_bundle_answer(trace, locale="nl") is None
    assert render_account_bundle_answer(_trace(), locale="en") is None
    trace = _trace()
    trace[0]["result"]["results"][2]["data"]["latest_decision"]["decision_at"] = "2026-11-07 09:12"
    assert render_account_bundle_answer(trace, locale="nl") is None
    trace = _trace()
    trace[0]["result"]["results"][2]["data"]["is_live"] = True
    trace[0]["result"]["results"][3]["data"]["bots"][0]["is_live"] = True
    assert render_account_bundle_answer(trace, locale="nl") is None


def test_account_followup_keeps_owner_source_and_original_main_answer():
    prior = {"terminal_status": "completed", "owner_user_id": 7,
             "tool_trace": [{"result": {"results": [
                 {"scope": scope, "status": "completed", "data": {}}
                 for scope in ("read_active_setup", "read_linked_strategy",
                               "read_bot_status", "read_portfolio")
             ]}}]}

    def run_with_main_text(text):
        fake = FakeResponses(
            response("read", calls=(tool_call("owner", "get_active_plan_and_strategy", {}),)),
            response("answer", text=text),
        )
        front = FinnResponsesFrontDoor(
            client=SimpleNamespace(responses=fake), session=object(),
            user_id=7, run_id="account-followup", model_led_coach=True,
        )
        front.reads = AsyncMock(return_value=_trace()[0]["result"])
        front.reads.session_factory = None
        result = asyncio.run(front.run(
            message="Wat weet je daarvan zeker? Geef dezelfde vier feiten uit mijn opgeslagen gegevens.",
            instructions=front._model_led_instructions("nl"), conversation_context={},
            verified_asset="ETH", previous_response=prior,
            workspace_hints={"page": "/asset", "symbol": "ETH"},
        ))
        assert fake.requests[0]["tool_choice"] == "auto"
        assert front.reads.await_args.args[0].name == "get_active_plan_and_strategy"
        assert result.response.tool_trace[0]["result"]["results"] == _trace()[0]["result"]["results"]
        assert result.response.text == text
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        assert result.response.account_source_projection is False
        assert result.response.model_owned_repair is False
        return result

    uncertain = run_with_main_text("De laatste beslissing was gisteren om 09:12 CET.")
    assert "hold (aanhouden)" not in uncertain.response.text  # QA content gap; no fabricated certification.
    correct = render_account_bundle_answer(_trace(), locale="nl")
    positive = run_with_main_text(correct)
    assert "hold (aanhouden) op 2026-11-07 09:12:00 UTC" in positive.response.text
    assert "2026-11-07 10:12:00 CET" in positive.response.text
