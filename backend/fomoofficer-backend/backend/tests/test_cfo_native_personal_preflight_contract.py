"""Native counterparts for the personal preflight controller's 32 cases.

These tests preserve owner/source and action boundaries. A verbatim, unverified
Main answer is observable, not a certificate that its prose is correct.
"""

from __future__ import annotations

import asyncio
import json
from copy import deepcopy
from dataclasses import dataclass
from itertools import product
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_run_service import FinnV2RunService
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_verified_setup_reference import verified_owner_graph_subject


OWNER = 7
CONVERSATION = "owned-personal-conversation"
BTC = "BTC/USDT"
PORTFOLIO_QUESTION = (
    "Hoe staat mijn BTC/USDT-portefeuille ervoor en wat zegt dat voor "
    "mijn BTC/USDT-tradeplan? Lees alleen."
)
STYLE_QUESTION = (
    "Wat past bij mijn handelsstijl als ik nu mijn BTC/USDT-plan en "
    "mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets."
)


@dataclass(frozen=True)
class Call:
    name: str
    arguments: dict
    rows: tuple[dict, ...]
    status: str = "completed"


@dataclass(frozen=True)
class Case:
    family: str
    message: str
    calls: tuple[Call, ...]
    answer: str
    previous: dict | None = None
    context: dict | None = None
    expected_pair: str | None = None
    expected_setup: str | None = None
    absent_setup: str | None = None
    no_graph: bool = False


def _asset(symbol="BTC", quote="USDT", *, market=10):
    return {"scope": "read_active_asset", "status": "completed", "data": {
        "symbol": symbol, "asset_class": "crypto" if symbol == "BTC" else
        ("stock" if symbol == "AAPL" else "etf"),
        "pair": f"{symbol}/{quote}" if market is not None else None,
        "quote_currency": quote, "market_id": market,
    }}


def _setup(name="QA Smart DCA Grens", setup_id=2, symbol="BTC", quote="USDT", *, market=10):
    return {"setup_id": setup_id, "name": name, "symbol": symbol,
            "pair": f"{symbol}/{quote}", "quote_currency": quote,
            "market_id": market}


def _inventory(setups, *, symbol="BTC", quote="USDT", complete=True):
    return {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
        "asset_filter": symbol, "quote_currency_filter": quote,
        "complete": complete, "setup_count": len(setups), "setups": setups,
    }}


def _portfolio(*, available=True):
    if not available:
        return {"scope": "read_portfolio", "status": "unavailable", "asset": None,
                "data": None, "reason": "source_timeout"}
    return {"scope": "read_portfolio", "status": "completed", "asset": None,
            "data": {"environment": "paper", "valuation_status": "available",
                     "covered_scopes": ["paper_bot_portfolio_valuation"],
                     "global": {"currency": "EUR", "cash_balance": 10000,
                                "invested_value": 0, "current_position_value": 0},
                     "bots": [{"bot_id": 9, "setup_id": 3,
                               "name": "Andere BTC-bot", "symbol": "BTC",
                               "is_live": False, "paper_cash_eur": 500}]}}


def _profile():
    return {"scope": "read_profile", "status": "completed", "data": {
        "has_profile": True, "trader_profile": {
            "trader_types": ["swing_trader", "dca_investor"],
            "primary_timeframes": ["4h", "1d"],
            "risk_profiles": ["balanced"],
            "behavior_flags": ["fomo", "overtrades"],
        },
    }}


def _plan_call(*, name, setup_id, symbol="BTC", quote="USDT", market=10,
               portfolio_available=True, profile=False):
    setup = _setup(name, setup_id, symbol, quote, market=market)
    rows = [{"scope": "read_active_setup", "status": "completed", "data": setup},
            {"scope": "read_linked_strategy", "status": "completed", "data": {
                "strategy_id": setup_id + 100, "setup_id": setup_id,
                "name": name + " strategy", "symbol": symbol,
                "pair": f"{symbol}/{quote}", "quote_currency": quote,
                "dca_base_amount_eur": 100,
            }}]
    return Call("get_active_plan_and_strategy",
                {"asset": symbol, "quote_currency": quote,
                 "setup_name": name, "selection_scope": "single_subject"},
                tuple(rows))


def _choice_context(original, names):
    return {"responses_clarification": {
        "reason": "portfolio_plan_choice", "original_message": original,
        "choices": list(names),
    }}


