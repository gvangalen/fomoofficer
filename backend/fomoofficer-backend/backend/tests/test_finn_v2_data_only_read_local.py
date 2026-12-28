"""Local prototype boundaries; the provider and owner read are scripted."""

import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from types import SimpleNamespace
from types import MethodType
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_data_only_read import (
    DataOnlyOwnerLookup, DataOnlyReadCatalog, READ_TOOL_NAMES, eligible, enabled,
    workspace_navigation_hint,
)
from backend.services.finn_v2_responses_loop import (
    FinnResponsesError, FinnResponsesLoop, _read_provider_completion,
)
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolError
from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import RuntimeContractConflictError
from backend.services.finn_v2_private_observation import (
    append_private_observation, MAX_EVENTS, PRIVATE_COACH_AUDIT_KEY,
)


class ScriptedResponses:
    def __init__(self, tool_name="get_saved_bots"):
        self.requests = []
        self.tool_name = tool_name

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        if len(self.requests) == 1:
            call = SimpleNamespace(type="function_call", call_id="read-1",
                                   name=self.tool_name, arguments="{}")
            return SimpleNamespace(id="model-read", status="completed",
                                   output=[call], output_text="")
        return SimpleNamespace(id="model-answer", status="completed", output=[],
                               output_text="  Er zijn twee eigen plannen; welk bedoel je?\n")


def make_loop(responses, *, read_owner=7):
    calls = []
    observations = []
    checkpoints = []

    async def owner_read(call):
        calls.append(call)
        return {"status": "completed", "tool": call.name,
                "evidence_boundary": "Old renderer instruction is audit only.",
                "results": [{"scope": "read_saved_setup_inventory", "status": "completed",
                             "owner_user_id": read_owner,
                             "data": {"setups": [
                                 {"setup_id": 9, "pair": "AAPL/USD", "is_live": False},
                                 {"setup_id": 10, "pair": "AAPL/USD", "is_live": False},
                             ], "complete": True}}]}

    async def checkpoint(response_id, trace):
        checkpoints.append((response_id, trace))

    async def observe(event):
        observations.append(event)

    loop = FinnResponsesLoop(
        client=SimpleNamespace(responses=responses), executor=owner_read,
        catalog=DataOnlyReadCatalog(), on_tool_result=checkpoint,
        on_private_observation=observe,
    )
    return loop, calls, checkpoints, observations


def test_local_flag_and_nonwrite_admission(monkeypatch):
    monkeypatch.delenv("FINN_DATA_ONLY_READ_EXPERIMENT", raising=False)
    monkeypatch.setenv("APP_ENV", "local_finn")
    assert not enabled()
    monkeypatch.setenv("FINN_DATA_ONLY_READ_EXPERIMENT", "1")
    assert not eligible("Wat zijn mijn plannen?", {}, user_id=7)
    monkeypatch.setenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "7")
    assert eligible("Wat zijn mijn opgeslagen plannen? Lees alleen.", {}, user_id=7)
    assert eligible("Wat is mijn setup en sla die op?", {}, user_id=7)
    assert not eligible("Wat zijn mijn plannen?", {}, user_id=8)
    assert not eligible("Wat zijn mijn plannen?", {"active_guided_operation": {"operation_id": "create_setup"}}, user_id=7)
    assert not eligible("ja", {"open_proposal_id": "proposal-1"}, user_id=7)
    assert not eligible("akkoord", {"responses_clarification": {"reason": "choice_required"}}, user_id=7)
    assert not eligible("Wat zijn mijn plannen?", {"operation_state": {"operation_id": "create_setup"}}, user_id=7)
    assert not eligible("ja", {}, user_id=7, prior_state={"guided_state": {"operation_id": "create_setup"}})
    assert not eligible("ja", {"pending_independent_strategy": {"setup_id": 9}}, user_id=7)
    assert not eligible("ja", {"accepted_independent_strategy": {"setup_id": 9}}, user_id=7)
    assert not eligible("Wat zijn mijn plannen?", {}, user_id=7, message_override="server rewrite")
    monkeypatch.setenv("APP_ENV", "production")
    assert not enabled()


def test_catalog_is_explicit_read_only_and_rejects_model_ids():
    catalog = DataOnlyReadCatalog()
    names = {item["name"] for item in catalog.definitions()}
    assert names == READ_TOOL_NAMES
    assert all(name.startswith("get_") for name in names)
    assert not {"get_active_plan_and_strategy", "get_saved_setup",
                "get_linked_strategies"} & names
    for alias in ("get_active_plan_and_strategy", "get_saved_setup",
                  "get_linked_strategies"):
        with pytest.raises(FinnResponsesToolError, match="data_only_read_tool_denied"):
            catalog.validate(alias, {"setup_name": None, "strategy_name": None})
    with pytest.raises(FinnResponsesToolError):
        catalog.validate("create_manual_trade_plan_proposal", {})
    with pytest.raises(FinnResponsesToolError):
        catalog.validate("get_saved_bots", {"bot_id": 92})


