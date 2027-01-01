"""Owner-bound capture of public portfolio metadata and pre-model terminal routes."""

import asyncio
import hashlib
import json
from copy import deepcopy
from types import SimpleNamespace

import pytest

from backend.schemas.finn_v2_evidence_schema import PortfolioBotData, PortfolioBrokerAccountData, PortfolioData
from backend.domain.finn_v2_runtime_contract import terminal_projection
from backend.services.finn_v2_json_safety import to_json_safe
from backend.services.finn_live_diagnostic_sdk import DiagnosticCallBuffer, _safe_json, capture_calls, instrument_client
from backend.services.finn_live_diagnostic_worker import _server_authored_no_model, flush_buffer


def _portfolio_output(generation=None):
    account = PortfolioBrokerAccountData(
        broker_connection_id=9, broker_credential_version=generation,
        broker_name="synthetic", broker_region="eu", broker_account_scope="spot",
        display_label="Own paper fixture", status="incomplete",
    )
    data = to_json_safe(PortfolioData(
        bots=[PortfolioBotData(broker_connection_id=9, broker_credential_version=generation)],
        broker_accounts=[account], environment="live",
    ))
    return {"status": "completed", "tool": "get_saved_bots", "results": [
        {"scope": "read_portfolio", "status": "completed", "data": data},
    ]}


def _sdk_input_event(encoded):
    return {"kind": "sdk_request", "request": {"input": [
        {"type": "function_call_output", "output": encoded},
    ]}}


@pytest.mark.parametrize("tool", ["get_personal_coaching_context", "get_portfolio_and_exposure", "get_saved_bots"])
@pytest.mark.parametrize("generation", [None, 7])
def test_public_portfolio_generation_survives_second_sdk_round_and_server_trace(tool, generation):
    output = _portfolio_output(generation)
    output["tool"] = tool
    original = json.dumps(output, ensure_ascii=False, separators=(",", ":"))
    response = SimpleNamespace(id="provider-response", status="completed", output=(),
                               output_text="visible", incomplete_details=None)
    class Responses:
        def __init__(self):
            self.kwargs = []
        async def create(self, **kwargs):
            self.kwargs.append(kwargs)
            return response
    class Client:
        def __init__(self):
            self.responses = Responses()
        def with_options(self, **_kwargs):
            return self
    raw = Client()
    wrapped = instrument_client(raw, asynchronous=True)
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    first = {"model": "synthetic", "input": "question"}
    second_input = [{"type": "function_call_output", "call_id": "c", "output": original}]
    second = {"model": "synthetic", "input": second_input}
    async def perform():
        with capture_calls(buffer):
            await wrapped.responses.create(**first)
            await wrapped.responses.create(**second)
    asyncio.run(perform())
    assert buffer.incomplete is None
    assert buffer.call_count == 2
    assert len(buffer.events) == 4
    assert raw.responses.kwargs == [first, second]
    assert raw.responses.kwargs[1]["input"] is second_input
    assert buffer.events[2]["request"]["input"][0]["output"] == original

    trace = {"kind": "server_result", "responses_exchange": {"tool_trace": [
        {"name": tool, "result": output},
    ]}}
    captured = _safe_json(trace)
    assert captured == trace
    assert captured is not trace


@pytest.mark.parametrize("mutate", [
    lambda output: output["results"][0]["data"]["bots"][0].update(broker_credential_version=False),
    lambda output: output["results"][0]["data"]["bots"][0].update(broker_credential_version=-1),
    lambda output: output["results"][0]["data"]["bots"][0].update(broker_credential_version=2**31),
    lambda output: output["results"][0]["data"]["bots"][0].update(credential_version=1),
    lambda output: output["results"][0]["data"].update(broker_credential_version=1),
    lambda output: output["results"][0]["data"]["bots"][0].update(access_token="synthetic-private"),
])
def test_public_generation_never_allows_wrong_type_path_or_private_sibling(mutate):
    output = _portfolio_output(1)
    mutate(output)
    encoded = json.dumps(output)
    with pytest.raises(ValueError):
        _safe_json(_sdk_input_event(encoded))
    with pytest.raises(ValueError):
        _safe_json({"kind": "server_result", "responses_exchange": {"tool_trace": [
            {"result": output},
        ]}})


