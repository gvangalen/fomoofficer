"""A confirmed strategy is an entity reference, never a setup name."""

import asyncio
import json
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_entity_resolution_service import FinnV2EntityResolutionService
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_loop import FinnResponsesError, FinnResponsesResult
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog, FinnResponsesToolError
from backend.services.finn_v2_run_service import _confirmed_strategy_read_reference
from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
from backend.services.finn_v2_verified_setup_reference import read_subject_scope_from_trace
from backend.scripts.run_finn_v2_full_action_matrix import _confirmed_strategy_followup_source


QUESTION = "Wat heb je zojuist veranderd en wat bleef gelijk? Controleer de opgeslagen strategie."


NOW = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)


def _action():
    return {
        "strict_immediate_action_lineage": True,
        "immediate_previous_action_result": {
            "owner_user_id": 7, "result_status": "succeeded", "run_id": "previous-run",
            "operation_id": "update_strategy", "entity_type": "strategy", "entity_id": "42",
            "canonical_name": "Eigen Strategie", "parent_entity_type": "setup",
            "parent_entity_id": "9", "proposal_id": "proposal-1", "execution_id": "execution-1",
            "canonical_entity": {"setup_id": 9, "base_amount": 120},
            "created_at": (NOW - timedelta(minutes=1)).isoformat(),
        },
    }


def _reference(context=None, contract=None, **changes):
    return _confirmed_strategy_read_reference(
        context=context if context is not None else _action(),
        preceding_contract=contract or SimpleNamespace(
            run_id="previous-run", user_id=7, conversation_id="conversation-1",
            state_json={"action_result": _action()["immediate_previous_action_result"]
                        if context is None else context.get("immediate_previous_action_result")}),
        user_id=changes.get("user_id", 7),
        conversation_id=changes.get("conversation_id", "conversation-1"),
        current_created_at=changes.get("current_created_at", NOW),
    )