def test_original_question_raw_owner_dto_and_ai_text_are_preserved():
    responses = ScriptedResponses()
    loop, calls, checkpoints, observations = make_loop(responses)
    question = "Wat is de basisinleg van mijn AAPL-plan? Lees alleen."
    result = asyncio.run(loop.run_data_only_read(
        message=question,
        prior_visible_turns=({"role": "assistant", "text": "Vorige beurt was onzeker."},),
        workspace_context=workspace_navigation_hint({
            "page": "/bot", "bot_id": 304, "setup_id": 1,
            "strategy_id": 1, "symbol": "BTC", "quote_currency": "EUR",
            "session_id": "secret", "client_context": {"token": "secret"},
        }),
    ))
    assert responses.requests[0]["input"][-1] == {"role": "user", "content": question}
    assert '"bot_id": 304' in responses.requests[0]["input"][-2]["content"]
    assert "secret" not in str(responses.requests[0]["input"])
    assert responses.requests[0]["tool_choice"] == "auto"
    assert responses.requests[0]["store"] is False
    assert responses.requests[0]["max_output_tokens"] == 1000
    assert responses.requests[1]["tool_choice"] == "auto"
    assert len(calls) == 1 and calls[0].name == "get_saved_bots"
    assert len(checkpoints) == 1
    assert result.text == "  Er zijn twee eigen plannen; welk bedoel je?\n"
    assert result.answer_kind == "data_only_read"
    assert result.tool_trace[0]["result"]["results"][0]["data"]["setups"][1]["setup_id"] == 10
    assert "evidence_boundary" in result.tool_trace[0]["result"]
    assert "evidence_boundary" not in responses.requests[1]["input"][-1]["output"]
    assert [event["kind"] for event in observations] == [
        "provider_completion", "tool_model_view", "provider_completion", "model_draft"]
    assert json.loads(observations[0]["content"])["classification"] == "completed"
    assert observations[-1]["content"] == result.text


def test_nonread_tool_cannot_reach_executor():
    responses = ScriptedResponses(tool_name="create_manual_trade_plan_proposal")
    loop, calls, _, observations = make_loop(responses)
    with pytest.raises(FinnResponsesError, match="data_only_read_tool_denied"):
        asyncio.run(loop.run_data_only_read(message="Wat zijn mijn plannen?"))
    assert calls == []
    assert observations[-1]["kind"] == "tool_validation_failure"
    assert '"tool_name": "create_manual_trade_plan_proposal"' in observations[-1]["content"]


def test_workspace_hint_is_bounded_and_not_a_selection_certificate():
    hint = workspace_navigation_hint({
        "page": "/bot", "bot_id": 304, "setup_id": 1,
        "strategy_id": 1, "symbol": "BTC", "quote_currency": "EUR",
        "pair": "BTC/EUR", "is_live": False, "budget_total_eur": 100,
        "session_id": "private", "answer": "old value",
    })
    assert hint == {
        "kind": "submitted_workspace_context",
        "authority": "navigation_hint_only", "route": "/bot",
        "viewed_resource_ids": {"bot_id": 304, "setup_id": 1, "strategy_id": 1},
        "viewed_instrument": {"symbol": "BTC", "quote_currency": "EUR",
                              "pair": "BTC/EUR"},
        "viewed_environment": "paper",
    }
    assert workspace_navigation_hint({"bot_id": True, "page": "https://bad.example/x"}) == {}


def test_fifth_round_is_reserved_for_answer_without_more_reads():
    class FiveRoundResponses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            number = len(self.requests)
            if number <= 4:
                return SimpleNamespace(
                    id=f"read-{number}", status="completed", output=[SimpleNamespace(
                        type="function_call", call_id=f"call-{number}",
                        name="get_saved_bots", arguments="{}")], output_text="")
            return SimpleNamespace(id="answer-5", status="completed", output=[],
                                   output_text="  Gegevens gelezen.\n")

    responses = FiveRoundResponses()
    loop, calls, _, _ = make_loop(responses)
    result = asyncio.run(loop.run_data_only_read(message="Wat zijn mijn plannen?"))
    assert len(calls) == 4
    assert len(responses.requests) == 5
    assert [request["tool_choice"] for request in responses.requests] == [
        "auto", "auto", "auto", "auto", "none"]
    assert result.text == "  Gegevens gelezen.\n"


def test_rejected_call_records_only_private_shape_before_denial():
    class InvalidResponses:
        async def create(self, **kwargs):
            return SimpleNamespace(id="rejected-1", status="completed", output=[
                SimpleNamespace(type="function_call", call_id="invalid-1",
                                name="get_saved_setup",
                                arguments='{"setup_name":"SECRET VALUE","setup_id":304}')
            ], output_text="")

    loop, calls, checkpoints, observations = make_loop(InvalidResponses())
    with pytest.raises(FinnResponsesError, match="data_only_read_tool_denied"):
        asyncio.run(loop.run_data_only_read(message="Welke setup?"))
    assert calls == [] and checkpoints == []
    assert [event["kind"] for event in observations] == [
        "provider_completion", "tool_validation_failure"]
    private = observations[-1]
    assert private["metadata"]["provider_response_id"] == "rejected-1"
    assert "SECRET VALUE" not in str(private)
    assert '"setup_name": "string"' in private["content"]
    assert '"setup_id": "number"' in private["content"]
    assert '"validation_reason": "data_only_read_tool_denied"' in private["content"]


def test_fifth_round_tool_is_not_executed_and_private_reason_is_bounded():
    class FiveToolResponses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            index = len(self.requests)
            return SimpleNamespace(id=f"response-{index}", status="completed",
                                   output=[SimpleNamespace(
                                       type="function_call", call_id=f"call-{index}",
                                       name="get_saved_bots", arguments="{}")],
                                   output_text="")

    responses = FiveToolResponses()
    loop, calls, checkpoints, observations = make_loop(responses)
    with pytest.raises(FinnResponsesError, match="data_only_read_round_limit"):
        asyncio.run(loop.run_data_only_read(message="Wat zijn mijn plannen?"))
    assert len(calls) == len(checkpoints) == 4
    assert len(responses.requests) == 5
    assert responses.requests[-1]["tool_choice"] == "none"
    assert observations[-1]["kind"] == "tool_validation_failure"
    assert '"validation_reason": "data_only_read_round_limit"' in observations[-1]["content"]