@pytest.mark.parametrize("encoded", [
    '{"results":[{"scope":"read_portfolio","data":{"bots":[{"broker_credential_version":1,"broker_credential_version":2}]}}]}',
    '{"results":[{"scope":"read_portfolio","data":{"bots":[{"broker_credential_version":1,"secret":"x"}]}}]}',
    '{"results":[{"scope":"read_portfolio","data":{"bots":[{"broker_credential_version":1,"label":"\\\"access_token\\\": \\\"x\\\""}]}}]}',
    '{"results":[{"scope":"read_portfolio","data":{"bots":[{"broker_credential_version":1}]}]',
])
def test_public_generation_json_string_fails_closed_on_duplicate_secret_and_malformed(encoded):
    with pytest.raises(ValueError):
        _safe_json(_sdk_input_event(encoded))


def test_public_generation_decoded_scalar_cannot_hide_known_secret(monkeypatch):
    sentinel = "synthetic-private-sentinel-12345"
    monkeypatch.setenv("SECRET_KEY", sentinel)
    output = _portfolio_output(1)
    output["results"][0]["data"]["bots"][0]["name"] = sentinel
    encoded = json.dumps(output).replace(sentinel, "\\u0073" + sentinel[1:])
    assert sentinel not in encoded
    with pytest.raises(ValueError, match="diagnostic_credential_excluded"):
        _safe_json(_sdk_input_event(encoded))
    monkeypatch.delenv("SECRET_KEY")
    with pytest.raises(ValueError, match="diagnostic_credential_excluded"):
        _safe_json(_sdk_input_event(encoded), forbidden_values=(sentinel,))


def test_public_generation_is_not_allowed_in_unrelated_structured_event():
    encoded = json.dumps(_portfolio_output(1))
    with pytest.raises(ValueError):
        _safe_json({"kind": "server_result", "input": [
            {"type": "function_call_output", "output": encoded},
        ]})


def _witness(buffer, answer="synthetic server answer"):
    return {"kind": "server_branch_witness", "stage": "pre_model_terminal",
            "rule": "unsupported_execution", "owner_user_id": buffer.owner_id,
            "conversation_id": buffer.conversation_id, "run_id": buffer.run_id,
            "decision_order": 1,
            "evaluated_predicates": {
                "action_polarity_execute": True, "imperative_operation_absent": True,
                "explicit_create_request_absent": True,
                "mixed_review_capability_read_absent": True,
            },
            "response_id": f"unsupported-execution-{buffer.run_id}",
            "answer_kind": "unsupported_execution",
            "answer_sha256": hashlib.sha256(answer.encode()).hexdigest()}


def _projection(buffer, answer="synthetic server answer"):
    return {"kind": "server_result", "responses_exchange": {
        "answer": answer, "response_id": f"unsupported-execution-{buffer.run_id}",
        "answer_kind": "unsupported_execution", "tool_trace": [],
        "run_id": buffer.run_id, "conversation_id": buffer.conversation_id,
        "uses_previous_response": False, "response_id_reusable": False,
        "supersedes_response_id": None},
        "terminal": {"run_status": "completed", "response_json": {"content": answer},
                     "projection": terminal_projection(
                         {"identity": {"run_id": buffer.run_id,
                                       "conversation_id": buffer.conversation_id}},
                         status="completed", mode="READ", response={"content": answer})}}


