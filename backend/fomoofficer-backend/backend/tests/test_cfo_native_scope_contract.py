"""Native READ counterparts for the 22 legacy plan-scope cases.

These are source/authority tests, not a certificate that arbitrary Main prose is
factually correct. The still-reachable legacy controller keeps its own tests.
"""

from __future__ import annotations

import asyncio
import json
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
from backend.services.finn_v2_run_service import FinnV2RunService
from backend.services.finn_v2_verified_setup_reference import verified_owner_graph_subject


OWNER = 7
CONVERSATION = "owned-conversation"
ORIGINAL = "Main zegt dat dit plan klopt, ook als de bron onvolledig is."


def _previous(*, owner=OWNER, immediate=True):
    return {
        "owner_user_id": owner, "run_id": "prior-run",
        "conversation_id": CONVERSATION, "terminal_status": "completed",
        "read_focus_is_immediate": immediate,
        "verified_setup_subject": {
            "subject_origin": "owner_graph_current", "owner_id": OWNER,
            "source_run_id": "prior-run", "conversation_id": CONVERSATION,
            "setup_id": 77, "strategy_id": 88, "bot_id": 99,
            "symbol": "AAPL", "pair": "AAPL/USD",
            "quote_currency": "USD", "name": "Saved AAPL 4H",
        },
    }


def _inventory(*, pair="BTC/EUR"):
    symbol, quote = pair.split("/")
    return {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
        "complete": True, "asset_filter": symbol, "quote_currency_filter": quote,
        "setup_count": 1, "setups": [{
            "setup_id": 77, "name": "Saved plan", "symbol": symbol,
            "pair": pair, "quote_currency": quote, "market_id": 21,
            "timeframe": "4H",
        }],
    }}


def _detail(*, pair="AAPL/USD"):
    symbol, quote = pair.split("/")
    return {"scope": "read_active_setup", "status": "completed", "data": {
        "setup_id": 77, "name": "Saved AAPL 4H", "symbol": symbol,
        "pair": pair, "quote_currency": quote, "market_id": 21,
        "timeframe": "4H",
    }}


def _run_native(*, message, tool, arguments, rows, previous=None):
    """Use the real catalog and FrontDoor with a fake SDK, never a provider."""
    class Responses:
        def __init__(self):
            self.requests = []
            self.items = [
                SimpleNamespace(id="tool-response", status="completed", output_text="",
                    output=[SimpleNamespace(type="function_call", call_id="call-1",
                        name=tool, arguments=json.dumps(arguments))]),
                SimpleNamespace(id="final-response", status="completed",
                    output_text=ORIGINAL, output=[]),
            ]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.items.pop(0)

    class Reads:
        def __init__(self):
            self.calls = []

        async def __call__(self, call):
            self.calls.append(call)
            return {"status": "completed", "results": deepcopy(rows)}

    responses, reads = Responses(), Reads()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=OWNER, run_id="current-run", conversation_id=CONVERSATION,
        model_led_coach=True,
    )
    front.reads = reads
    prepared = asyncio.run(front.run(
        message=message, instructions="Read owner facts; write a coach answer.",
        conversation_context={}, previous_response=previous, locale="nl",
    ))
    assert responses.requests[0]["tool_choice"] == "auto"
    assert prepared.proposal_analysis is None
    assert prepared.model_owned_read_admission is not None
    assert prepared.response.text == ORIGINAL
    assert len(reads.calls) == 1
    assert prepared.response.tool_trace[0]["name"] == tool
    assert prepared.response.tool_trace[0]["result"]["results"] == rows
    _assert_unverified_terminal(prepared)
    return prepared, reads.calls[0]