@pytest.mark.parametrize("status,details,expected", [
    ("incomplete", {"reason": "max_output_tokens"}, "data_only_read_provider_incomplete_max_output_tokens"),
    ("incomplete", {"reason": "content_filter"}, "data_only_read_provider_incomplete_content_filter"),
    ("incomplete", {"reason": "private-secret"}, "data_only_read_provider_incomplete_unknown"),
    ("failed", None, "data_only_read_provider_failed"),
    ("in_progress", None, "data_only_read_provider_not_completed"),
    ("completed", None, "data_only_read_provider_missing_id"),
])
def test_noncompleted_envelope_is_classified_before_any_output_or_tool(
        status, details, expected):
    class AbortedResponses:
        async def create(self, **kwargs):
            return SimpleNamespace(
                id=None if status == "completed" else "response-1", status=status,
                incomplete_details=details,
                usage={"input_tokens": 30, "output_tokens": 1000,
                       "output_tokens_details": {"reasoning_tokens": 990}},
                output=[SimpleNamespace(type="function_call", call_id="would-execute",
                                        name="get_saved_bots", arguments="{}")],
                output_text="private-partial-answer",
                error={"message": "private-secret"},
            )

    loop, calls, checkpoints, observations = make_loop(AbortedResponses())
    with pytest.raises(FinnResponsesError, match=f"^{expected}$"):
        asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert calls == checkpoints == []
    expected_attempts = 2 if expected == "data_only_read_provider_incomplete_max_output_tokens" else 1
    assert [event["kind"] for event in observations] == ["provider_completion"] * expected_attempts
    event = observations[0]
    recorded = json.loads(event["content"])
    assert recorded["classification"] == expected
    assert recorded["usage"] == {
        "input_tokens": 30, "output_tokens": 1000,
        "output_tokens_details": {"reasoning_tokens": 990},
    }
    assert recorded["max_output_tokens"] == 1000
    assert "private-secret" not in str(event)
    assert "private-partial-answer" not in str(event)
    assert len(str(event).encode()) < 512


def test_one_budget_reissue_uses_same_read_request_and_ignores_partial_output():
    class RetryResponses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return SimpleNamespace(
                    id="incomplete-1", status="incomplete",
                    incomplete_details={"reason": "max_output_tokens"},
                    usage={"output_tokens": 1000,
                           "output_tokens_details": {"reasoning_tokens": 799}},
                    output=[SimpleNamespace(type="function_call", call_id="partial-call",
                                            name="get_saved_bots", arguments="{}")],
                    output_text="partial-secret-answer",
                )
            return SimpleNamespace(id="completed-2", status="completed", output=[],
                                   output_text="  Complete antwoord.\n")

    responses = RetryResponses()
    loop, calls, checkpoints, observations = make_loop(responses)
    result = asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert result.text == "  Complete antwoord.\n"
    assert result.response_id == "completed-2"
    assert result.tool_trace == ()
    assert calls == checkpoints == []
    assert len(responses.requests) == 2
    first, second = responses.requests
    assert first["max_output_tokens"] == 1000
    assert second["max_output_tokens"] == 4096
    assert {key: value for key, value in first.items() if key != "max_output_tokens"} == {
        key: value for key, value in second.items() if key != "max_output_tokens"}
    assert [event["kind"] for event in observations] == [
        "provider_completion", "provider_completion", "model_draft"]
    assert [json.loads(event["content"])["max_output_tokens"] for event in observations[:2]] == [
        1000, 4096]
    assert "partial-secret-answer" not in str(observations)
    assert "partial-call" not in str(result)


def test_incomplete_budget_reissue_is_turn_wide_and_never_uses_partial_second_call():
    class TurnResponses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            n = len(self.requests)
            if n in (1, 2, 3):
                if n == 1:
                    return SimpleNamespace(id="read-1", status="completed", output=[
                        SimpleNamespace(type="function_call", call_id="call-1",
                                        name="get_saved_bots", arguments="{}")], output_text="")
                return SimpleNamespace(
                    id=f"incomplete-{n}", status="incomplete",
                    incomplete_details={"reason": "max_output_tokens"},
                    output=[SimpleNamespace(type="function_call", call_id=f"partial-{n}",
                                            name="get_saved_bots", arguments="{}")],
                    output_text=f"partial-{n}")
            pytest.fail("a second enlarged-budget retry was attempted")

    responses = TurnResponses()
    loop, calls, checkpoints, observations = make_loop(responses)
    with pytest.raises(FinnResponsesError, match="^data_only_read_provider_incomplete_max_output_tokens$"):
        asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert [request["max_output_tokens"] for request in responses.requests] == [1000, 1000, 4096]
    assert len(calls) == len(checkpoints) == 1
    assert [event["kind"] for event in observations] == [
        "provider_completion", "tool_model_view", "provider_completion", "provider_completion"]
    assert "partial-2" not in str(checkpoints)
    assert "partial-3" not in str(checkpoints)


def test_incomplete_without_response_id_or_lifecycle_reserve_is_not_reissued(monkeypatch):
    class IncompleteResponses:
        def __init__(self, response_id):
            self.response_id = response_id
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return SimpleNamespace(id=self.response_id, status="incomplete",
                                   incomplete_details={"reason": "max_output_tokens"},
                                   output_text="partial", output=[])

    for response_id, remaining in ((None, None), ("response-1", 6.5)):
        responses = IncompleteResponses(response_id)
        loop, calls, checkpoints, observations = make_loop(responses)
        monkeypatch.setattr(
            "backend.services.finn_v2_responses_loop.remaining_lifecycle_seconds",
            lambda: remaining)
        with pytest.raises(FinnResponsesError, match="^data_only_read_provider_incomplete_max_output_tokens$"):
            asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
        assert len(responses.requests) == 1
        assert calls == checkpoints == []
        assert [event["kind"] for event in observations] == ["provider_completion"]