def test_exact_premodel_witness_matches_only_owner_joined_terminal():
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    buffer.decision_events = [_witness(buffer)]
    projection = _projection(buffer)
    assert _server_authored_no_model(buffer, projection)
    missing = deepcopy(buffer)
    missing.decision_events.clear()
    assert not _server_authored_no_model(missing, projection)
    for changed in ("owner_user_id", "conversation_id", "run_id", "response_id",
                    "answer_kind", "answer_sha256", "decision_order"):
        wrong = deepcopy(buffer)
        wrong.decision_events[0][changed] = "wrong"
        assert not _server_authored_no_model(wrong, projection)
    wrong = deepcopy(buffer)
    wrong.decision_events.append(deepcopy(wrong.decision_events[0]))
    assert not _server_authored_no_model(wrong, projection)
    wrong = deepcopy(buffer)
    wrong.call_count = 1
    assert not _server_authored_no_model(wrong, projection)
    wrong = deepcopy(buffer)
    wrong.events.append({"kind": "sdk_failure"})
    assert not _server_authored_no_model(wrong, projection)
    wrong = deepcopy(projection)
    wrong["terminal"]["run_status"] = "failed"
    assert not _server_authored_no_model(buffer, wrong)
    wrong = deepcopy(projection)
    wrong["terminal"]["response_json"]["content"] = "other"
    assert not _server_authored_no_model(buffer, wrong)
    wrong = deepcopy(projection)
    wrong["responses_exchange"]["response_id"] = "other"
    assert not _server_authored_no_model(buffer, wrong)
    for changed in ({"tool_trace": [{"name": "unrelated"}]},
                    {"tool_trace": None}, {"uses_previous_response": True},
                    {"response_id_reusable": True}, {"run_id": "other"},
                    {"conversation_id": "other"},
                    {"supersedes_response_id": "previous"}):
        wrong = deepcopy(projection)
        wrong["responses_exchange"].update(changed)
        assert not _server_authored_no_model(buffer, wrong)


@pytest.mark.parametrize("valid,store_failure", [(True, False), (False, False), (True, True)])
def test_flush_joins_server_result_and_only_completes_exact_no_model_witness(monkeypatch, valid, store_failure):
    from backend.infrastructure import database
    from backend.services import finn_live_diagnostic_store as store
    from backend.services import finn_v2_run_service as run_service
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    buffer.decision_events = [_witness(buffer)]
    if not valid:
        buffer.decision_events[0]["answer_sha256"] = "0" * 64
    answer = "synthetic server answer"
    projection = _projection(buffer, answer)
    contract = SimpleNamespace(user_id=7, conversation_id="conv", state_json={
        "responses_exchange": projection["responses_exchange"],
    }, terminal_projection_json=projection["terminal"]["projection"])
    run = SimpleNamespace(status="completed", interaction_mode="READ",
                          response_json=projection["terminal"]["response_json"],
                          conversation_id="conv")
    class Session:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_args):
            return None
    class Service:
        def __init__(self, _session):
            self.runs = SimpleNamespace(get_by_id_for_user=self.get_run)
            self.runtime_contracts = SimpleNamespace(get_for_run=self.get_contract)
        async def get_run(self, **_kwargs):
            return run
        async def get_contract(self, **_kwargs):
            return contract
    monkeypatch.setattr(database, "async_session_factory", Session)
    monkeypatch.setattr(run_service, "FinnV2RunService", Service)
    events = []
    async def append(event, **_kwargs):
        events.append(event)
        return not (store_failure and event["kind"] == "source_moment_decisions")
    async def finalize(**kwargs):
        events.append({"kind": "finalize", "complete": kwargs["complete"]})
    monkeypatch.setattr(store, "append_event", append)
    monkeypatch.setattr(store, "finalize_run", finalize)
    asyncio.run(flush_buffer(buffer, lifecycle_done=True))
    assert any(event["kind"] == "server_result" for event in events)
    summary = next(event for event in events if event["kind"] == "capture_summary")
    completed = valid and not store_failure
    assert summary["status"] == ("complete" if completed else "incomplete")
    assert summary["measurement_route"] == ("server_authored_no_model" if completed else None)
    assert events[-1] == {"kind": "finalize", "complete": completed}