def _cases():
    cases = []
    names = ("Long term DCA BTC", "QA Smart DCA Grens")
    setups = [_setup(names[0], 1), _setup(names[1], 2)]
    mixed = (
        PORTFOLIO_QUESTION,
        "Hoe staat mijn BTC/USDT-portefeuille en bot ervoor en wat zegt dat voor mijn BTC/USDT-tradeplan? Lees alleen.",
        STYLE_QUESTION,
    )
    for index, message in enumerate(mixed):
        rows = (_inventory(deepcopy(setups)),)
        personal_rows = (_portfolio(), _profile()) if index == 2 else (_portfolio(),)
        cases.append(Case("mixed-pair-%s" % index, message,
            (Call("get_saved_setup_inventory",
                  {"asset": "BTC", "quote_currency": "USDT", "answer_mode": "list",
                   "selection_scope": "collection"}, rows),
             Call("get_profile_portfolio_and_bots", {"environment": "paper"},
                  personal_rows)),
            "Ik zie twee BTC/USDT-plannen en kan geen bot aan een gekozen plan koppelen.",
            expected_pair=BTC, no_graph=True))

    cases.append(Case("incomplete-inventory", PORTFOLIO_QUESTION,
        (Call("get_saved_setup_inventory",
              {"asset": "BTC", "quote_currency": "USDT", "answer_mode": "list",
               "selection_scope": "collection"},
              (_inventory([], complete=False),), "partial"),),
        "De setupinventaris is onvolledig; ik kan het plan niet kiezen.",
        expected_pair=BTC, no_graph=True))
    for index, other in enumerate((
        _setup("Second plan", 2),
        {**_setup("Legacy plan", 2), "quote_currency": None, "market_id": None},
    )):
        cases.append(Case("unresolved-plan-%s" % index, PORTFOLIO_QUESTION,
            (Call("get_saved_setup_inventory",
                  {"asset": "BTC", "quote_currency": "USDT", "answer_mode": "list",
                   "selection_scope": "collection"},
                  (_inventory([_setup("First plan", 1), other]),)),),
            "Er zijn meerdere plannen; welk opgeslagen plan bedoel je?",
            expected_pair=BTC, no_graph=True))

    for index, (original, with_profile) in enumerate(((PORTFOLIO_QUESTION, False),
                                                       (STYLE_QUESTION, True))):
        rows = (_inventory(deepcopy(setups)),)
        calls = (Call("get_saved_setup_inventory",
                      {"asset": "BTC", "quote_currency": "USDT",
                       "answer_mode": "list", "selection_scope": "collection"}, rows),
                 _plan_call(name=names[1], setup_id=2, profile=with_profile),
                 Call("get_profile_portfolio_and_bots", {"environment": "paper"},
                      (_portfolio(), _profile()) if with_profile else (_portfolio(),)))
        cases.append(Case("named-resume-%s" % index, names[1], calls,
            "Ik bespreek QA Smart DCA Grens; het andere plan is niet geselecteerd.",
            context=_choice_context(original, names), expected_pair=BTC,
            expected_setup=names[1], absent_setup=names[0]))

    choice_names = {1: "Test Smart BTC", 2: "QA Smart DCA Grens 25 nov"}
    for setup_id, first_available, second_available, with_profile in product(
        (1, 2), (False, True), (False, True), (False, True)
    ):
        name = choice_names[setup_id]
        original = STYLE_QUESTION if with_profile else PORTFOLIO_QUESTION
        inventory_rows = (_inventory([_setup(choice_names[1], 1),
                                      _setup(choice_names[2], 2)]),)
        answer = (f"{name} is het genoemde plan. " +
                  ("De Paper-portefeuille heeft EUR 10000 kas. " if first_available or second_available
                   else "De Paper-portefeuille is nu niet beschikbaar. ") +
                  ("Mijn profiel noemt swing trader en FOMO." if with_profile else
                   "Mijn stijlprofiel is niet gelezen."))
        cases.append(Case(
            f"short-choice-{setup_id}-{int(first_available)}-{int(second_available)}-{int(with_profile)}",
            name,
            (Call("get_saved_setup_inventory",
                  {"asset": "BTC", "quote_currency": "USDT", "answer_mode": "list",
                   "selection_scope": "collection"}, inventory_rows),
             Call("get_portfolio_and_exposure", {"environment": "paper"},
                  (_portfolio(available=first_available),),
                  "completed" if first_available else "partial"),
             _plan_call(name=name, setup_id=setup_id,
                        portfolio_available=second_available, profile=with_profile),
             Call("get_portfolio_and_exposure", {"environment": "paper"},
                  (_portfolio(available=second_available),),
                  "completed" if second_available else "partial"),
             *((Call("get_my_profile_and_risk_style", {}, (_profile(),)),)
               if with_profile else ())),
            answer, context=_choice_context(original, tuple(choice_names.values())),
            expected_pair=BTC, expected_setup=name,
            absent_setup=choice_names[3 - setup_id]))

    cases.append(Case("style-plan-choice", STYLE_QUESTION,
        (Call("get_saved_setup_inventory",
              {"asset": "BTC", "quote_currency": "USDT", "answer_mode": "list",
               "selection_scope": "single_subject"},
              (_inventory([_setup("QA Smart DCA Grens 25 nov", 2)]),)),
         Call("get_profile_portfolio_and_bots", {"environment": "paper"},
              (_profile(), _portfolio()))),
        "Mijn swingstijl en FOMO staan in mijn profiel; QA Smart DCA Grens 25 nov is het plan.",
        expected_pair=BTC, expected_setup="QA Smart DCA Grens 25 nov",
        absent_setup="Andere BTC-bot"))

    for symbol, count in product(("AAPL", "SPY"), (1, 2)):
        market_rows = [_setup(f"QA {symbol} Plan {n}", n, symbol, "USD", market=None)
                       for n in range(1, count + 1)]
        question = (f"Wat past bij mijn handelsstijl als ik nu mijn {symbol}/USD-plan "
                    "en mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets.")
        cases.append(Case(f"stock-style-{symbol}-{count}", question,
            (Call("get_saved_setup_inventory",
                  {"asset": symbol, "quote_currency": "USD", "answer_mode": "list",
                   "selection_scope": "collection" if count == 2 else "single_subject"},
                  (_inventory(market_rows, symbol=symbol, quote="USD"),)),
             Call("get_profile_portfolio_and_bots", {"environment": "paper"},
                  (_profile(), _portfolio()))),
            (f"Ik zie {count} opgeslagen {symbol}/USD-plan" +
             ("nen; kies er een." if count == 2 else "; mijn totale Paper-kas is EUR 10000.")),
            expected_pair=f"{symbol}/USD", expected_setup=market_rows[0]["name"] if count == 1 else None,
            no_graph=count == 2))

    spy_question = ("Wat past bij mijn handelsstijl als ik nu mijn SPY/USD-plan en "
                    "mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets.")
    cases.append(Case("missing-spy-plan", spy_question,
        (Call("get_saved_setup_inventory",
              {"asset": "SPY", "quote_currency": "USD", "answer_mode": "list",
               "selection_scope": "unresolved"},
              (_inventory([], symbol="SPY", quote="USD"),)),
         Call("get_profile_portfolio_and_bots", {"environment": "paper"},
              (_profile(), _portfolio()))),
        "Ik zie geen opgeslagen SPY/USD-plan; ik kan wel het profiel en Paper-kas bespreken.",
        expected_pair="SPY/USD", no_graph=True))

    cases.append(Case("negated-stock-plan",
        "Wat past bij mijn handelsstijl, niet mijn AAPL/USD-plan maar mijn totale Paper-portefeuille? Lees alleen; verander niets.",
        (Call("get_profile_portfolio_and_bots", {"environment": "paper"},
              (_profile(), _portfolio())),),
        "Ik baseer dit op mijn profiel en Paper-portefeuille, niet op het AAPL-plan.",
        absent_setup="QA AAPL Plan 1", no_graph=True))
    return cases