def test_fifth_round_reissue_keeps_no_tool_choice_and_rejects_tool_output():
    class FifthRoundResponses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            n = len(self.requests)
            if n <= 4:
                return SimpleNamespace(id=f"read-{n}", status="completed", output=[
                    SimpleNamespace(type="function_call", call_id=f"call-{n}",
                                    name="get_saved_bots", arguments="{}")], output_text="")
            if n == 5:
                return SimpleNamespace(id="incomplete-5", status="incomplete",
                                       incomplete_details={"reason": "max_output_tokens"},
                                       output_text="partial-answer", output=[])
            return SimpleNamespace(id="completed-6", status="completed", output=[
                SimpleNamespace(type="function_call", call_id="forbidden-sixth",
                                name="get_saved_bots", arguments="{}")], output_text="")

    responses = FifthRoundResponses()
    loop, calls, checkpoints, observations = make_loop(responses)
    with pytest.raises(FinnResponsesError, match="^data_only_read_round_limit$"):
        asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert len(calls) == len(checkpoints) == 4
    assert len(responses.requests) == 6
    assert [r["tool_choice"] for r in responses.requests[-2:]] == ["none", "none"]
    assert [r["max_output_tokens"] for r in responses.requests[-2:]] == [1000, 4096]
    assert observations[-1]["kind"] == "tool_validation_failure"
    assert "partial-answer" not in str(observations)


def test_reissue_shares_original_provider_round_deadline():
    class TimedResponses:
        def __init__(self):
            self.requests = []
            self.timeouts = []
            self.responses = self

        def with_options(self, *, max_retries, timeout):
            assert max_retries == 0
            self.timeouts.append(timeout)
            return self

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                await asyncio.sleep(0.02)
                return SimpleNamespace(id="incomplete-1", status="incomplete",
                                       incomplete_details={"reason": "max_output_tokens"},
                                       output=[], output_text="")
            return SimpleNamespace(id="complete-2", status="completed", output=[],
                                   output_text="Complete antwoord.")

    responses = TimedResponses()
    loop, _, _, _ = make_loop(responses)
    loop.client = responses
    loop.provider_timeout_seconds = 1.0
    result = asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert result.text == "Complete antwoord."
    assert len(responses.timeouts) == 2
    assert 0 < responses.timeouts[1] < responses.timeouts[0] <= 1.0


def test_cancelled_provider_request_does_not_retry_or_publish():
    class CancelledResponses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            raise asyncio.CancelledError()

    responses = CancelledResponses()
    loop, calls, checkpoints, observations = make_loop(responses)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert len(responses.requests) == 1
    assert calls == checkpoints == observations == []


@pytest.mark.parametrize("observer_mode", ["capped", "broken"])
def test_reissue_does_not_depend_on_private_observer(observer_mode):
    class RetryResponses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return SimpleNamespace(id="incomplete-1", status="incomplete",
                                       incomplete_details={"reason": "max_output_tokens"},
                                       output_text="partial", output=[])
            return SimpleNamespace(id="complete-2", status="completed", output=[],
                                   output_text="Complete antwoord.")

    responses = RetryResponses()
    loop, calls, checkpoints, _ = make_loop(responses)
    state = {}
    if observer_mode == "capped":
        for _ in range(MAX_EVENTS):
            state = append_private_observation(
                state, {"kind": "model_draft", "content": "prior private data"})

    async def unavailable_observer(event):
        nonlocal state
        if observer_mode == "broken":
            raise RuntimeError("private-secret")
        state = append_private_observation(state, event)

    loop.on_private_observation = unavailable_observer
    result = asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert result.text == "Complete antwoord."
    assert [r["max_output_tokens"] for r in responses.requests] == [1000, 4096]
    assert calls == checkpoints == []
    if observer_mode == "capped":
        assert state[PRIVATE_COACH_AUDIT_KEY]["dropped_events"] == 3
        assert "partial" not in json.dumps(state)


def test_completion_event_is_allowlisted_and_invalid_metadata_is_not_retained():
    response = {
        "id": "response-1\nprivate-secret", "status": "private-secret",
        "incomplete_details": {"reason": "private-secret"},
        "usage": {"input_tokens": True, "output_tokens": -1,
                  "total_tokens": 10_000_001,
                  "output_tokens_details": {"reasoning_tokens": "private-secret"},
                  "api_key": "private-secret"},
        "output_text": "private-partial-answer", "error": {"message": "private-secret"},
    }
    event, code, response_id = _read_provider_completion(
        response, round_index=5, max_output_tokens=1000)
    assert code == "data_only_read_provider_not_completed"
    assert response_id is None
    assert json.loads(event["content"]) == {
        "classification": code, "incomplete_reason": None,
        "response_id": None, "status": "unknown", "usage": {},
        "max_output_tokens": 1000,
    }
    assert event["metadata"] == {"round_index": 5}
    assert "private-secret" not in str(event)
    assert "private-partial-answer" not in str(event)


@pytest.mark.parametrize("count", [True, -1, 10_000_001, "1000", 1.5])
def test_invalid_reasoning_token_count_cannot_enter_private_event(count):
    response = SimpleNamespace(
        id="response-1", status="incomplete",
        incomplete_details={"reason": "max_output_tokens"},
        usage={"output_tokens_details": {"reasoning_tokens": count}},
    )
    event, code, _ = _read_provider_completion(
        response, round_index=1, max_output_tokens=1000)
    assert code == "data_only_read_provider_incomplete_max_output_tokens"
    assert json.loads(event["content"])["usage"] == {}


@pytest.mark.parametrize("failure,expected", [
    (RuntimeError("SECRET raw provider body"), "data_only_read_provider_request_failed"),
    (asyncio.TimeoutError("SECRET raw timeout body"), "data_only_read_provider_timeout"),
])
def test_sdk_exception_is_fixed_code_without_raw_body_or_tool_use(failure, expected, caplog):
    class FailedResponses:
        async def create(self, **kwargs):
            raise failure

    loop, calls, checkpoints, observations = make_loop(FailedResponses())
    with pytest.raises(FinnResponsesError, match=f"^{expected}$"):
        asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert calls == checkpoints == []
    assert [event["kind"] for event in observations] == ["provider_completion"]
    assert json.loads(observations[0]["content"]) == {
        "classification": expected, "incomplete_reason": None,
        "max_output_tokens": 1000, "response_id": None,
        "status": "request_error", "usage": {},
    }
    assert "SECRET" not in str(observations)
    assert "SECRET" not in caplog.text