def test_native_main_receives_only_typed_confirmed_strategy_navigation():
    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return SimpleNamespace(id="answer", status="completed", output_text="Ik lees de strategie.", output=[])

    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=7, run_id="current-run", conversation_id="conversation-1",
        model_led_coach=True,
    )
    prepared = asyncio.run(front.run(
        message=QUESTION, instructions="legacy", conversation_context=_action(),
        confirmed_strategy_reference=_reference(),
        prior_visible_turns=({"role": "assistant", "text": "De wijziging is uitgevoerd."},),
        locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    offered = "\n".join(
        item["content"] for item in responses.requests[0]["input"]
        if isinstance(item.get("content"), str)
    )
    assert '"entity_type": "strategy"' in offered
    assert "get_previous_confirmed_strategy" in offered
    assert '"name": "Eigen Strategie"' in offered
    assert '"strategy_id"' not in offered
    assert '"setup_id"' not in offered
    assert '"base_amount"' not in offered
    assert "120" not in offered


@pytest.mark.parametrize("change", [
    {"contract": SimpleNamespace(run_id="older-run", user_id=7, conversation_id="conversation-1",
                                 state_json={"action_result": _action()["immediate_previous_action_result"]})},
    {"contract": SimpleNamespace(run_id="previous-run", user_id=8, conversation_id="conversation-1",
                                 state_json={"action_result": _action()["immediate_previous_action_result"]})},
    {"contract": SimpleNamespace(run_id="previous-run", user_id=7, conversation_id="other",
                                 state_json={"action_result": _action()["immediate_previous_action_result"]})},
    {"current_created_at": NOW - timedelta(minutes=2)},
])
def test_stale_foreign_cross_conversation_or_future_action_has_no_pointer(change):
    assert _reference(**change) is None


@pytest.mark.parametrize("field,value", [
    ("strict_immediate_action_lineage", False),
    ("result_status", "pending"), ("result_status", "failed"),
    ("operation_id", "update_setup"), ("entity_type", "setup"),
    ("parent_entity_id", None), ("entity_id", "0"),
    ("execution_id", None),
])
def test_unconfirmed_or_incomplete_action_has_no_pointer(field, value):
    context = _action()
    if field == "strict_immediate_action_lineage":
        context[field] = value
    else:
        context["immediate_previous_action_result"][field] = value
    if field == "parent_entity_id":
        context["immediate_previous_action_result"]["canonical_entity"] = {}
    assert _reference(context=context) is None


def test_latest_success_projection_cannot_replace_missing_previous_contract_result():
    contract = SimpleNamespace(
        run_id="previous-run", user_id=7, conversation_id="conversation-1",
        state_json={"action_result": None},
    )
    assert _reference(contract=contract, context=_action()) is None


def test_confirmed_result_may_supply_parent_from_persisted_entity_snapshot():
    context = _action()
    context["immediate_previous_action_result"]["parent_entity_id"] = None
    assert _reference(context=context)["setup_id"] == 9


def test_model_cannot_supply_action_identity_in_read_arguments():
    # The catalog has no operation, ID or value authority in this reference.
    catalog = FinnResponsesToolCatalog()
    with pytest.raises(FinnResponsesToolError):
        catalog.validate("get_active_plan_and_strategy", {
            "reference": "previous_confirmed_action", "strategy_id": 42,
        })


def test_confirmed_read_hint_does_not_enter_legacy_action_executor():
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7, run_id="current-run",
        conversation_id="conversation-1", model_led_coach=False,
    )
    async def legacy(**kwargs):
        assert "confirmed_strategy_reference" not in kwargs
        return "legacy-action"
    front._run = legacy
    assert asyncio.run(front.run(
        message="Hernoem mijn bot Rust naar Kalm.", instructions="legacy",
        conversation_context={}, confirmed_strategy_reference=_reference(),
    )) == "legacy-action"


def test_catalog_reference_is_strategy_read_only():
    catalog = FinnResponsesToolCatalog()
    dedicated = next(item for item in catalog.definitions()
                     if item["name"] == "get_previous_confirmed_strategy")
    assert dedicated["parameters"] == {
        "type": "object", "properties": {}, "required": [], "additionalProperties": False,
    }
    assert "previous_confirmed_action" not in next(
        item for item in catalog.definitions()
        if item["name"] == "get_active_plan_and_strategy"
    )["parameters"]["properties"]["reference"]["enum"]
    assert catalog.validate("get_previous_confirmed_strategy", {}).selection_scope == "single_subject"
    for arguments in ({"user_reference": [{"kind": "saved_strategy_name", "span": "Eigen Strategie"}]},
                      {"strategy_name": "Eigen Strategie"}, {"strategy_id": 42},
                      {"reference": "previous_confirmed_action"}):
        with pytest.raises(FinnResponsesToolError):
            catalog.validate("get_previous_confirmed_strategy", arguments)
    for name in ("get_active_plan_and_strategy", "get_linked_strategies"):
        with pytest.raises(FinnResponsesToolError, match="read_reference_invalid"):
            catalog.validate(name, {
                "reference": "previous_confirmed_action", "selection_scope": "single_subject",
            })


@pytest.mark.parametrize("selected,expected", [
    ({}, {"strategy_id": 42, "setup_id": 9}),
    ({"asset": "BTC", "quote_currency": "EUR"}, {"strategy_id": 42, "setup_id": 9}),
    ({"asset": "ETH"}, None), ({"quote_currency": "USDT"}, None),
    ({"strategy_name": "Andere Strategie"}, None),
    ({"setup_id": 10}, None),
])
def test_action_pointer_revalidates_current_owner_strategy_parent(monkeypatch, selected, expected):
    class Resolver:
        def __init__(self, _session):
            pass

        async def resolve_strategy(self, *, user_id, selector, setup):
            assert user_id == 7 and selector == {"strategy_id": 42} and setup is None
            return {"strategy": {"id": 42, "setup_id": 9, "name": "Eigen Strategie",
                                 "base_amount": 155}}

        async def resolve_setup(self, *, user_id, selector, asset):
            assert user_id == 7 and selector == {"setup_id": 9} and asset is None
            return {"setup": {"id": 9, "symbol": "BTC", "quote_currency": "EUR"}}

    @asynccontextmanager
    async def session_factory():
        yield object()

    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    front = FinnResponsesFrontDoor(
        client=object(), session_factory=session_factory, user_id=7,
        run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    actual = asyncio.run(front._fresh_confirmed_strategy_selector(
        _reference(), inputs=selected, named_assets=set(), named_pairs=set(),
        named_environments=set(),
    ))
    assert actual == expected
    assert actual is None or "base_amount" not in actual


@pytest.mark.parametrize("variant", ["deleted", "moved", "foreign"])
def test_action_pointer_never_uses_deleted_moved_or_foreign_source(monkeypatch, variant):
    class Resolver:
        def __init__(self, _session):
            pass

        async def resolve_strategy(self, *, user_id, selector, setup):
            if variant in {"deleted", "foreign"}:
                raise LookupError("entity_not_found")
            return {"strategy": {"id": 42, "setup_id": 10}}

        async def resolve_setup(self, *, user_id, selector, asset):
            return {"setup": {"id": 9, "symbol": "BTC", "quote_currency": "EUR"}}

    @asynccontextmanager
    async def session_factory():
        yield object()

    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    front = FinnResponsesFrontDoor(
        client=object(), session_factory=session_factory, user_id=7,
        run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    assert asyncio.run(front._fresh_confirmed_strategy_selector(
        _reference(), inputs={}, named_assets=set(), named_pairs=set(),
        named_environments=set(),
    )) is None


def test_marketless_saved_strategy_is_readable_without_invented_quote(monkeypatch):
    class Resolver:
        def __init__(self, _session):
            pass

        async def resolve_strategy(self, *, user_id, selector, setup):
            assert user_id == 7 and selector == {"strategy_id": 42}
            return {"strategy": {"id": 42, "user_id": 7, "setup_id": 9,
                                 "symbol": "BTC", "market_id": None,
                                 "base_amount": 120,
                                 "data": {"price_currency": "EUR"}}}

        async def resolve_setup(self, *, user_id, selector, asset):
            assert user_id == 7 and selector == {"setup_id": 9}
            return {"setup": {"id": 9, "user_id": 7, "symbol": "BTC",
                              "market_id": None, "quote_currency": None}}

    @asynccontextmanager
    async def session_factory():
        yield object()

    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    front = FinnResponsesFrontDoor(
        client=object(), session_factory=session_factory, user_id=7,
        run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    async def select(inputs, pairs=set()):
        return await front._fresh_confirmed_strategy_selector(
            _reference(), inputs=inputs, named_assets=set(), named_pairs=pairs,
            named_environments=set(),
        )
    assert asyncio.run(select({})) == {"strategy_id": 42, "setup_id": 9}
    assert asyncio.run(select({"asset": "BTC"})) == {"strategy_id": 42, "setup_id": 9}
    assert asyncio.run(select({"quote_currency": "EUR"})) is None
    assert asyncio.run(select({}, {("BTC", "EUR")})) is None


@pytest.mark.parametrize("selector,available", [
    ({"setup_id": 9, "asset": "BTC"}, True),
    ({"setup_id": 9, "_native_read_selected_asset": "BTC"}, True),
    ({"setup_id": 9, "asset": "ETH"}, False),
    ({"setup_id": 9, "asset": "BTC/EUR"}, True),
    ({"setup_id": 9, "asset": "BTC", "quote_currency": "EUR"}, True),
    ({"setup_id": 9, "asset": "BTC", "_verified_coach_read_pair": "BTC/EUR"}, True),
])
def test_actual_setup_read_executor_keeps_unknown_market_quote_unknown(selector, available):
    setup = {"id": 9, "user_id": 7, "symbol": "BTC", "market_id": None,
             "quote_currency": None}
    service = FinnV2ToolExecutionService(session=object())
    service.resolver.resolve_setup = AsyncMock(return_value={
        "setup": setup, "resolution_source": "explicit_setup_id",
    })
    service.setup_adapter.execute = AsyncMock(wraps=service.setup_adapter.execute)
    call = service._dispatch_tool(
        tool_name="read_active_setup", user_id=7, selector=selector,
        run=SimpleNamespace(workspace_hints_json={}, client_context_json={}), shared_state={},
    )
    if available:
        data = asyncio.run(call)["data"]
        assert data.setup_id == 9 and data.symbol == "BTC"
        assert data.pair is None and data.quote_currency is None and data.market_id is None
        assert data.pair_identity == "unknown"
        service.setup_adapter.execute.assert_awaited_once()
    else:
        with pytest.raises(LookupError, match="setup_pair_conflict"):
            asyncio.run(call)
        service.setup_adapter.execute.assert_not_called()


def test_quote_only_setup_read_is_rejected_before_owner_resolution():
    service = FinnV2ToolExecutionService(session=object())
    service.resolver.resolve_setup = AsyncMock()
    service.setup_adapter.execute = AsyncMock()
    with pytest.raises(ValueError, match="portfolio_pair_invalid"):
        asyncio.run(service._dispatch_tool(
            tool_name="read_active_setup", user_id=7,
            selector={"quote_currency": "EUR"},
            run=SimpleNamespace(workspace_hints_json={}, client_context_json={}),
            shared_state={},
        ))
    service.resolver.resolve_setup.assert_not_awaited()
    service.setup_adapter.execute.assert_not_awaited()


@pytest.mark.parametrize("stored_change", [
    {"market_id": 21},
    {"pair": "BTC/EUR"},
    {"trading_pair": "BTC/EUR"},
    {"symbol": "BTC/EUR"},
    {"symbol": ""},
])
def test_asset_only_setup_read_does_not_certify_incomplete_market_identity(stored_change):
    setup = {"id": 9, "user_id": 7, "symbol": "BTC", "market_id": None,
             "quote_currency": None, **stored_change}
    service = FinnV2ToolExecutionService(session=object())
    service.resolver.resolve_setup = AsyncMock(return_value={
        "setup": setup, "resolution_source": "explicit_setup_id",
    })
    service.setup_adapter.execute = AsyncMock()
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        asyncio.run(service._dispatch_tool(
            tool_name="read_active_setup", user_id=7,
            selector={"setup_id": 9, "asset": "BTC"},
            run=SimpleNamespace(workspace_hints_json={}, client_context_json={}),
            shared_state={},
        ))
    service.setup_adapter.execute.assert_not_called()


@pytest.mark.parametrize("scope", [
    {"named_assets": {"ETH"}},
    {"named_pairs": {("BTC", "USDT")}},
    {"named_environments": {"live"}},
])
def test_current_user_instrument_or_mode_excludes_old_action_subject(monkeypatch, scope):
    class Resolver:
        def __init__(self, _session):
            pass

        async def resolve_strategy(self, *, user_id, selector, setup):
            return {"strategy": {"id": 42, "setup_id": 9, "symbol": "BTC"}}

        async def resolve_setup(self, *, user_id, selector, asset):
            return {"setup": {"id": 9, "symbol": "BTC", "quote_currency": "EUR"}}

    @asynccontextmanager
    async def session_factory():
        yield object()

    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    front = FinnResponsesFrontDoor(
        client=object(), session_factory=session_factory, user_id=7,
        run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    assert asyncio.run(front._fresh_confirmed_strategy_selector(
        _reference(), inputs={}, named_assets=scope.get("named_assets", set()),
        named_pairs=scope.get("named_pairs", set()),
        named_environments=scope.get("named_environments", set()),
    )) is None


def test_native_sdk_reference_selects_fresh_strategy_without_action_amount(monkeypatch):
    class Resolver:
        def __init__(self, _session):
            pass

        async def resolve_canonical_target(self, *, user_id, entity_type, selector, message):
            assert user_id == 7 and selector == {"require_explicit_name": True}
            assert message == QUESTION
            return SimpleNamespace(source="explicit_target_correction",
                                   resolution_status="not_found", entity_id=None)

        async def resolve_strategy(self, *, user_id, selector, setup):
            assert user_id == 7 and selector == {"strategy_id": 42}
            return {"strategy": {"id": 42, "setup_id": 9, "symbol": "BTC",
                                 "base_amount": 155}}

        async def resolve_setup(self, *, user_id, selector, asset):
            assert user_id == 7 and selector == {"setup_id": 9}
            return {"setup": {"id": 9, "symbol": "BTC", "quote_currency": "EUR"}}

    @asynccontextmanager
    async def session_factory():
        class Session:
            async def commit(self):
                pass
        yield Session()

    class Reads:
        def __init__(self):
            self.session_factory = session_factory
            self.calls = []

        async def __call__(self, call):
            self.calls.append(call)
            return {"status": "completed", "results": [{
                "scope": "read_linked_strategy", "status": "completed",
                "availability": "available", "freshness": "fresh",
                "source": "strategies", "as_of": "2026-12-26T12:00:00+00:00",
                "data": {"strategy_id": 42, "setup_id": 9,
                         "base_amount": 155, "currency": "EUR"},
            }]}

    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return SimpleNamespace(
                    id="read-1", status="completed", output_text="",
                    output=[SimpleNamespace(
                        type="function_call", call_id="call-1",
                        name="get_previous_confirmed_strategy", arguments="{}",
                    )],
                )
            return SimpleNamespace(id="answer-1", status="completed",
                                   output_text="Ik lees de huidige strategie.", output=[])

    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    async def checkpoint(_repo, **_kwargs):
        pass
    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnV2RuntimeContractRepository.record_responses_progress",
        checkpoint,
    )
    responses, reads = Responses(), Reads()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session_factory=session_factory,
        user_id=7, run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    front.reads = reads
    prepared = asyncio.run(front.run(
        message=QUESTION, instructions="legacy", conversation_context=_action(),
        confirmed_strategy_reference=_reference(), locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert prepared.response.text == "Ik lees de huidige strategie."
    assert len(reads.calls) == 1
    assert any(item["name"] == "get_previous_confirmed_strategy"
               for item in responses.requests[0]["tools"])
    assert prepared.response.tool_trace[0]["name"] == "get_previous_confirmed_strategy"
    assert prepared.response.tool_trace[0]["result"]["executed_read_contract"] == "get_active_plan_and_strategy"
    assert read_subject_scope_from_trace(prepared.response.tool_trace) == "single_candidate"
    assert reads.calls[0].inputs["strategy_id"] == 42
    assert reads.calls[0].inputs["setup_id"] == 9
    assert reads.calls[0].user_reference == ()
    assert "base_amount" not in reads.calls[0].inputs
    assert "155" in json.dumps(responses.requests[1]["input"])
    assert "120" not in json.dumps(responses.requests[1]["input"])
    assert _confirmed_strategy_followup_source(
        {"run_id": "current-run", "tool_trace": prepared.response.tool_trace},
        owner_id=7, run_id="current-run", strategy_id=42,
        amount="155", currency="EUR",
        execution_completed_at=NOW - timedelta(seconds=1),
        followup_created_at=NOW,
    )


def test_dedicated_action_read_is_not_offered_without_trusted_pointer():
    class Responses:
        async def create(self, **kwargs):
            assert "get_previous_confirmed_strategy" not in {
                item["name"] for item in kwargs["tools"]}
            return SimpleNamespace(
                id="unoffered", status="completed", output_text="",
                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                        name="get_previous_confirmed_strategy", arguments="{}")],
            )

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    front.reads = AsyncMock()
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(front.run(message=QUESTION, instructions="legacy",
                              conversation_context={}, locale="nl"))
    front.reads.assert_not_awaited()


@pytest.mark.parametrize("extra", [
    {"selection_scope": "collection"},
    {"selection_scope": "single_subject", "setup_name": "Eigen Strategie"},
    {"selection_scope": "single_subject", "strategy_name": "Andere Strategie"},
])
def test_model_cannot_use_unoffered_old_reference_for_another_current_target(extra):
    class Responses:
        async def create(self, **kwargs):
            assert "previous_confirmed_action" not in next(
                tool for tool in kwargs["tools"]
                if tool["name"] == "get_active_plan_and_strategy"
            )["parameters"]["properties"]["reference"]["enum"]
            return SimpleNamespace(
                id="old-reference", status="completed", output_text="",
                output=[SimpleNamespace(
                    type="function_call", call_id="call-1",
                    name="get_active_plan_and_strategy",
                    arguments=json.dumps({"reference": "previous_confirmed_action", **extra}),
                )],
            )

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    front.reads = AsyncMock()
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(front.run(
            message="Controleer mijn Andere Strategie. Lees alleen.", instructions="legacy",
            conversation_context=_action(), confirmed_strategy_reference=_reference(), locale="nl",
        ))
    front.reads.assert_not_awaited()


@pytest.mark.parametrize("explicit_targets,conflict", [
    ((), False),
    ((("strategy", "resolved", 42),), False),
    ((("strategy", "resolved", 77),), True),
    ((("strategy", "ambiguous", None),), True),
    ((("setup", "resolved", 9),), True),
    ((("bot", "resolved", 81),), True),
    ((("strategy", "resolved", 42), ("setup", "resolved", 9)), True),
])
def test_current_owner_named_target_vetoes_old_action_identity(
        monkeypatch, explicit_targets, conflict):
    rows = {
        kind: SimpleNamespace(source="explicit_name", resolution_status=status,
                              entity_id=entity_id)
        for kind, status, entity_id in explicit_targets
    }
    checked = []

    class Resolver:
        def __init__(self, _session):
            pass

        async def resolve_canonical_target(self, *, user_id, entity_type, selector, message):
            checked.append(entity_type)
            assert (user_id, selector, message) == (
                7, {"require_explicit_name": True}, "Controleer de opgeslagen strategie.")
            return rows.get(entity_type) or SimpleNamespace(
                source="explicit_target_correction", resolution_status="not_found",
                entity_id=None,
            )

    @asynccontextmanager
    async def session_factory():
        yield object()

    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    front = FinnResponsesFrontDoor(
        client=object(), session_factory=session_factory, user_id=7,
        run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    assert asyncio.run(front._confirmed_action_has_current_owner_target_conflict(
        _reference(), "Controleer de opgeslagen strategie.",
    )) is conflict
    assert checked


@pytest.mark.parametrize("message,references,conflict", [
    ("Controleer mijn Andere Strategie. Lees alleen.",
     [{"kind": "saved_strategy_name", "span": "Andere Strategie"}], True),
    ("Controleer mijn Eigen Strategie.",
     [{"kind": "saved_strategy_name", "span": "Eigen Strategie"}], True),
    ("Controleer mijn Eigen Strategie.",
     [{"kind": "saved_setup_name", "span": "Eigen Strategie"}], True),
    ("Controleer ‘Andere Strategie’.",
     [{"kind": "saved_strategy_name", "span": "Andere Strategie"}], True),
    ("Controleer mijn Andere Strategie.",
     [{"kind": "saved_strategy_name", "span": "Eigen Strategie"},
      {"kind": "saved_strategy_name", "span": "Andere Strategie"}], True),
    ("Controleer de opgeslagen strategie.",
     [{"kind": "saved_strategy_name", "span": "Eigen Strategie"}], True),
    ("Controleer mijn Andere Strategieën.",
     [{"kind": "saved_strategy_name", "span": "Andere Strategie"}], True),
    ("Controleer mijn XAndere Strategie.",
     [{"kind": "saved_strategy_name", "span": "Andere Strategie"}], True),
    ("Controleer mijn Andere Strategie.",
     [{"kind": "predicate", "span": "Andere Strategie"}], False),
])
def test_current_entity_reference_competes_with_confirmed_action_before_owner_read(
        monkeypatch, message, references, conflict):
    # Public catalog validation now denies this reference entirely. Admit an
    # internal synthetic call here to keep the independent FrontDoor selector
    # veto under test as defense in depth.
    public_validate = FinnResponsesToolCatalog.validate

    def internal_reference(self, name, arguments):
        if (name == "get_active_plan_and_strategy"
                and arguments.get("reference") == "previous_confirmed_action"):
            call = public_validate(self, name, {**arguments, "reference": "current_request"})
            return replace(call, inputs={**call.inputs, "reference": "previous_confirmed_action"})
        return public_validate(self, name, arguments)

    monkeypatch.setattr(FinnResponsesToolCatalog, "validate", internal_reference)
    owner_reads = []

    class Resolver:
        def __init__(self, _session):
            pass

        async def resolve_strategy(self, *, user_id, selector, setup):
            owner_reads.append(("strategy", user_id, selector))
            return {"strategy": {"id": 42, "setup_id": 9, "symbol": "BTC"}}

        async def resolve_setup(self, *, user_id, selector, asset):
            owner_reads.append(("setup", user_id, selector))
            return {"setup": {"id": 9, "symbol": "BTC", "quote_currency": "EUR"}}

    @asynccontextmanager
    async def session_factory():
        class Session:
            async def commit(self):
                pass
        yield Session()

    class Reads:
        def __init__(self):
            self.session_factory = session_factory
            self.calls = []

        async def __call__(self, call):
            self.calls.append(call)
            return {"status": "completed", "results": []}

    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return SimpleNamespace(
                    id="read-1", status="completed", output_text="",
                    output=[SimpleNamespace(
                        type="function_call", call_id="call-1",
                        name="get_active_plan_and_strategy",
                        arguments=json.dumps({"reference": "previous_confirmed_action",
                                              "selection_scope": "single_subject",
                                              "user_reference": references}),
                    )],
                )
            return SimpleNamespace(id="answer-1", status="completed",
                                   output_text="Ik controleer de bron.", output=[])

    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    async def checkpoint(_repo, **_kwargs):
        pass
    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnV2RuntimeContractRepository.record_responses_progress",
        checkpoint,
    )
    responses, reads = Responses(), Reads()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session_factory=session_factory,
        user_id=7, run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    front.reads = reads
    prepared = asyncio.run(front.run(
        message=message, instructions="legacy", conversation_context=_action(),
        confirmed_strategy_reference=_reference(), locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    if conflict:
        assert owner_reads == []
        assert reads.calls == []
        assert "confirmed_action_current_target_conflict" in json.dumps(responses.requests[1]["input"])
    else:
        assert [row[0] for row in owner_reads] == ["strategy", "setup"]
        assert len(reads.calls) == 1
        assert reads.calls[0].inputs["strategy_id"] == 42
        assert reads.calls[0].user_reference == tuple(references)


def test_current_strategy_name_read_keeps_its_own_selector():
    class Responses:
        def __init__(self):
            self.rounds = 0

        async def create(self, **_kwargs):
            self.rounds += 1
            if self.rounds == 1:
                return SimpleNamespace(
                    id="read-1", status="completed", output_text="",
                    output=[SimpleNamespace(
                        type="function_call", call_id="call-1",
                        name="get_active_plan_and_strategy",
                        arguments=json.dumps({"reference": "current_request",
                                              "strategy_name": "Andere Strategie",
                                              "selection_scope": "single_subject"}),
                    )],
                )
            return SimpleNamespace(id="answer-1", status="completed",
                                   output_text="Ik lees de actuele strategie.", output=[])

    class Reads:
        session_factory = None

        def __init__(self):
            self.calls = []

        async def __call__(self, call):
            self.calls.append(call)
            return {"status": "completed", "results": []}

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    reads = Reads()
    front.reads = reads
    prepared = asyncio.run(front.run(
        message="Controleer mijn Andere Strategie. Lees alleen.", instructions="legacy",
        conversation_context=_action(), confirmed_strategy_reference=_reference(), locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert len(reads.calls) == 1
    assert reads.calls[0].inputs["strategy_name"] == "Andere Strategie"
    assert reads.calls[0].inputs["reference"] == "current_request"


@pytest.mark.parametrize("tool,arguments,message,reason", [
    ("get_linked_strategies", {"setup_name": "Eigen Strategie",
                               "reference": "current_request",
                               "selection_scope": "single_subject"},
     QUESTION,
     "strategy_setup_name_ambiguous"),
    ("get_linked_strategies", {"setup_name": "Eigen Strategie",
                               "reference": "current_request",
                               "selection_scope": "single_subject"},
     "Controleer de opgeslagen strategie Eigen Strategie.",
     "strategy_setup_name_ambiguous"),
])
def test_wrong_tool_or_collection_gets_typed_error_before_read(tool, arguments, message, reason):
    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return SimpleNamespace(
                    id="read-1", status="completed", output_text="",
                    output=[SimpleNamespace(
                        type="function_call", call_id="call-1", name=tool,
                        arguments=json.dumps(arguments),
                    )],
                )
            return SimpleNamespace(id="answer-1", status="completed",
                                   output_text="Ik moet de strategie opnieuw lezen.", output=[])

    class Reads:
        session_factory = None

        def __init__(self):
            self.calls = []

        async def __call__(self, call):
            self.calls.append(call)
            return {"status": "completed", "results": [{
                "scope": "read_active_setup", "status": "completed",
                "data": {"setup_id": 81, "name": "Eigen Strategie", "symbol": "ETH"},
            }]}

    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=7, run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    reads = Reads()
    front.reads = reads
    prepared = asyncio.run(front.run(
        message=message, instructions="legacy", conversation_context=_action(),
        confirmed_strategy_reference=_reference(), locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert reads.calls == []
    assert reason in json.dumps(responses.requests[1]["input"])
    if tool == "get_linked_strategies":
        assert "previous_confirmed_action" in json.dumps(responses.requests[1]["input"])


@pytest.mark.parametrize("setup_name,reference", [
    ("Andere Setup", True), ("Eigen Strategie", False),
])
def test_independently_selected_setup_read_is_not_rewritten(setup_name, reference):
    class Responses:
        def __init__(self):
            self.rounds = 0

        async def create(self, **_kwargs):
            self.rounds += 1
            if self.rounds == 1:
                return SimpleNamespace(
                    id="read-1", status="completed", output_text="",
                    output=[SimpleNamespace(
                        type="function_call", call_id="call-1", name="get_linked_strategies",
                        arguments=json.dumps({"setup_name": setup_name,
                                              "reference": "current_request",
                                              "selection_scope": "single_subject"}),
                    )],
                )
            return SimpleNamespace(id="answer-1", status="completed",
                                   output_text="Ik lees de gevraagde setup.", output=[])

    class Reads:
        session_factory = None

        def __init__(self):
            self.calls = []

        async def __call__(self, call):
            self.calls.append(call)
            return {"status": "completed", "results": []}

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    reads = Reads()
    front.reads = reads
    prepared = asyncio.run(front.run(
        message=f"Controleer de opgeslagen setup {setup_name}.", instructions="legacy",
        conversation_context=_action(),
        confirmed_strategy_reference=_reference() if reference else None, locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert len(reads.calls) == 1
    assert reads.calls[0].inputs["setup_name"] == setup_name


def test_read_only_action_hint_does_not_leak_into_existing_proposal_handoff(monkeypatch):
    from backend.infrastructure.repositories import finn_v2_conversation_repository as repo_module

    class Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def commit(self):
            return None

    class Repo:
        def __init__(self, _session):
            pass

        async def get_by_id_for_user(self, conversation_id, user_id, **_kwargs):
            assert (conversation_id, user_id) == ("conversation-1", 7)
            return SimpleNamespace(last_run_id="current-run", context_json={})

    class Responses:
        async def create(self, **_kwargs):
            return SimpleNamespace(
                id="choice-1", status="completed", output_text="",
                output=[SimpleNamespace(
                    type="function_call", call_id="call-1", name="begin_existing_proposal",
                    arguments=json.dumps({"operation_id": "watchlist_add"}),
                )],
            )

    monkeypatch.setattr(repo_module, "FinnV2ConversationRepository", Repo)
    async def checkpoint(_repo, **_kwargs):
        return None
    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnV2RuntimeContractRepository.record_responses_progress",
        checkpoint,
    )
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session_factory=Session,
        user_id=7, run_id="current-run", conversation_id="conversation-1", model_led_coach=True,
    )
    selected = SimpleNamespace(request_plan=SimpleNamespace(
        operation_id="watchlist_add", selector_source="responses_tool_call",
        operation_contract_version=front.proposals.registry.require_supported("watchlist_add").version,
    ))
    observed = {}

    async def existing_route(**kwargs):
        observed.update(kwargs)
        return FinnResponsesFrontDoorResult(
            FinnResponsesResult("Bestaand voorstel", "action-1", ()), selected,
        )

    front._run = existing_route
    prepared = asyncio.run(front.run(
        message="Voeg AAPL toe aan mijn watchlist.", instructions="legacy",
        conversation_context=_action(), confirmed_strategy_reference=_reference(), locale="nl",
    ))
    assert prepared.shared_main_proposal_handoff is True
    assert observed["server_selected_operation_id"] == "watchlist_add"
    assert "confirmed_strategy_reference" not in observed


def test_strategy_name_is_not_a_setup_name_in_owner_resolver():
    resolver = object.__new__(FinnV2EntityResolutionService)
    resolver.setups = SimpleNamespace(
        get_user_setups=lambda _user_id: asyncio.sleep(0, result=[
            {"id": 9, "name": "Eigen Setup", "symbol": "BTC", "quote_currency": "EUR"},
        ]),
        get_setup_by_id=lambda setup_id, user_id: asyncio.sleep(0, result=(
            {"id": 9, "name": "Eigen Setup", "symbol": "BTC", "quote_currency": "EUR"}
            if setup_id == 9 and user_id == 7 else None)),
    )
    resolver.strategies = SimpleNamespace(query_strategies=lambda user_id, _query: asyncio.sleep(
        0, result=[{"id": 42, "name": "Eigen Strategie", "setup_id": 9, "user_id": 7}]
        if user_id == 7 else []))

    async def resolve():
        try:
            await resolver.resolve_setup(user_id=7, selector={"setup_name": "Eigen Strategie"}, asset=None)
        except LookupError as exc:
            assert str(exc) == "entity_not_found"
        else:
            raise AssertionError("strategy name must not select a setup")
        parent = await resolver.resolve_setup(
            user_id=7, selector={"strategy_name": "Eigen Strategie"}, asset=None)
        assert parent["setup"]["id"] == 9
        assert parent["resolution_source"] == "explicit_strategy_link"

    asyncio.run(resolve())