CASES = _cases()
assert len(CASES) == 31  # The 32nd case is the financial-action guard below.


def _publish_unverified(prepared, expected):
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
    assert public["content"] == expected
    assert public["verifier_status"] == "not_run"
    assert public["reasoning_provenance"]["answer_boundary"] == "model_owned_read_unverified"
    assert public["proposal_id"] is None


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.family)
def test_native_personal_preflight_source_and_publication(case):
    catalog = FinnResponsesToolCatalog()
    for selected in case.calls:
        # A fake result may be partial, but it may not invent scopes outside
        # the registered owner READ contract for the chosen tool.
        assert {row["scope"] for row in selected.rows} <= set(catalog.read_tools[selected.name])

    class Responses:
        def __init__(self):
            self.requests = []
            self.items = [
                SimpleNamespace(id=f"tool-{n}", status="completed", output_text="",
                    output=[SimpleNamespace(type="function_call", call_id=f"call-{n}",
                        name=call.name, arguments=json.dumps(call.arguments))])
                for n, call in enumerate(case.calls)
            ] + [SimpleNamespace(id="final-response", status="completed",
                                 output_text=case.answer, output=[])]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.items.pop(0)

    class Reads:
        def __init__(self):
            self.calls = []

        async def __call__(self, call):
            self.calls.append(call)
            index = len(self.calls) - 1
            selected = case.calls[index]
            return {"status": selected.status, "results": deepcopy(selected.rows)}

    responses, reads = Responses(), Reads()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=OWNER, run_id="current-run", conversation_id=CONVERSATION,
        model_led_coach=True,
    )
    front.reads = reads
    prepared = asyncio.run(front.run(
        message=case.message, instructions="Read owner facts; write a coach answer.",
        conversation_context=case.context or {}, previous_response=case.previous,
        locale="nl",
    ))
    assert responses.requests[0]["tool_choice"] == "auto"
    assert prepared.proposal_analysis is None
    assert prepared.model_owned_read_admission is not None
    assert len(reads.calls) == len(case.calls)
    assert [call.name for call in reads.calls] == [call.name for call in case.calls]
    assert all(not call.name.startswith(("create_", "place_", "activate_", "confirm_"))
               for call in reads.calls)
    assert prepared.response.text == case.answer
    assert len(prepared.response.tool_trace) == len(case.calls)
    for index, expected in enumerate(case.calls):
        actual = reads.calls[index]
        trace = prepared.response.tool_trace[index]
        assert trace["name"] == expected.name
        assert tuple(trace["result"]["results"]) == expected.rows
        if expected.arguments.get("asset"):
            assert actual.inputs.get("asset") == expected.arguments["asset"]
        if expected.arguments.get("quote_currency"):
            assert actual.inputs.get("quote_currency") == expected.arguments["quote_currency"]
        if expected.arguments.get("setup_name"):
            assert actual.inputs.get("setup_name") == expected.arguments["setup_name"]
    if case.expected_pair:
        symbol, quote = case.expected_pair.split("/")
        assert any(call.inputs.get("asset") == symbol for call in reads.calls)
        assert all(call.inputs.get("quote_currency") in (None, quote) for call in reads.calls)
    if case.expected_setup:
        assert any(call.inputs.get("setup_name") == case.expected_setup
                   for call in reads.calls) or any(
                       row.get("data", {}).get("setups", []) and any(
                           setup.get("name") == case.expected_setup
                           for setup in row["data"]["setups"])
                       for expected in case.calls for row in expected.rows)
    if case.no_graph:
        assert verified_owner_graph_subject(prepared.response.tool_trace,
            owner_id=OWNER, conversation_id=CONVERSATION,
            source_run_id="current-run") is None
    if case.absent_setup:
        assert case.absent_setup not in prepared.response.text
    if case.family.startswith("short-choice-"):
        _, _, selected_id, first, second, style = case.family.split("-")
        assert selected_id in {"1", "2"}
        assert len(reads.calls) == (5 if style == "1" else 4)
        portfolio_rows = [row for selected in case.calls for row in selected.rows
                          if row["scope"] == "read_portfolio"]
        assert [row["status"] == "completed" for row in portfolio_rows] == [
            first == "1", second == "1",
        ]
        assert any(row["scope"] == "read_linked_strategy" and
                   row["data"]["setup_id"] == int(selected_id)
                   for row in case.calls[2].rows)
        if first == "1" or second == "1":
            assert "EUR 10000 kas" in prepared.response.text
            assert "500" not in prepared.response.text
        else:
            assert "EUR 10000 kas" not in prepared.response.text
    if case.family.startswith("stock-style-"):
        assert all(setup["quote_currency"] == "USD"
                   for selected in case.calls for row in selected.rows
                   if row["scope"] == "read_saved_setup_inventory"
                   for setup in row["data"]["setups"])
    _publish_unverified(prepared, case.answer)


def test_native_unlisted_choice_financial_command_never_calls_main_or_read():
    """An unlisted reply reaches Main without gaining an execution tool."""
    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return SimpleNamespace(id="main-no-order", status="completed", output=[],
                                   output_text="Een order vraagt een apart voorstel en bevestiging.")

    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=OWNER, run_id="current-run", conversation_id=CONVERSATION,
        model_led_coach=True,
    )
    front.reads = AsyncMock()
    result = asyncio.run(front.run(
        message="Koop nu BTC", instructions="", verified_asset=None,
        conversation_context=_choice_context(PORTFOLIO_QUESTION,
            ("Long term DCA BTC", "QA Smart DCA Grens")),
        resuming_clarification=True,
    ))
    assert len(responses.requests) == 1
    assert responses.requests[0]["input"][-1]["content"] == "Koop nu BTC"
    assert all("execute" not in str(tool.get("name", ""))
               for tool in responses.requests[0]["tools"])
    front.reads.assert_not_awaited()
    assert result.model_owned_read_admission is not None
    assert result.proposal_analysis is None