def test_private_observer_failure_does_not_change_provider_failure(caplog):
    class AbortedResponses:
        async def create(self, **kwargs):
            return SimpleNamespace(id="response-1", status="incomplete",
                                   incomplete_details={"reason": "max_output_tokens"},
                                   output_text="private-partial-answer", output=[])

    loop, calls, checkpoints, _ = make_loop(AbortedResponses())

    async def broken_observer(event):
        raise RuntimeError("private-secret")

    loop.on_private_observation = broken_observer
    with pytest.raises(FinnResponsesError, match="^data_only_read_provider_incomplete_max_output_tokens$"):
        asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert calls == checkpoints == []
    assert "private-secret" not in caplog.text
    assert "private-partial-answer" not in caplog.text


def test_full_private_audit_drops_event_but_retains_fixed_failure_code():
    class AbortedResponses:
        async def create(self, **kwargs):
            return SimpleNamespace(id="response-1", status="incomplete",
                                   incomplete_details={"reason": "content_filter"},
                                   output_text="private-partial-answer", output=[])

    loop, calls, checkpoints, _ = make_loop(AbortedResponses())
    state = {}
    for _ in range(MAX_EVENTS):
        state = append_private_observation(
            state, {"kind": "model_draft", "content": "prior private data"})

    async def capped_observer(event):
        nonlocal state
        state = append_private_observation(state, event)

    loop.on_private_observation = capped_observer
    with pytest.raises(FinnResponsesError, match="^data_only_read_provider_incomplete_content_filter$"):
        asyncio.run(loop.run_data_only_read(message="Lees mijn plannen."))
    assert calls == checkpoints == []
    audit = state[PRIVATE_COACH_AUDIT_KEY]
    assert len(audit["events"]) == MAX_EVENTS
    assert audit["dropped_events"] == 1
    assert "provider_completion" not in json.dumps(audit["events"])
    assert "private-partial-answer" not in json.dumps(state)


def test_front_door_routes_only_local_read_before_legacy_subject_selection(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local_finn")
    monkeypatch.setenv("FINN_DATA_ONLY_READ_EXPERIMENT", "1")
    monkeypatch.setenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "7")
    front = object.__new__(FinnResponsesFrontDoor)
    front.model_led_coach = True
    front.user_id = 7
    seen = []

    async def data_only(self, **kwargs):
        seen.append(("data_only", kwargs["message"]))
        return "data-only-result"

    async def legacy(self, **kwargs):
        seen.append(("legacy", kwargs["message"]))
        return "legacy-result"

    front._run_data_only_read = MethodType(data_only, front)
    front._run = MethodType(legacy, front)
    question = "Wat is het budget van mijn bot? Lees alleen."
    result = asyncio.run(front.run(message=question, conversation_context={},
                                   previous_response=None, locale="nl",
                                   data_only_read_authorized=True))
    assert result == "data-only-result"
    assert seen == [("data_only", question)]
    action = "Koop nu 1 BTC."
    result = asyncio.run(front.run(message=action, conversation_context={},
                                   previous_response=None, locale="nl",
                                   data_only_read_authorized=True))
    assert result == "data-only-result"
    assert seen[-1] == ("data_only", action)


@pytest.mark.parametrize(
    ("app_env", "global_effort", "expected_effort", "private_observer"),
    [
        ("production", "none", "medium", False),
        ("local_finn", "none", "none", True),
        ("local_finn", "medium", "medium", True),
    ],
)
def test_data_only_read_loop_effort_is_bound_to_server_route(
    monkeypatch, app_env, global_effort, expected_effort, private_observer,
):
    from backend.services import finn_v2_responses_front_door as front_module

    monkeypatch.setenv("APP_ENV", app_env)
    monkeypatch.setenv("FINN_RESPONSES_REASONING_EFFORT", global_effort)
    monkeypatch.setenv("FINN_DATA_ONLY_READ_EXPERIMENT", "1")
    monkeypatch.setenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "7")
    monkeypatch.setenv("FINN_READ_COACH_CANARY_ENABLED", "1")
    monkeypatch.setenv("FINN_READ_COACH_CANARY_OWNER_IDS", "7")
    captured = {}

    class CapturedLoop:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        async def run_data_only_read(self, **kwargs):
            return SimpleNamespace(text="Eigen bron gelezen.", tool_trace=())

    monkeypatch.setattr(front_module, "FinnResponsesLoop", CapturedLoop)
    monkeypatch.setattr(
        "backend.services.finn_v2_private_observation.private_response_observer",
        lambda *args, **kwargs: object(),
    )
    front = object.__new__(FinnResponsesFrontDoor)
    front.client = object()
    front.reads = SimpleNamespace(session_factory=None)
    front.run_id = "run-7"
    front.user_id = 7
    result = asyncio.run(front._run_data_only_read(message="Lees mijn bot.", locale="nl"))
    assert result.response.text == "Eigen bron gelezen."
    assert captured["reasoning_effort"] == expected_effort
    assert (captured["on_private_observation"] is not None) is private_observer


def test_production_nonmember_cannot_construct_data_only_loop(monkeypatch):
    from backend.services import finn_v2_responses_front_door as front_module

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("FINN_READ_COACH_CANARY_ENABLED", "1")
    monkeypatch.setenv("FINN_READ_COACH_CANARY_OWNER_IDS", "7")
    monkeypatch.setenv("FINN_RESPONSES_REASONING_EFFORT", "none")
    constructed = []
    monkeypatch.setattr(front_module, "FinnResponsesLoop", lambda **kwargs: constructed.append(kwargs))
    front = object.__new__(FinnResponsesFrontDoor)
    front.model_led_coach = True
    front.user_id = 8
    with pytest.raises(FinnResponsesError, match="data_only_read_ineligible"):
        asyncio.run(front.run(message="Lees mijn bot.", conversation_context={},
                              data_only_read_authorized=True))
    assert constructed == []