def test_incomplete_sdk_capture_can_store_owner_projection_but_never_complete(monkeypatch):
    from backend.infrastructure import database
    from backend.services import finn_live_diagnostic_store as store
    from backend.services import finn_v2_run_service as run_service
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    buffer.call_count = 2
    buffer.mark_incomplete("sdk_request", "private_value_denied")
    projection = _projection(buffer)
    contract = SimpleNamespace(user_id=7, conversation_id="conv", state_json={
        "responses_exchange": projection["responses_exchange"],
    }, terminal_projection_json=projection["terminal"]["projection"])
    run = SimpleNamespace(status="completed", interaction_mode="READ",
                          response_json=projection["terminal"]["response_json"],
                          conversation_id="conv")
    class Session:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_args):
            return None
    class Service:
        def __init__(self, _session):
            self.runs = SimpleNamespace(get_by_id_for_user=self.get_run)
            self.runtime_contracts = SimpleNamespace(get_for_run=self.get_contract)
        async def get_run(self, **_kwargs):
            return run
        async def get_contract(self, **_kwargs):
            return contract
    monkeypatch.setattr(database, "async_session_factory", Session)
    monkeypatch.setattr(run_service, "FinnV2RunService", Service)
    events = []
    async def append(event, **_kwargs):
        events.append(event)
        return True
    async def finalize(**kwargs):
        assert kwargs["complete"] is False
    monkeypatch.setattr(store, "append_event", append)
    monkeypatch.setattr(store, "finalize_run", finalize)
    asyncio.run(flush_buffer(buffer, lifecycle_done=True))
    assert [event["kind"] for event in events] == ["server_result", "capture_summary"]
    assert events[-1]["reason"] == "capture_incomplete"
    assert events[-1]["capture_failure_stage"] == "sdk_request"
    assert events[-1]["capture_failure_class"] == "private_value_denied"
    assert events[-1]["server_result_status"] == "stored"


def test_synthetic_decision_history_second_round_is_captured_without_sdk_mutation():
    from backend.schemas.finn_v2_evidence_schema import ReviewHistoryData, LatestReportData
    result = {"status": "completed", "results": [
        {"scope": "read_review_history", "status": "completed", "data": to_json_safe(
            ReviewHistoryData(latest_bot_decisions=[{
                "decision_id": 9, "decision_clock": {"recorded_date": "2026-12-27",
                    "recorded_time": "22:45:18", "source_zone": "unknown",
                    "zone_verified": False, "instant": None},
                "action": "hold", "reason": "market_price_stale",
                "reasons": ["market_price_stale", "no_current_quote"],
                "scores": {"technical": {"rsi": 40}, "market": None},
            }]))},
        {"scope": "read_latest_report", "status": "completed", "data": to_json_safe(
            LatestReportData(report_type="daily_reports", score_source_snapshot={
                "report_v2": {"sections": {"automation": "Earlier saved assessment."},
                    "automation": {"bots": [{
                    "decision_in_saved_report": {"reason": "older hold", "clock": {
                        "source_zone": "unknown", "zone_verified": False, "instant": None}},
                }]}}, "assets": [{"symbol": "AAPL", "market_snapshot": {
                    "source_clock": {"recorded_date": "2026-12-27", "source_zone": "unknown",
                                     "instant": None}},
                    "verified_indicator_evidence": {"technical": {"rsi": {
                        "value": 40, "source_status": "fresh"}}}}]}))},
    ]}
    encoded = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
    response = SimpleNamespace(id="provider-response", status="completed", output=(),
                               output_text="visible", incomplete_details=None)
    class Responses:
        def __init__(self):
            self.kwargs = []
        async def create(self, **kwargs):
            self.kwargs.append(kwargs)
            return response
    raw = SimpleNamespace(responses=Responses())
    wrapped = instrument_client(raw, asynchronous=True)
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    first = {"model": "synthetic", "input": "question"}
    second_input = [{"type": "function_call_output", "call_id": "c", "output": encoded}]
    second = {"model": "synthetic", "input": second_input}
    async def perform():
        with capture_calls(buffer):
            assert await wrapped.responses.create(**first) is response
            assert await wrapped.responses.create(**second) is response
    asyncio.run(perform())
    assert raw.responses.kwargs == [first, second]
    assert raw.responses.kwargs[1]["input"] is second_input
    assert len(buffer.events) == 4 and buffer.incomplete is None
    assert buffer.events[2]["request"]["input"][0]["output"] == encoded