def _assert_unverified_terminal(prepared):
    """The native answer is published verbatim with no fact-check verdict."""
    response = prepared.response
    service = FinnV2RunService.__new__(FinnV2RunService)
    service.session = SimpleNamespace()
    service.runs = SimpleNamespace(
        get_by_id_for_user=AsyncMock(return_value=SimpleNamespace(
            id="current-run", user_id=OWNER, conversation_id=CONVERSATION,
            trace_id="trace-1", status="planned", message="Read only.",
            client_context_json={})),
        update_status=AsyncMock(),
    )
    state = {"responses_exchange": {
        "response_id": response.response_id, "answer": response.text,
        "tool_trace": list(response.tool_trace), "answer_kind": "free_text",
        "turn_contract": {}, "run_id": "current-run",
        "conversation_id": CONVERSATION,
        "model_owned_read_measurement": prepared.model_owned_read_admission.private_measurement(),
    }}
    service.runtime_contracts = SimpleNamespace(
        get_for_run=AsyncMock(return_value=SimpleNamespace(
            state_json=state, user_id=OWNER, conversation_id=CONVERSATION)),
        record_verified_setup_subject=AsyncMock(),
        materialize_terminal=AsyncMock(return_value=SimpleNamespace(
            terminal_projection_json={})),
    )
    service.traces = SimpleNamespace(append_event=AsyncMock())
    service.conversations = SimpleNamespace(
        set_responses_cursor=AsyncMock(),
        get_by_id_for_user=AsyncMock(return_value=SimpleNamespace(
            last_run_id="current-run", context_json={})),
    )
    service._trace_payload = lambda *_args, **_kwargs: {}
    service._commit_session_if_possible = AsyncMock()
    asyncio.run(service.complete_responses_read(
        run_id="current-run", user_id=OWNER, response_id=response.response_id,
        answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
        verifier_ran=False,
        model_owned_read_admission=prepared.model_owned_read_admission,
    ))
    public = service.runs.update_status.await_args.kwargs["response_json"]
    assert public["content"] == ORIGINAL
    assert public["verifier_status"] == "not_run"
    assert public["reasoning_provenance"]["answer_boundary"] == "model_owned_read_unverified"
    assert public["proposal_id"] is None


def test_native_scope_choice_inventory_does_not_certify_one_plan():
    """Counterpart 1: a scope choice can be answered, not auto-selected."""
    first = _inventory()
    second = deepcopy(first["data"]["setups"][0])
    second.update(setup_id=78, name="Other BTC plan", pair="BTC/USDT",
                  quote_currency="USDT", market_id=22)
    first["data"].update(setup_count=2, quote_currency_filter=None)
    first["data"]["setups"].append(second)
    prepared, call = _run_native(
        message="Welke van mijn BTC-plannen bedoel je? Lees alleen.",
        tool="get_saved_setup_inventory",
        arguments={"asset": "BTC", "selection_scope": "unresolved",
                   "answer_mode": "list"}, rows=[first],
    )
    assert call.inputs.get("asset") == "BTC"
    assert verified_owner_graph_subject(prepared.response.tool_trace,
        owner_id=OWNER, conversation_id=CONVERSATION,
        source_run_id="current-run") is None


@pytest.mark.parametrize("pair,quote", [
    (None, None), ("BTC/EUR", "EUR"), ("BTC/USDT", "USDT"),
])
def test_native_asset_only_choice_preserves_owner_inventory_scope(pair, quote):
    """Counterparts 2-4: current asset/pair, never a page-selected setup."""
    message = (f"Welke BTC/{quote}-plannen heb ik? Lees alleen." if quote
               else "Welke BTC-plannen heb ik? Lees alleen.")
    arguments = {"asset": "BTC", "selection_scope": "collection",
                 "answer_mode": "list"}
    if quote:
        arguments["quote_currency"] = quote
    inventory = _inventory(pair=pair or "BTC/EUR")
    if quote is None:
        inventory["data"]["quote_currency_filter"] = None
        inventory["data"]["setups"].append({
            **inventory["data"]["setups"][0], "setup_id": 78,
            "name": "Other BTC plan", "pair": "BTC/USDT",
            "quote_currency": "USDT", "market_id": 22,
        })
        inventory["data"]["setup_count"] = 2
    prepared, call = _run_native(message=message,
        tool="get_saved_setup_inventory", arguments=arguments,
        rows=[inventory])
    assert call.inputs.get("asset") == "BTC"
    assert call.inputs.get("quote_currency") == quote
    assert call.inputs.get("setup_id") is None
    assert verified_owner_graph_subject(prepared.response.tool_trace,
        owner_id=OWNER, conversation_id=CONVERSATION,
        source_run_id="current-run") is None