def test_model_lookup_id_becomes_exact_owner_setup_selector_in_real_executor(monkeypatch):
    from backend.infrastructure.repositories.setup_repository import SetupRepository
    from backend.infrastructure.repositories.strategy_repository import StrategyRepository
    from backend.infrastructure.repositories.bot_repository import BotRepository
    from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService

    @asynccontextmanager
    async def session_factory():
        yield object()

    async def setup(self, setup_id, user_id):
        return {"id": setup_id} if user_id == 7 and setup_id == 9 else None

    async def strategy(self, strategy_id, user_id):
        return {"id": strategy_id, "setup_id": 9} if user_id == 7 and strategy_id == 12 else None

    async def bot(self, user_id, bot_id):
        return {"id": bot_id, "setup_id": 9} if user_id == 7 and bot_id == 92 else None

    selectors = []

    async def execute_tool(self, *, run_id, user_id, tool_name, selector,
                           verified_coach_read_pair, shared_state, timeout_seconds,
                           completed_owner_setup_read=None):
        assert completed_owner_setup_read is None
        selectors.append((run_id, user_id, tool_name, selector))
        return SimpleNamespace(
            success=True, result={"setups": [
                {"setup_id": 9, "linked_bots": [{"bot_id": 92}]},
                *([{"setup_id": 10, "linked_bots": [{"bot_id": 93}]}]
                  if not selector else []),
            ], "complete": True},
            as_of=None, availability="available", freshness_status="unknown",
            source="setups", asset=None, error_codes=(), selector=selector,
        )

    monkeypatch.setattr(SetupRepository, "get_setup_by_id", setup)
    monkeypatch.setattr(StrategyRepository, "get_raw_strategy_with_setup", strategy)
    monkeypatch.setattr(BotRepository, "get_bot_config", bot)
    monkeypatch.setattr(FinnV2ToolExecutionService, "execute_tool", execute_tool)
    real_read = FinnResponsesReadExecutor(session_factory=session_factory,
                                          user_id=7, run_id="run-7")
    lookup = DataOnlyOwnerLookup(read_executor=real_read,
                                 session_factory=session_factory, user_id=7)
    catalog = DataOnlyReadCatalog()
    for kind, resource_id in (("setup", 9), ("strategy", 12), ("bot", 92)):
        result = asyncio.run(lookup(catalog.validate("get_owner_resource_by_id", {
            "resource_kind": kind, "resource_id": resource_id,
        })))
        assert result["owner_lookup"]["requested_id"] == resource_id
        assert result["owner_lookup"]["owner_bound_setup_id"] == 9
        assert result["owner_lookup"]["selection_authority"] == "lookup_only"
        assert result["results"][0]["scope"] == "read_saved_setup_inventory"
        assert result["owner_candidate_inventory"]["results"][0]["data"]["setups"][1]["setup_id"] == 10
        assert "evidence_boundary" not in result["owner_candidate_inventory"]
    assert selectors == [
        item for _ in range(3) for item in (
            ("run-7", 7, "read_saved_setup_inventory", {"setup_ids": [9]}),
            ("run-7", 7, "read_saved_setup_inventory", {}),
        )
    ]
    before = len(selectors)
    missing = asyncio.run(lookup(catalog.validate("get_owner_resource_by_id", {
        "resource_kind": "bot", "resource_id": 999,
    })))
    assert missing["reason"] == "owner_resource_not_found"
    assert len(selectors) == before


def test_worker_routes_before_legacy_preflights_and_publishes_raw_answer(monkeypatch):
    from backend.services import finn_v2_run_service as service_module
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
    from backend.infrastructure.repositories.finn_v2_proposal_repository import FinnV2ProposalRepository

    monkeypatch.setenv("APP_ENV", "local_finn")
    monkeypatch.setenv("FINN_DATA_ONLY_READ_EXPERIMENT", "1")
    monkeypatch.setenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "7")
    requested = "En wat is zijn huidige basisinleg? Lees alleen."
    run = SimpleNamespace(message=requested, conversation_id="owner-chat",
                          status="planned")
    events = []

    @asynccontextmanager
    async def session_factory():
        class Session:
            async def commit(self):
                events.append("commit")
        yield Session()

    async def get_run(self, *, run_id, user_id):
        assert (run_id, user_id) == ("current-run", 7)
        return run

    async def get_context(self, *, conversation_id, user_id):
        assert (conversation_id, user_id) == ("owner-chat", 7)
        return {}

    async def transition(self, run_id, user_id, *, next_status, **kwargs):
        events.append(("transition", next_status))

    async def prepare(cls, *, run_id, user_id, selector_started, selection_ready):
        selector_started.set()
        selection_ready.set()
        events.append(("prepare", run_id, user_id))
        response = SimpleNamespace(response_id="raw-response", text="  Originele AI-tekst\n",
                                   answer_kind="data_only_read")
        return SimpleNamespace(response=response, previous_response=None, locale="nl"), requested

    async def publish(self, **kwargs):
        events.append(("publish", kwargs["answer"].text, kwargs["verifier_ran"],
                       kwargs["data_only_read"]))

    async def old_prepare(cls, **kwargs):
        pytest.fail("legacy preparation was entered before the local read")

    monkeypatch.setattr(service_module, "async_session_factory", session_factory)
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user", get_run)
    monkeypatch.setattr(FinnV2ConversationRepository, "get_context", get_context)
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_latest_for_conversation", AsyncMock(return_value=None))
    monkeypatch.setattr(FinnV2ProposalRepository, "list_open_for_conversation", AsyncMock(return_value=[]))
    monkeypatch.setattr(service_module.FinnV2RunService, "_is_visible_run", staticmethod(lambda row: True))
    monkeypatch.setattr(service_module.FinnV2RunService, "persist_transition", transition)
    monkeypatch.setattr(service_module.FinnV2RunService, "prepare_data_only_read_turn", classmethod(prepare))
    monkeypatch.setattr(service_module.FinnV2RunService, "prepare_responses_turn", classmethod(old_prepare))
    monkeypatch.setattr(service_module.FinnV2RunService, "complete_responses_read", publish)

    asyncio.run(service_module.FinnV2RunService.run_foundation_lifecycle_owned(
        run_id="current-run", user_id=7,
    ))
    assert ("prepare", "current-run", 7) in events
    assert ("publish", "  Originele AI-tekst\n", False, True) in events