@pytest.mark.parametrize("second,expected", [
    ({"type": "function_call_output", "call_id": "c", "output": '{"authorization":"synthetic-private"}'},
     "private_value_denied"),
    ({"type": "function_call_output", "call_id": "c", "output": '{"safe":"' + "x" * (512 * 1024) + '"}'},
     "event_byte_budget"),
])
def test_second_round_failure_is_typed_without_value_or_path(second, expected):
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    response = SimpleNamespace(id="r1", status="completed", output=(),
                               output_text="visible", incomplete_details=None)
    class Responses:
        def __init__(self):
            self.kwargs = []
        async def create(self, **kwargs):
            self.kwargs.append(kwargs)
            return response
    raw = SimpleNamespace(responses=Responses())
    wrapped = instrument_client(raw, asynchronous=True)
    first = {"model": "synthetic", "input": "question"}
    second_kwargs = {"model": "synthetic", "input": [second]}
    async def perform():
        with capture_calls(buffer):
            assert await wrapped.responses.create(**first) is response
            assert await wrapped.responses.create(**second_kwargs) is response
    asyncio.run(perform())
    assert raw.responses.kwargs == [first, second_kwargs]
    assert raw.responses.kwargs[1]["input"][0] is second
    assert buffer.call_count == 2 and len(buffer.events) == 2
    assert buffer.incomplete == "capture_incomplete"
    assert buffer.incomplete_stage == "sdk_request"
    assert buffer.incomplete_class == expected
    assert "synthetic-private" not in repr((buffer.incomplete_stage, buffer.incomplete_class))


def test_full_bounded_report_shape_survives_without_count_only_node_denial():
    def report_output(indicators_per_asset):
        assets = [{"symbol": f"ASSET{index}",
                   "configured_indicators": {"technical": [
                       f"indicator{number}" for number in range(indicators_per_asset)]},
                   "verified_indicator_evidence": {"technical": {
                       f"indicator{number}": {"value": 40, "source_status": "fresh",
                           "source_clock": {"recorded_date": "2026-12-27",
                                            "source_zone": "unknown", "instant": None}}
                       for number in range(indicators_per_asset)}},
                   "market_snapshot": {"source_clock": {"recorded_date": "2026-12-27",
                                                        "source_zone": "unknown", "instant": None}}}
                  for index in range(30)]
        return json.dumps({"results": [{"scope": "read_latest_report", "status": "completed",
            "data": {"score_source_snapshot": {"assets": assets,
                "report_v2": {"automation": {"bots": []}}}}}]}, separators=(",", ":"))

    for count in (40, 60):
        encoded = report_output(count)
        assert len(encoded.encode("utf-8")) < 512 * 1024
        buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
        buffer.request({"model": "synthetic", "input": "question"})
        buffer.response(1, SimpleNamespace(id="r1", status="completed", output=(),
                                           output_text="tool", incomplete_details=None))
        buffer.request({"model": "synthetic", "input": [{
            "type": "function_call_output", "call_id": "c", "output": encoded}]})
        assert buffer.incomplete_class is None
        assert len(buffer.events) == 3


