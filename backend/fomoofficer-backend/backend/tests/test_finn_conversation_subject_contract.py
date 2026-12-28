"""Owner-bound conversational subject and visible-context regressions."""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_verified_setup_reference import (
    verified_owner_graph_subject, verified_selected_setup, references_selected_setup,
)
from backend.services.finn_v2_run_service import _owner_visible_turns
from backend.services.finn_v2_run_service import FinnV2RunService, _trusted_cursor_previous_response
from backend.services.finn_v2_responses_loop import FinnResponsesLoop
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer


def graph_trace(*, setup_id=11, strategy_id=21, bot_id=31, pair="AAPL/USD",
                market_id=None, live=False, owner=7, marker=True):
    base, quote = pair.split("/")
    rows = [
        {"scope": "read_active_setup", "status": "completed", "data": {
            "setup_id": setup_id, "name": "Synthetic Swing", "symbol": base,
            "pair": pair, "quote_currency": quote, "market_id": market_id,
            "min_investment": 400,
        }},
        {"scope": "read_linked_strategy", "status": "completed", "data": {
            "strategy_id": strategy_id, "setup_id": setup_id, "pair": pair,
            "market_id": market_id, "base_amount": 400,
        }},
        {"scope": "read_linked_bot", "status": "completed", "data": {
            "bot_id": bot_id, "setup_id": setup_id, "strategy_id": strategy_id,
            "pair": pair, "market_id": market_id, "is_live": live,
        }},
    ]
    result = {"results": rows}
    if marker:
        result["verified_current_bot_plan"] = {"owner_user_id": owner, "bot_id": bot_id}
    return ({"name": "get_decision_history" if marker else "get_active_plan_and_strategy",
             "status": "completed", "result": result},)


def subject(trace, prior=None):
    return verified_owner_graph_subject(trace, owner_id=7,
        conversation_id="synthetic-chat", source_run_id="run-1",
        prior_subject=prior)


def test_current_graph_subject_survives_generic_clarification_without_answer_prose():
    first = subject(graph_trace())
    assert first and first["subject_kind"] == "paper_bot"
    assert first["selection_scope"] == "single"
    assert first["resolution_origin"] == "fresh_owner_graph"
    assert first["pair"] == "AAPL/USD" and first["market_id"] is None
    assert first["setup_id"] == 11 and first["strategy_id"] == 21
    reread = subject(graph_trace(marker=False), prior=first)
    assert reread and reread["bot_id"] == 31
    assert reread["resolution_origin"] == "prior_revalidated"
    previous = {"terminal_status": "clarification_required", "run_id": "run-1",
                "conversation_id": "synthetic-chat", "owner_user_id": 7,
                "answer": "Welke uitvoering wil je controleren?",
                "verified_setup_subject": reread}
    assert verified_selected_setup(previous) == (11, "Synthetic Swing")
    assert references_selected_setup(
        "Wat is de huidige basisinleg van mijn strategie? Lees alleen.", "AAPL")


@pytest.mark.parametrize("change", [
    "owner", "conversation", "run", "bot", "setup", "strategy", "pair", "market", "mode", "deleted",
])
def test_subject_rejects_foreign_stale_or_conflicting_graph(change):
    initial = subject(graph_trace())
    trace = graph_trace(marker=False)
    if change == "owner":
        initial = {**initial, "owner_id": 8}
    elif change == "conversation":
        initial = {**initial, "conversation_id": "foreign-chat"}
    elif change == "run":
        previous = {"terminal_status": "clarification_required", "run_id": "other-run",
                    "conversation_id": "synthetic-chat", "owner_user_id": 7,
                    "verified_setup_subject": initial}
        assert verified_selected_setup(previous) is None
        return
    elif change == "bot":
        trace = graph_trace(bot_id=32, marker=False)
    elif change == "setup":
        trace = graph_trace(setup_id=12, marker=False)
    elif change == "strategy":
        trace = graph_trace(strategy_id=22, marker=False)
    elif change == "pair":
        trace = graph_trace(pair="AAPL/EUR", marker=False)
    elif change == "market":
        trace = graph_trace(market_id=12, marker=False)
    elif change == "mode":
        trace = graph_trace(live=True, marker=False)
    elif change == "deleted":
        trace = ({"result": {"results": []}},)
    assert subject(trace, prior=initial) is None