@pytest.mark.parametrize("blocked_context,prior_state,open_rows", [
    ({"open_proposal_id": "proposal-1"}, {}, []),
    ({"pending_independent_strategy": {"setup_id": 9}}, {}, []),
    ({"accepted_independent_strategy": {"setup_id": 9}}, {}, []),
    ({}, {"guided_state": {"operation_id": "create_setup"}}, []),
    ({"responses_clarification": {"reason": "choice_required"}}, {}, []),
    ({}, {}, [object()]),
])
def test_designated_pending_lab_run_terminalizes_without_action_fallback(
    monkeypatch, blocked_context, prior_state, open_rows,
):
    from backend.services import finn_v2_run_service as service_module
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
    from backend.infrastructure.repositories.finn_v2_proposal_repository import FinnV2ProposalRepository

    monkeypatch.setenv("APP_ENV", "local_finn")
    monkeypatch.setenv("FINN_DATA_ONLY_READ_EXPERIMENT", "1")
    monkeypatch.setenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "7")
    run = SimpleNamespace(message="ja", conversation_id="owner-chat", status="planned")
    terminal = []

    @asynccontextmanager
    async def session_factory():
        class Session:
            async def commit(self): pass
        yield Session()

    async def get_run(self, *, run_id, user_id):
        return run

    async def get_context(self, *, conversation_id, user_id):
        return blocked_context

    async def prior(self, **kwargs):
        return SimpleNamespace(state_json=prior_state)

    async def transition(self, run_id, user_id, *, next_status, **kwargs):
        pass

    async def unavailable(self, *, run_id, user_id, error_code):
        terminal.append(error_code)

    async def forbidden(cls, **kwargs):
        pytest.fail("pending lab turn entered source or action preparation")

    monkeypatch.setattr(service_module, "async_session_factory", session_factory)
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user", get_run)
    monkeypatch.setattr(FinnV2ConversationRepository, "get_context", get_context)
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_latest_for_conversation", prior)
    monkeypatch.setattr(FinnV2ProposalRepository, "list_open_for_conversation", AsyncMock(return_value=open_rows))
    monkeypatch.setattr(service_module.FinnV2RunService, "_is_visible_run", staticmethod(lambda row: True))
    monkeypatch.setattr(service_module.FinnV2RunService, "persist_transition", transition)
    monkeypatch.setattr(service_module.FinnV2RunService, "terminalize_unavailable", unavailable)
    monkeypatch.setattr(service_module.FinnV2RunService, "prepare_data_only_read_turn", classmethod(forbidden))
    monkeypatch.setattr(service_module.FinnV2RunService, "prepare_responses_turn", classmethod(forbidden))
    asyncio.run(service_module.FinnV2RunService.run_foundation_lifecycle_owned(
        run_id="current-run", user_id=7,
    ))
    assert terminal == ["data_only_read_lab_scope_unavailable"]


@pytest.mark.parametrize("question", [
    "Wat staat voor mijn bot opgeslagen?",
    "Koop nu 1 BTC en vertel de koers.",
])
@pytest.mark.parametrize("route", ["local", "production_canary"])
def test_real_publisher_keeps_model_body_and_no_action_or_cursor(question, route, monkeypatch):
    from backend.services.finn_v2_run_service import FinnV2RunService
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer

    if route == "local":
        monkeypatch.setenv("APP_ENV", "local_finn")
        monkeypatch.setenv("FINN_DATA_ONLY_READ_EXPERIMENT", "1")
        monkeypatch.setenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "7")
    else:
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("FINN_READ_COACH_CANARY_ENABLED", "1")
        monkeypatch.setenv("FINN_READ_COACH_CANARY_OWNER_IDS", "7")

    run = SimpleNamespace(id="read-run", user_id=7, conversation_id="owner-chat",
                          trace_id="trace-7", status="planned",
                          message=question, client_context_json={})
    service = FinnV2RunService.__new__(FinnV2RunService)
    status_updates = []

    async def update_status(**kwargs):
        status_updates.append(kwargs)

    service.runs = SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=run),
                                   update_status=update_status)
    exchange = {"response_id": "raw-model", "answer": "  Precies deze AI-tekst\n",
                "answer_kind": "data_only_read", "tool_trace": [],
                "response_id_reusable": False}
    contract = SimpleNamespace(state_json={
        "responses_exchange": exchange,
        "read_route_admission": {
            "version": 1, "run_id": "read-run", "conversation_id": "owner-chat",
            "user_id": 7, "route_source": (
                "local_data_only_read" if route == "local"
                else "production_qa_read_canary"),
        },
    })
    recorded = []

    async def record_subject(**kwargs):
        recorded.append(kwargs)

    service.runtime_contracts = SimpleNamespace(
        get_for_run=AsyncMock(return_value=contract),
        record_verified_setup_subject=record_subject,
        materialize_terminal=AsyncMock(return_value=SimpleNamespace(terminal_projection_json={})),
    )
    service.traces = SimpleNamespace(append_event=AsyncMock())
    service.conversations = SimpleNamespace(set_responses_cursor=AsyncMock())
    service._trace_payload = lambda *_a, **_k: {}
    service._commit_session_if_possible = AsyncMock()
    answer = FinnResponsesVerifiedAnswer("completed", "  Precies deze AI-tekst\n", None, ())
    asyncio.run(service.complete_responses_read(
        run_id="read-run", user_id=7, response_id="raw-model", answer=answer,
        data_only_read=True, model_only_experiment=True, verifier_ran=False,
        reasoning_source="local_data_only_read",
    ))
    projection = status_updates[0]["response_json"]
    assert projection["content"] == answer.text
    assert projection["verifier_status"] == "not_run"
    assert projection["mode"] == "READ"
    assert projection["evidence"] == []
    assert projection["proposal_id"] is None
    assert "provider_response_id" not in projection["reasoning_provenance"]
    assert projection["reasoning_provenance"]["reasoning_source"] == (
        "local_data_only_read" if route == "local" else "production_qa_read_canary")
    assert projection["reasoning_provenance"].get("local_model_only_experiment") is None
    assert projection["reasoning_provenance"].get("read_coach_qa_canary") is (
        True if route == "production_canary" else None)
    assert recorded[0]["subject"] is None
    service.conversations.set_responses_cursor.assert_not_awaited()
    contract.state_json.pop("read_route_admission")
    with pytest.raises(RuntimeContractConflictError, match="data_only_read_admission_missing"):
        asyncio.run(service.complete_responses_read(
            run_id="read-run", user_id=7, response_id="raw-model", answer=answer,
            data_only_read=True, model_only_experiment=True, verifier_ran=False,
        ))