@pytest.mark.parametrize("generation", [None, 7])
@pytest.mark.parametrize("environment", ["paper", "live"])
def test_saved_report_portfolio_generation_survives_actual_report_adapter_and_second_round(generation, environment):
    from backend.services.finn_v2_tool_adapters.report_tool_adapter import ReportToolAdapter
    portfolio = to_json_safe(PortfolioData(
        environment="paper", bots=[PortfolioBotData(broker_credential_version=generation)],
    ))
    selected = portfolio if environment == "paper" else _portfolio_output(generation)["results"][0]["data"]
    row = {"id": 4, "status": "completed", "score_source_snapshot": {
        "assets": [{"symbol": "AAPL"}], "report_v2": {
            "version": 2, "environment": environment,
            "portfolio": {environment: selected},
        },
    }}
    adapter = ReportToolAdapter(None)
    async def latest(_owner, _table):
        return row
    adapter.repository = SimpleNamespace(get_latest_report=latest)
    report = asyncio.run(adapter.execute(user_id=7, asset="AAPL", selector={}))
    output = {"status": "completed", "results": [{
        "scope": "read_latest_report", "status": "completed",
        "data": to_json_safe(report["data"]),
    }]}
    encoded = json.dumps(output, separators=(",", ":"))
    assert _safe_json(_sdk_input_event(encoded))["request"]["input"][0]["output"] == encoded
    assert _safe_json({"kind": "server_result", "responses_exchange": {"tool_trace": [
        {"result": output},
    ]}})["responses_exchange"]["tool_trace"][0]["result"] == output
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    buffer.request({"model": "synthetic", "input": "question"})
    buffer.response(1, SimpleNamespace(id="r1", status="completed", output=(),
                                       output_text="tool", incomplete_details=None))
    second_input = [{"type": "function_call_output", "call_id": "c", "output": encoded}]
    buffer.request({"model": "synthetic", "input": second_input})
    assert buffer.incomplete is None and len(buffer.events) == 3
    assert buffer.events[2]["request"]["input"][0]["output"] == encoded


def test_saved_report_public_generation_fails_closed_outside_typed_paths():
    output = {"results": [{"scope": "read_latest_report", "data": {
        "report_type": "daily_reports", "score_source_snapshot": {"report_v2": {
            "version": 2, "environment": "paper",
            "portfolio": {"paper": {"environment": "paper", "bots": [
                {"broker_credential_version": 1},
            ]}},
        }},
    }}]}
    def rejected(candidate):
        with pytest.raises(ValueError):
            _safe_json(_sdk_input_event(json.dumps(candidate)))
        with pytest.raises(ValueError):
            _safe_json({"kind": "server_result", "responses_exchange": {"tool_trace": [
                {"result": candidate},
            ]}})
    wrong_scope = deepcopy(output)
    wrong_scope["results"][0]["scope"] = "read_review_history"
    rejected(wrong_scope)
    wrong_report = deepcopy(output)
    wrong_report["results"][0]["data"]["report_type"] = "technical_reports"
    rejected(wrong_report)
    wrong_version = deepcopy(output)
    wrong_version["results"][0]["data"]["score_source_snapshot"]["report_v2"]["version"] = 1
    rejected(wrong_version)
    wrong_outer_environment = deepcopy(output)
    wrong_outer_environment["results"][0]["data"]["score_source_snapshot"]["report_v2"]["environment"] = "live"
    rejected(wrong_outer_environment)
    wrong_environment = deepcopy(output)
    wrong_environment["results"][0]["data"]["score_source_snapshot"]["report_v2"]["portfolio"]["paper"]["environment"] = "live"
    rejected(wrong_environment)
    wrong_path = deepcopy(output)
    snapshot = wrong_path["results"][0]["data"]["score_source_snapshot"]
    snapshot["report_v2"]["automation"] = snapshot["report_v2"].pop("portfolio")
    rejected(wrong_path)
    for bad in (True, 0, -1, "1", 2**31):
        wrong_type = deepcopy(output)
        wrong_type["results"][0]["data"]["score_source_snapshot"]["report_v2"]["portfolio"]["paper"]["bots"][0]["broker_credential_version"] = bad
        rejected(wrong_type)
    private = deepcopy(output)
    private["results"][0]["data"]["score_source_snapshot"]["report_v2"]["portfolio"]["paper"]["bots"][0]["api_key"] = "synthetic-private"
    rejected(private)
    encoded = json.dumps(output).replace('"broker_credential_version": 1',
        '"broker_credential_version": 1, "broker_credential_version": 2')
    with pytest.raises(ValueError, match="diagnostic_duplicate_json_key"):
        _safe_json(_sdk_input_event(encoded))