def test_sibling_read_order_never_selects_last_setup():
    first = subject(graph_trace())
    sibling = graph_trace(setup_id=12, strategy_id=22, bot_id=32,
                          pair="BTC/EUR", marker=False)[0]["result"]["results"]
    for rows in (list(graph_trace(marker=False)[0]["result"]["results"]) + sibling,
                 sibling + list(graph_trace(marker=False)[0]["result"]["results"])):
        trace = ({"name": "get_active_plan_and_strategy", "status": "completed",
                  "result": {"results": rows}},)
        assert subject(trace, prior=first) is None
    inventory = ({"name": "get_saved_setup_inventory", "status": "completed",
                  "result": {"results": [{"scope": "read_saved_setup_inventory",
                                          "status": "completed", "data": {"setups": [
                                              {"setup_id": 11}, {"setup_id": 12}]}}]}},)
    assert subject(inventory, prior=first) is None
    assert subject(({"result": {"results": sibling}},), prior=first) is None


def test_fresh_verified_actor_supersedes_prior_same_asset_actor():
    first = subject(graph_trace())
    fresh = verified_owner_graph_subject(
        graph_trace(setup_id=12, strategy_id=22, bot_id=32, marker=True),
        owner_id=7, conversation_id="synthetic-chat", source_run_id="run-2",
        prior_subject=first,
    )
    assert fresh and fresh["setup_id"] == 12 and fresh["bot_id"] == 32


@pytest.mark.parametrize("immediate", [True, False])
@pytest.mark.parametrize("message,expected_carry", [
    ("Wat staat in mijn profiel?", True),
    ("Wat staat in mijn BTC-profiel?", False),
    ("Wat staat in mijn profiel voor bot 32?", False),
])
def test_profile_intermezzo_carries_only_historical_identity_until_fresh_graph_read(
        message, expected_carry, immediate):
    from backend.services.finn_v2_verified_setup_reference import read_subject_scope_from_trace

    first = {**subject(graph_trace()), "source_run_id": "q1"}
    profile_trace = ({"name": "get_my_profile_and_risk_style", "status": "completed",
                      "result": {"results": [{"scope": "read_profile", "status": "completed",
                                              "data": {"trader_type": "swing_trader"}}]}},)
    assert read_subject_scope_from_trace(profile_trace) == "unchanged"
    run = SimpleNamespace(id="q2", conversation_id="synthetic-chat", trace_id="trace-q2",
                          user_id=7, status="planned", message=message,
                          client_context_json={})
    service = FinnV2RunService.__new__(FinnV2RunService)
    service.runs = SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=run),
                                   update_status=AsyncMock())
    service.runtime_contracts = SimpleNamespace(
        record_previous_response_reference=AsyncMock(),
        get_for_run=AsyncMock(return_value=SimpleNamespace(state_json={
            "responses_exchange": {"answer_kind": "free_text", "read_subject_scope": "unchanged",
                                   "tool_trace": list(profile_trace), "turn_contract": {}}})),
        record_verified_setup_subject=AsyncMock(),
        materialize_terminal=AsyncMock(return_value=SimpleNamespace(terminal_projection_json={})),
    )
    service.traces = SimpleNamespace(append_event=AsyncMock())
    service.conversations = SimpleNamespace(set_responses_cursor=AsyncMock())
    service._trace_payload = lambda *_args, **_kwargs: {}
    service._commit_session_if_possible = AsyncMock()
    asyncio.run(service.complete_responses_read(
        run_id="q2", user_id=7, response_id="q2-response",
        answer=FinnResponsesVerifiedAnswer("completed", "Je profiel vermeldt swing trader.", None, ()),
        previous_response={"run_id": "q1", "owner_user_id": 7,
                           "conversation_id": "synthetic-chat", "verified_setup_subject": first,
                           "read_focus_is_immediate": immediate},
    ))
    carried = service.runtime_contracts.record_verified_setup_subject.await_args.kwargs["subject"]
    if not (expected_carry and immediate):
        assert carried is None
        return
    assert carried["source_run_id"] == "q1" and carried["carried_in_run_id"] == "q2"
    assert carried["setup_id"] == 11 and "base_amount" not in carried
    previous = {"run_id": "q2", "owner_user_id": 7,
                "conversation_id": "synthetic-chat", "terminal_status": "completed",
                "verified_setup_subject": carried}
    assert verified_selected_setup(previous) == (11, "Synthetic Swing")
    assert verified_owner_graph_subject(
        graph_trace(marker=False), owner_id=7, conversation_id="synthetic-chat",
        source_run_id="q3", prior_subject=carried)["resolution_origin"] == "prior_revalidated"
    assert verified_owner_graph_subject(
        graph_trace(setup_id=12, strategy_id=22, bot_id=32, marker=False),
        owner_id=7, conversation_id="synthetic-chat", source_run_id="q3",
        prior_subject=carried) is None
    fresh_b = verified_owner_graph_subject(
        graph_trace(setup_id=12, strategy_id=22, bot_id=32, marker=True),
        owner_id=7, conversation_id="synthetic-chat", source_run_id="q3",
        prior_subject=carried)
    assert fresh_b and fresh_b["bot_id"] == 32