def test_persisted_owner_history_is_context_only_before_fresh_read(monkeypatch):
    from backend.services import finn_v2_run_service as service_module
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
    from backend.infrastructure.repositories.finn_v2_proposal_repository import FinnV2ProposalRepository
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
    from backend.services.finn_v2_responses_loop import FinnResponsesResult

    monkeypatch.setenv("APP_ENV", "local_finn")
    monkeypatch.setenv("FINN_DATA_ONLY_READ_EXPERIMENT", "1")
    monkeypatch.setenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "7")
    now = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)
    current = SimpleNamespace(id="r4", status="planned", conversation_id="chat-7",
                              message="En diezelfde bot?", created_at=now,
                              workspace_hints_json={"page": "/bot", "bot_id": 304,
                                                    "setup_id": 1, "strategy_id": 1,
                                                    "symbol": "BTC", "quote_currency": "EUR",
                                                    "session_id": "not-model-visible"},
                              client_context_json={})
    prior = [SimpleNamespace(id=f"r{index}", conversation_id="chat-7",
                             message=f"Vraag {index}",
                             created_at=now.replace(hour=8 + index))
             for index in (1, 2, 3)]
    runs = {row.id: row for row in [current, *prior]}
    contracts = {f"r{index}": SimpleNamespace(run_id=f"r{index}", state_json={
        "terminal_status": "completed",
        "terminal_response": {"content": f"Bot 92, antwoord {index}"},
        "verified_setup_subject": {"bot_id": 92, "base_amount": 999},
    }) for index in (1, 2, 3)}

    @asynccontextmanager
    async def session_factory():
        class Session:
            async def commit(self): pass
        yield Session()

    async def get_run(self, *, run_id, user_id):
        assert user_id == 7
        return runs.get(run_id)

    async def get_context(self, *, conversation_id, user_id):
        return {}

    async def preceding(self, *, conversation_id, user_id, before_created_at, before_run_id):
        matches = [row for row in prior if (row.created_at, row.id)
                   < (before_created_at, before_run_id)]
        return contracts[max(matches, key=lambda row: (row.created_at, row.id)).id] if matches else None

    captured = []

    # Exercise the real constructor contract; only the provider-facing run
    # is replaced, so an unsupported factory keyword cannot be hidden.
    class Front(FinnResponsesFrontDoor):
        async def run(self, **kwargs):
            assert admission.await_count == 1
            captured.append(kwargs)
            return FinnResponsesFrontDoorResult(
                FinnResponsesResult("Fresh answer", "model-4", (),
                                    answer_kind="data_only_read", response_id_reusable=False),
                None, kwargs["previous_response"], locale="nl",
            )

    monkeypatch.setattr(service_module, "async_session_factory", session_factory)
    monkeypatch.setattr(service_module, "FinnResponsesFrontDoor", Front)
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user", get_run)
    monkeypatch.setattr(FinnV2ConversationRepository, "get_context", get_context)
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_preceding_read_turn", preceding)
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_latest_for_conversation", AsyncMock(return_value=None))
    monkeypatch.setattr(FinnV2ProposalRepository, "list_open_for_conversation", AsyncMock(return_value=[]))
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "record_phase_timestamp", AsyncMock())
    admission = AsyncMock()
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "record_read_route_admission", admission)
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "record_responses_exchange", AsyncMock())
    started, ready = asyncio.Event(), asyncio.Event()
    result, message = asyncio.run(service_module.FinnV2RunService.prepare_data_only_read_turn(
        run_id="r4", user_id=7, selector_started=started, selection_ready=ready,
    ))
    assert started.is_set() and ready.is_set()
    assert message == current.message and result.response.text == "Fresh answer"
    assert captured[0]["message"] == current.message
    assert captured[0]["data_only_read_authorized"] is True
    admission.assert_awaited_once_with(
        run_id="r4", user_id=7, conversation_id="chat-7",
        route_source="local_data_only_read",
    )
    assert captured[0]["verified_asset"] is None
    assert captured[0]["workspace_context"]["viewed_resource_ids"] == {
        "bot_id": 304, "setup_id": 1, "strategy_id": 1}
    assert "session_id" not in str(captured[0]["workspace_context"])
    assert captured[0]["prior_visible_turns"] == (
        {"role": "user", "text": "Vraag 1"},
        {"role": "assistant", "text": "Bot 92, antwoord 1"},
        {"role": "user", "text": "Vraag 2"},
        {"role": "assistant", "text": "Bot 92, antwoord 2"},
        {"role": "user", "text": "Vraag 3"},
        {"role": "assistant", "text": "Bot 92, antwoord 3"},
    )
    assert "verified_setup_subject" not in captured[0]["previous_response"]