def test_complete_second_round_and_owner_projection_share_public_dto_boundary(monkeypatch):
    from backend.infrastructure import database
    from backend.services import finn_live_diagnostic_store as store
    from backend.services import finn_v2_run_service as run_service
    output = _portfolio_output(None)
    encoded = json.dumps(output, separators=(",", ":"))
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    buffer.request({"model": "synthetic", "input": "question"})
    buffer.response(1, SimpleNamespace(id="r1", status="completed", output=(),
                                       output_text="tool", incomplete_details=None))
    buffer.request({"model": "synthetic", "input": [{
        "type": "function_call_output", "call_id": "c", "output": encoded,
    }]})
    buffer.response(2, SimpleNamespace(id="r2", status="completed", output=(),
                                       output_text="answer", incomplete_details=None))
    assert buffer.incomplete is None
    contract = SimpleNamespace(user_id=7, conversation_id="conv", state_json={
        "responses_exchange": {"answer": "answer", "response_id": "r2",
                               "answer_kind": "free_text", "tool_trace": [
                                   {"name": "get_saved_bots", "result": output},
                               ]},
    }, terminal_projection_json={"status": "completed", "response": {"content": "answer"}})
    run = SimpleNamespace(status="completed", interaction_mode="READ",
                          response_json={"content": "answer"}, conversation_id="conv")
    class Session:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_args):
            return None
    class Service:
        def __init__(self, _session):
            self.runs = SimpleNamespace(get_by_id_for_user=self.get_run)
            self.runtime_contracts = SimpleNamespace(get_for_run=self.get_contract)
        async def get_run(self, **_kwargs):
            return run
        async def get_contract(self, **_kwargs):
            return contract
    monkeypatch.setattr(database, "async_session_factory", Session)
    monkeypatch.setattr(run_service, "FinnV2RunService", Service)
    events = []
    async def append(event, **_kwargs):
        events.append(_safe_json(event))  # Same privacy boundary as encrypt_event.
        return True
    async def finalize(**kwargs):
        assert kwargs["complete"] is True
    monkeypatch.setattr(store, "append_event", append)
    monkeypatch.setattr(store, "finalize_run", finalize)
    asyncio.run(flush_buffer(buffer, lifecycle_done=True))
    assert [event["kind"] for event in events] == [
        "sdk_request", "sdk_response", "sdk_request", "sdk_response",
        "server_result", "capture_summary",
    ]
    assert events[-1]["status"] == "complete"



def test_joined_read_is_observed_before_projection_without_allowing_free_form_secrets():
    from backend.services import finn_live_diagnostic_sdk as sdk
    record = _portfolio_output(7)
    buffer = sdk.DiagnosticCallBuffer(1, "conversation", "run", "lease")
    with sdk.capture_calls(buffer):
        sdk.record_read(call_id="call", tool=record["tool"], result=record)
        assert not buffer.incomplete and buffer.events[0]["result"] == record
        record["other"] = {"broker_credential_version": 1}
        sdk.record_read(call_id="other", tool=record["tool"], result=record)
        assert buffer.incomplete and len(buffer.events) == 1