def test_visible_dialogue_uses_only_preceding_owner_conversation_runs():
    at = datetime(2026, 12, 25, tzinfo=timezone.utc)
    current = SimpleNamespace(id="run-3", conversation_id="chat", created_at=at)
    earlier = SimpleNamespace(id="run-2", conversation_id="chat",
                              created_at=at.replace(hour=0), message="Waarom dit plan?")
    contract = SimpleNamespace(run_id="run-2", state_json={
        "terminal_status": "clarification_required",
        "terminal_response": {"content": "Welke uitvoering bedoel je?"}})
    repo = SimpleNamespace(get_preceding_read_turn=AsyncMock(side_effect=[contract, None]))
    runs = SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=earlier))
    turns, latest = asyncio.run(_owner_visible_turns(
        SimpleNamespace(runtime_contracts=repo, runs=runs), current, user_id=7))
    assert turns == ({"role": "user", "text": "Waarom dit plan?"},
                     {"role": "assistant", "text": "Welke uitvoering bedoel je?"})
    assert latest["owner_user_id"] == 7 and latest["conversation_id"] == "chat"
    assert runs.get_by_id_for_user.await_args.kwargs == {"run_id": "run-2", "user_id": 7}


@pytest.mark.parametrize("immediate", [True, False])
@pytest.mark.parametrize("support_inventory,scope,kind", [
    (False, "single_candidate", "free_text"), (True, "single_candidate", "free_text"),
    (True, "broad", "free_text"), (True, "broad", "saved_setup_collection"),
    (True, "unresolved", "free_text"), (True, None, "free_text"),
])
def test_persisted_clarification_keeps_fresh_owner_graph_subject_for_next_turn(
        support_inventory, scope, kind, immediate):
    trace = graph_trace(marker=False)
    if support_inventory:
        inventory = {"name": "get_saved_setup_inventory", "status": "completed",
                     "result": {"results": [{"scope": "read_saved_setup_inventory",
                         "status": "completed", "data": {"setups": [
                             {"setup_id": 11, "name": "Synthetic Swing"},
                             {"setup_id": 12, "name": "Sibling Setup"}]}}]}}
        trace = (*trace, inventory)
    previous_subject = subject(graph_trace())
    run = SimpleNamespace(id="q2", conversation_id="synthetic-chat",
                          trace_id="trace-q2", user_id=7, status="planned",
                          message="Waarom past dit bij mijn opgeslagen handelsstijl? Lees alleen.",
                          client_context_json={})
    service = FinnV2RunService.__new__(FinnV2RunService)
    service.runs = SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=run),
                                   update_status=AsyncMock())
    service.runtime_contracts = SimpleNamespace(
        record_previous_response_reference=AsyncMock(),
        record_responses_clarification=AsyncMock(),
        get_for_run=AsyncMock(return_value=SimpleNamespace(state_json={
            "responses_exchange": {"answer_kind": kind,
                                   "read_subject_scope": scope,
                                   "tool_trace": list(trace),
                                   "turn_contract": {"coach_evidence_plan": {"topics": ["setup"]}}},
        })),
        record_verified_setup_subject=AsyncMock(),
        materialize_terminal=AsyncMock(return_value=SimpleNamespace(terminal_projection_json={})),
    )
    service.traces = SimpleNamespace(append_event=AsyncMock())
    service.conversations = SimpleNamespace(set_responses_cursor=AsyncMock())
    service._trace_payload = lambda *_args, **_kwargs: {}
    service._commit_session_if_possible = AsyncMock()
    prior = {"run_id": "q1", "owner_user_id": 7,
             "conversation_id": "synthetic-chat", "read_focus_is_immediate": immediate,
             "verified_setup_subject": {
                 **previous_subject, "source_run_id": "q1"}}
    asyncio.run(service.complete_responses_read(
        run_id="q2", user_id=7, response_id="q2-response",
        answer=FinnResponsesVerifiedAnswer(
            "clarification_required", "Welke uitvoeringsdatum wil je controleren?",
            "source_moment_conflicts_with_source", tuple(),
        ),
        previous_response=prior, locale="nl",
    ))
    saved = service.runtime_contracts.record_verified_setup_subject.await_args.kwargs["subject"]
    if scope != "single_candidate" or not immediate:
        assert saved is None
        persisted = SimpleNamespace(run_id="q2", user_id=7,
            conversation_id="synthetic-chat", state_json={
                "terminal_status": "clarification_required",
                "terminal_response": {"content": "Synthetic Swing AAPL/USD: welk besluit?"},
                "responses_exchange": {"response_id": "q2-response", "answer_kind": kind,
                                       "read_subject_scope": scope, "tool_trace": list(trace)},
                "verified_setup_subject": None})
        loaded = _trusted_cursor_previous_response(persisted,
            {"response_id": "q2-response", "locale": "nl"}, user_id=7,
            conversation_id="synthetic-chat", locale="nl")
        assert verified_selected_setup(loaded) is None
        return
    assert saved["setup_id"] == 11 and saved["strategy_id"] == 21
    assert saved["source_run_id"] == "q2"
    persisted = SimpleNamespace(run_id="q2", user_id=7, conversation_id="synthetic-chat",
        state_json={"terminal_status": "clarification_required",
                    "terminal_response": {"content": "Welke uitvoeringsdatum wil je controleren?"},
                    "responses_exchange": {"response_id": "q2-response",
                                           "answer_kind": "free_text", "tool_trace": list(trace)},
                    "verified_setup_subject": saved})
    loaded = _trusted_cursor_previous_response(persisted,
        {"response_id": "q2-response", "locale": "nl"}, user_id=7,
        conversation_id="synthetic-chat", locale="nl")
    loaded["verified_setup_subject"] = persisted.state_json["verified_setup_subject"]
    assert verified_selected_setup(loaded) == (11, "Synthetic Swing")