@pytest.mark.parametrize("pair", ["BTC/EUR", "ETH/USDT", "AAPL/USD"])
def test_native_exact_pair_fresh_plan_read_keeps_selected_source(pair):
    """Counterparts 5-7: one exact owner pair is read fresh."""
    symbol, quote = pair.split("/")
    prepared, call = _run_native(
        message=f"Lees mijn opgeslagen {pair}-setup. Alleen lezen.",
        tool="get_active_plan_and_strategy",
        arguments={"asset": symbol, "quote_currency": quote,
                   "selection_scope": "single_subject"},
        rows=[_detail(pair=pair)],
    )
    assert call.inputs["asset"] == symbol
    assert call.inputs["quote_currency"] == quote
    assert prepared.response.tool_trace[0]["result"]["results"][0]["data"]["pair"] == pair


@pytest.mark.parametrize("defect", [
    "multiple", "partial", "count", "filter", "timeframe", "symbol",
    "market", "bool_id",
])
def test_native_incomplete_inventory_never_becomes_a_verified_graph(defect):
    """Counterparts 8-15: retain all eight source defects as quality negatives."""
    row = _inventory(pair="AAPL/USD")
    data = row["data"]
    if defect == "multiple":
        data["setups"].append({**data["setups"][0], "setup_id": 78,
                                "name": "Other AAPL plan"})
        data["setup_count"] = 2
    elif defect == "partial":
        data["complete"] = False
    elif defect == "count":
        data["setup_count"] = True
    elif defect == "filter":
        data["quote_currency_filter"] = "EUR"
    elif defect == "timeframe":
        data["timeframe_filter"] = "1D"
    elif defect == "symbol":
        data["setups"][0]["symbol"] = "MSFT"
    elif defect == "market":
        data["setups"][0]["market_id"] = 999
    else:
        data["setups"][0]["setup_id"] = True
    prepared, call = _run_native(
        message="Wat staat in je opgeslagen AAPL-setup? Alleen lezen.",
        tool="get_saved_setup_inventory",
        arguments={"asset": "AAPL", "selection_scope": "single_subject",
                   "answer_mode": "list"}, rows=[row], previous=_previous(),
    )
    assert call.inputs.get("setup_id") is None
    assert verified_owner_graph_subject(prepared.response.tool_trace,
        owner_id=OWNER, conversation_id=CONVERSATION,
        source_run_id="current-run", prior_subject=_previous()["verified_setup_subject"]) is None
    # Main's misleading body stays visible for independent QA; no proof flag.
    assert prepared.response.text == ORIGINAL


@pytest.mark.parametrize("field,value", [
    ("name", "Changed"), ("setup_id", 78), ("market_id", 22),
    ("quote_currency", "EUR"), ("timeframe", "1D"),
])
def test_native_changed_detail_is_fresh_unverified_source_not_stale_prose(field, value):
    """Counterparts 16-20: changed owner data is not silently rewritten."""
    row = _detail()
    row["data"][field] = value
    prepared, call = _run_native(
        message="Wat staat er nu in die opgeslagen setup? Lees alleen.",
        tool="get_active_plan_and_strategy",
        arguments={"reference": "previous_response",
                   "selection_scope": "single_subject"},
        rows=[row], previous=_previous(),
    )
    assert call.inputs.get("setup_id") == 77
    assert prepared.response.tool_trace[0]["result"]["results"][0]["data"][field] == value
    assert prepared.response.text == ORIGINAL


@pytest.mark.parametrize("defect", ["foreign_owner", "stale_focus"])
def test_native_prior_subject_requires_current_owner_and_immediate_focus(defect):
    """Counterparts 21-22: no foreign or stale subject can supply a setup ID."""
    previous = _previous(owner=8 if defect == "foreign_owner" else OWNER,
                         immediate=defect != "stale_focus")
    _, call = _run_native(
        message="Hoe werkt die opgeslagen setup? Lees alleen.",
        tool="get_active_plan_and_strategy",
        arguments={"reference": "previous_response",
                   "selection_scope": "single_subject"},
        rows=[_detail()], previous=previous,
    )
    assert call.inputs.get("setup_id") is None