def test_normal_loop_receives_visible_dialogue_navigation_and_verified_identity():
    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return SimpleNamespace(id="r1", status="completed", output_text="Bronnen gelezen.", output=[])

    responses = Responses()
    loop = FinnResponsesLoop(client=SimpleNamespace(responses=responses), executor=AsyncMock())
    asyncio.run(loop.run(message="Wat is de huidige basisinleg van mijn strategie? Lees alleen.",
        instructions="Synthetische test", model_led_coach=True, read_only_turn=True, locale="nl",
        prior_visible_turns=({"role": "user", "text": "Waarom past dit bij mijn stijl?"},
                             {"role": "assistant", "text": "Welke uitvoering bedoel je?"}),
        workspace_context={"kind": "submitted_workspace_context",
                           "viewed_resource_ids": {"bot_id": 31}},
        verified_subject_context={"setup_id": 11, "strategy_id": 21,
                                  "bot_id": 31, "pair": "AAPL/USD", "is_live": False}))
    sent = responses.requests[0]["input"]
    assert sent[0] == {"role": "user", "content": "Waarom past dit bij mijn stijl?"}
    assert sent[1] == {"role": "assistant", "content": "Welke uitvoering bedoel je?"}
    assert "unverified lookup hints" in sent[2]["content"]
    assert '"pair": "AAPL/USD"' in sent[3]["content"]
    assert sent[-1]["content"] == "Wat is de huidige basisinleg van mijn strategie? Lees alleen."


def test_normal_prepare_uses_created_predecessor_clarification_in_first_sdk_input(monkeypatch):
    """An older delayed contract revision cannot replace the preceding Q2."""
    from backend.services import finn_v2_run_service as service_module
    from backend.services.finn_v2_responses_front_door import (
        FinnResponsesFrontDoor, FinnResponsesFrontDoorResult,
    )

    at = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
    q1 = SimpleNamespace(id="q1", user_id=7, conversation_id="chat", status="completed",
        created_at=at.replace(hour=9), message="Vertel over mijn oude plan.")
    q2 = SimpleNamespace(id="q2", user_id=7, conversation_id="chat", status="completed",
        created_at=at.replace(hour=10), message="Waarom past dit bij mijn stijl?")
    q3 = SimpleNamespace(id="q3", user_id=7, conversation_id="chat", status="planned",
        created_at=at, message="Wat is de huidige basisinleg van mijn strategie? Lees alleen.",
        client_context_json={"_conversation_has_prior_run": True},
        workspace_hints_json={"viewed_resource_ids": {"bot_id": 31}})
    certified = {**subject(graph_trace()), "source_run_id": "q2",
                 "conversation_id": "chat"}
    q2_contract = SimpleNamespace(run_id="q2", user_id=7, conversation_id="chat",
        state_json={"terminal_status": "clarification_required",
                    "terminal_response": {"content": "Welke uitvoering bedoel je?"},
                    "responses_exchange": {"answer_kind": "free_text", "tool_trace": list(graph_trace())},
                    "verified_setup_subject": certified})
    old_contract = SimpleNamespace(run_id="q1", user_id=7, conversation_id="chat",
        state_json={"terminal_status": "completed",
                    "terminal_response": {"content": "Oud plan antwoord."}})

    class Session:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_args):
            return False
        async def get(self, *_args):
            return SimpleNamespace(ai_preferences={"locale": "nl"})
        async def execute(self, *_args):
            return SimpleNamespace(scalars=lambda: SimpleNamespace(first=lambda: SimpleNamespace(
                last_run_id="q3", context_json={},
            )))
        async def commit(self):
            return None

    def preceding(*, before_run_id, **_kwargs):
        return {"q3": q2_contract, "q2": old_contract}.get(before_run_id)

    class Orchestrator:
        def __init__(self, _session):
            self.runs = SimpleNamespace(get_by_id_for_user=AsyncMock(
                side_effect=lambda *, run_id, user_id: {"q1": q1, "q2": q2, "q3": q3}.get(run_id)
                if user_id == 7 else None))
            self.runtime_contracts = SimpleNamespace(
                get_latest_for_conversation=AsyncMock(return_value=old_contract),
                get_preceding_read_turn=AsyncMock(side_effect=preceding),
                get_for_run=AsyncMock(return_value=q2_contract),
                record_responses_exchange=AsyncMock(),
                record_phase_timestamp=AsyncMock())
            self.conversations = SimpleNamespace()
        async def _load_continuation_context(self, **_kwargs):
            return {}

    requests = []
    class Responses:
        async def create(self, **kwargs):
            requests.append(kwargs)
            return SimpleNamespace(id="sdk-q3", status="completed",
                                   output_text="Het actuele bedrag vereist een nieuwe read.", output=[])

    class FrontDoor:
        native_read_server_capability = staticmethod(FinnResponsesFrontDoor.native_read_server_capability)
        def __init__(self, **_kwargs):
            pass
        async def run(self, **kwargs):
            previous = kwargs["previous_response"]
            assert previous["run_id"] == "q2" and previous["terminal_status"] == "clarification_required"
            assert previous["verified_setup_subject"]["source_run_id"] == "q2"
            loop = FinnResponsesLoop(client=SimpleNamespace(responses=Responses()), executor=AsyncMock())
            response = await loop.run(message=kwargs["message"], instructions=kwargs["instructions"],
                model_led_coach=True, read_only_turn=True, locale="nl",
                prior_visible_turns=kwargs["prior_visible_turns"],
                workspace_context=kwargs["workspace_context"],
                verified_subject_context={"setup_id": 11, "strategy_id": 21,
                                          "bot_id": 31, "pair": "AAPL/USD"})
            return FinnResponsesFrontDoorResult(response=response, proposal_analysis=None, locale="nl")

    monkeypatch.setattr(service_module, "async_session_factory", Session)
    monkeypatch.setattr(service_module, "FinnV2OrchestratorService", Orchestrator)
    monkeypatch.setattr(service_module, "FinnResponsesFrontDoor", FrontDoor)
    monkeypatch.setattr(service_module, "FinnV2ProposalRepository", lambda _session: SimpleNamespace(
        get_latest_open_for_conversation=AsyncMock(return_value=None)))
    monkeypatch.setattr(service_module, "FinnV2RuntimeContractRepository", lambda _session: SimpleNamespace(
        record_phase_timestamp=AsyncMock(), record_responses_exchange=AsyncMock()))
    monkeypatch.setattr(service_module.openai_client, "async_client",
                        SimpleNamespace(responses=Responses()))
    result, _ = asyncio.run(FinnV2RunService.prepare_responses_turn(
        run_id="q3", user_id=7, selector_started=asyncio.Event(),
        selection_ready=asyncio.Event()))
    assert result.response.text
    assert len(requests) == 1
    sent = requests[0]["input"]
    assert any(item["role"] == "assistant" and item["content"] == "Welke uitvoering bedoel je?"
               for item in sent)
    assert sent[-1]["content"] == q3.message


def test_model_read_scope_is_typed_and_aggregated_without_tool_presence_inference():
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog, FinnResponsesToolError
    from backend.services.finn_v2_verified_setup_reference import read_subject_scope_from_trace
    catalog = FinnResponsesToolCatalog()
    definitions = {item["name"]: item for item in catalog.definitions()}
    for name in ("get_decision_history", "get_active_plan_and_strategy", "get_saved_setup_inventory"):
        field = definitions[name]["parameters"]["properties"]["selection_scope"]
        assert "selection_scope" in definitions[name]["parameters"]["required"]
        assert set(field["enum"]) == {"single_subject", "collection", "collection_member", "unresolved", None}
        call = catalog.validate(name, {"selection_scope": "single_subject"})
        assert call.selection_scope == "single_subject"
        assert "selection_scope" not in call.inputs
    with pytest.raises(FinnResponsesToolError):
        catalog.validate("get_decision_history", {"selection_scope": "wrong"})

    def row(name, scope):
        return {"name": name, "status": "completed",
                "arguments": {"selection_scope": scope}, "result": {"results": []}}
    assert read_subject_scope_from_trace((row("get_decision_history", "single_subject"),)) == "single_candidate"
    assert read_subject_scope_from_trace((row("get_saved_setup_inventory", "single_subject"),
                                          row("get_active_plan_and_strategy", "single_subject"))) == "single_candidate"
    assert read_subject_scope_from_trace((row("get_saved_setup_inventory", "collection"),
                                          row("get_active_plan_and_strategy", "collection_member"))) == "broad"
    assert read_subject_scope_from_trace((row("get_saved_setup_inventory", "collection"),
                                          row("get_active_plan_and_strategy", "single_subject"))) == "unresolved"
    assert read_subject_scope_from_trace((row("get_decision_history", None),)) == "unresolved"
    assert read_subject_scope_from_trace((row("get_saved_setup_inventory", "single_subject"),
                                          row("get_active_plan_and_strategy", None))) == "unresolved"
