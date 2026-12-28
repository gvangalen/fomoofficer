import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_responses_front_door import (
    FinnResponsesFrontDoor, _personal_asset_market_scope,
    _personal_asset_outlook_request,
)
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.services.finn_v2_run_service import _responses_clarification_original_message
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_personal_asset_outlook_answer import render_personal_asset_outlook_answer


def _owner_rows(*pairs):
    return [
        {"scope": "read_profile", "status": "completed", "data": {
            "has_profile": True, "trader_profile": {"asset_focus": ["bitcoin"]},
        }},
        {"scope": "read_portfolio", "status": "completed", "asset": None,
         "data": {"global": {"cash_balance": 1000, "invested_value": 0}}},
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
            "complete": True, "setups": [
                {"setup_id": number, "symbol": "BTC", "market_id": number,
                 "quote_currency": quote, "pair": f"BTC/{quote}"}
                for number, quote in enumerate(pairs, 1)
            ],
        }},
        {"scope": "read_watchlist", "status": "completed", "data": {
            "symbols": [{"symbol": "BTC", "market_id": number,
                         "quote_currency": quote, "pair": f"BTC/{quote}"}
                        for number, quote in enumerate(pairs, 1)],
        }},
    ]


def _native_source_inputs(call):
    """Keep the explicit asset guard separate from the public tool selector."""
    selector = dict(call.inputs)
    preserved = selector.pop("_native_read_selected_asset")
    assert preserved == selector["asset"]
    return selector


def test_personal_outlook_keeps_other_pair_plan_and_dated_sources_separate():
    rows = _owner_rows("EUR")
    rows[2]["data"]["setups"][0]["name"] = "Wekelijkse BTC DCA"
    rows[1]["data"] = {
        "environment": "paper", "global": {"cash_balance": 1000, "invested_value": 0},
    }
    rows.extend([
        {"scope": "read_review_history", "status": "completed", "data": {
            "closed_trades": [{"symbol": "BTC/USDT", "confirmed_lesson": {
                "lesson_text": "Wacht op de bevestiging.",
                "confirmed_at": "2026-11-26T18:00:00+00:00",
                "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
            }}],
        }},
        {"scope": "read_asset_scores", "status": "completed", "data": {
            "symbol": "BTC", "pair": "BTC/USDT", "source_status": "available",
            "benchmark_score": 42.7, "as_of": "2026-11-27",
        }},
        {"scope": "read_market_snapshot", "status": "completed", "data": {
            "symbol": "BTC", "pair": "BTC/USDT", "quote_currency": "USDT",
            "price": 91420.5, "source_observed_at_utc": "2026-11-27T18:00:00+00:00",
        }},
    ])
    trace = ({"name": "get_personal_asset_outlook", "result": {
        "personal_asset_scope": {"asset": "BTC", "pair": "BTC/USDT", "market_scope": "exact"},
        "results": rows,
    }},)
    text = render_personal_asset_outlook_answer(
        trace, asset="BTC", locale="nl", user_time_zone="Europe/Amsterdam",
    )
    assert "geen opgeslagen setup voor BTC/USDT" in text
    assert "BTC-plan voor BTC/EUR" in text
    assert "42,7/100 (score van 27-11-2026)" in text
    assert "91420,50 USDT (bronmoment 27-11-2026 19:00 CET)" in text
    assert "€0,00 belegd" in text and "€1000,00 kas" in text
    assert "eigen bevestigde trade-reflectie" in text
    assert "Wacht op de bevestiging" in text
    assert "swing-setup, gewone DCA en Smart DCA" in text
    assert "koopsein" not in text and "verouderd" not in text


def test_personal_outlook_does_not_borrow_other_market_score_or_quote():
    rows = _owner_rows("EUR")
    rows.extend([
        {"scope": "read_asset_scores", "status": "completed", "data": {
            "symbol": "BTC", "pair": "BTC/EUR", "source_status": "available", "benchmark_score": 80,
            "as_of": "2026-11-27",
        }},
        {"scope": "read_market_snapshot", "status": "completed", "data": {
            "symbol": "BTC", "pair": "BTC/EUR", "quote_currency": "EUR", "price": 100000,
            "source_observed_at_utc": "2026-11-27T18:00:00+00:00",
        }},
    ])
    trace = ({"name": "get_personal_asset_outlook", "result": {
        "personal_asset_scope": {"asset": "BTC", "pair": "BTC/USDT", "market_scope": "exact"},
        "results": rows,
    }},)
    text = render_personal_asset_outlook_answer(trace, asset="BTC", locale="nl")
    assert "80/100" not in text and "100000" not in text
    assert "niet onderbouwd" in text and "niet beschikbaar" in text


def test_personal_outlook_keeps_stock_setup_on_its_catalog_market():
    rows = [
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
            "complete": True, "setups": [{"symbol": "AAPL", "pair": "AAPL/USD",
                                          "name": "AAPL swing", "setup_id": 4}],
        }},
        {"scope": "read_asset_scores", "status": "completed", "data": {
            "symbol": "AAPL", "quote_currency": "USD", "pair": None,
            "source_status": "available", "benchmark_score": 65, "as_of": "2026-11-27",
        }},
        {"scope": "read_market_snapshot", "status": "completed", "data": {
            "symbol": "AAPL", "quote_currency": "USD", "pair": None,
            "price": 341.92, "source_observed_at_utc": "2026-11-27T18:00:00+00:00",
        }},
    ]
    trace = ({"name": "get_personal_asset_outlook", "result": {
        "personal_asset_scope": {"asset": "AAPL", "pair": None, "market_scope": "asset"},
        "results": rows,
    }},)
    text = render_personal_asset_outlook_answer(
        trace, asset="AAPL", locale="nl", user_time_zone="Europe/Amsterdam",
    )
    assert "Je opgeslagen AAPL-setup is ‘AAPL swing’" in text
    assert "geen opgeslagen setup" not in text
    assert "65,0/100 (score van 27-11-2026)" in text
    assert "341,92 USD (bronmoment 27-11-2026 19:00 CET)" in text
    assert "voorwaarden van je AAPL-setup" in text
    rows[2]["data"]["quote_currency"] = "EUR"
    assert "341,92" not in render_personal_asset_outlook_answer(trace, asset="AAPL", locale="nl")


def test_personal_outlook_recognizes_stock_setup_without_trading_market_row():
    inventory = {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
        "complete": True, "setups": [{"symbol": "AAPL", "pair": None,
                                    "market_id": None, "quote_currency": None,
                                    "name": "AAPL swing", "setup_id": 4}],
    }}
    trace = ({"name": "get_personal_asset_outlook", "result": {
        "personal_asset_scope": {"asset": "AAPL", "pair": None, "market_scope": "asset"},
        "results": [inventory],
    }},)
    answer = render_personal_asset_outlook_answer(trace, asset="AAPL", locale="nl")
    assert "Je opgeslagen AAPL-setup is ‘AAPL swing’" in answer
    assert "geen opgeslagen setup" not in answer

    inventory["data"]["setups"][0]["quote_currency"] = "EUR"
    assert "Je opgeslagen AAPL-setup" not in render_personal_asset_outlook_answer(
        trace, asset="AAPL", locale="nl",
    )


def test_explicit_asset_lesson_question_answers_from_typed_owner_read():
    inventory = {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
        "complete": True, "setups": [{"symbol": "AAPL", "pair": None,
                                    "market_id": None, "quote_currency": None,
                                    "name": "AAPL swing", "setup_id": 4}],
    }}
    lessons = {"scope": "read_confirmed_lessons", "status": "completed", "data": {
        "lessons": [], "sample_count": 0, "has_more": False,
    }}
    trace = ({"name": "get_personal_asset_outlook", "result": {
        "personal_asset_scope": {"asset": "AAPL", "pair": None, "market_scope": "asset"},
        "results": [inventory, lessons],
    }},)
    question = "Wat vind je van AAPL op dit moment? Zijn er bevestigde actieve tradelessen over AAPL? Lees alleen."
    answer = render_personal_asset_outlook_answer(trace, asset="AAPL", message=question)
    assert "geen tradeles die ik aan AAPL kan koppelen" in answer
    assert "eerdere lessen zijn daarmee niet uitgesloten" in answer
    assert "geen tradeles" not in render_personal_asset_outlook_answer(
        trace, asset="AAPL", message="Wat vind je van AAPL op dit moment?",
    )

    lessons["status"] = "unavailable"
    assert "kan ik nu niet controleren" in render_personal_asset_outlook_answer(
        trace, asset="AAPL", message=question,
    )

    lessons["status"] = "completed"
    lessons["data"] = {"lessons": [{"symbol": "AAPL", "confirmed_lesson": {
        "lesson_text": "Wacht op mijn bevestiging.",
        "confirmed_at": "2026-12-01T10:00:00+00:00",
        "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
    }}]}
    answer = render_personal_asset_outlook_answer(trace, asset="AAPL", message=question)
    assert "Wacht op mijn bevestiging" in answer
    assert "geen tradeles" not in answer
    verified = asyncio.run(FinnResponsesAnswerVerifier(client=object()).verify(
        message=question,
        result=FinnResponsesResult(text=answer, response_id="verified-personal-lesson",
                                   tool_trace=trace, answer_kind="factual_source",
                                   model_led_coach=False),
        locale="nl",
    ))
    assert verified.status == "completed"


def test_explicit_lesson_question_does_not_deny_other_btc_pair_lesson():
    rows = _owner_rows("EUR", "USDT")
    rows.append({"scope": "read_confirmed_lessons", "status": "completed", "data": {
        "lessons": [{"symbol": "BTC/USDT", "confirmed_lesson": {
            "lesson_text": "Wacht op bevestiging in USDT.",
            "confirmed_at": "2026-12-01T10:00:00+00:00",
            "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
        }}], "sample_count": 1, "has_more": False,
    }})
    trace = ({"name": "get_personal_asset_outlook", "result": {
        "personal_asset_scope": {"asset": "BTC", "pair": "BTC/EUR", "market_scope": "exact"},
        "results": rows,
    }},)
    answer = render_personal_asset_outlook_answer(
        trace, asset="BTC", message="Wat vind je van BTC/EUR? Zijn er bevestigde tradelessen?",
    )
    assert "geen tradeles die ik aan BTC/EUR kan koppelen" in answer
    assert "geen tradeles over BTC" not in answer
    assert "Wacht op bevestiging in USDT" not in answer


def test_unavailable_lesson_read_names_only_selected_btc_pair():
    trace = ({"name": "get_personal_asset_outlook", "result": {
        "personal_asset_scope": {"asset": "BTC", "pair": "BTC/EUR", "market_scope": "exact"},
        "results": _owner_rows("EUR", "USDT"),
    }},)
    answer = render_personal_asset_outlook_answer(
        trace, asset="BTC", message="Zijn er bevestigde tradelessen over BTC/EUR?",
    )
    assert "Je bevestigde tradelessen over BTC/EUR kan ik nu niet controleren." in answer
    assert "tradelessen over BTC kan" not in answer


def test_personal_outlook_verifier_recomputes_pair_bound_answer():
    rows = _owner_rows("EUR")
    rows.extend([
        {"scope": "read_asset_scores", "status": "completed", "data": {
            "symbol": "BTC", "pair": "BTC/USDT", "source_status": "available", "benchmark_score": 42.7,
            "as_of": "2026-11-27",
        }},
        {"scope": "read_market_snapshot", "status": "completed", "data": {
            "symbol": "BTC", "pair": "BTC/USDT", "quote_currency": "USDT", "price": 91420.5,
            "source_observed_at_utc": "2026-11-27T18:00:00+00:00",
        }},
    ])
    trace = ({"name": "get_personal_asset_outlook", "result": {
        "personal_asset_scope": {"asset": "BTC", "pair": "BTC/USDT", "market_scope": "exact"},
        "results": rows,
    }},)
    text = render_personal_asset_outlook_answer(
        trace, asset="BTC", locale="nl", user_time_zone="Europe/Amsterdam",
    )
    answer = FinnResponsesResult(
        text=text, response_id="verified-personal", tool_trace=trace,
        answer_kind="factual_source", model_led_coach=True,
    )
    verifier = FinnResponsesAnswerVerifier(client=object())
    good = asyncio.run(verifier.verify(
        message="Wat vind je van BTC/USDT?", result=answer, locale="nl",
        user_time_zone="Europe/Amsterdam",
    ))
    assert good.status == "completed"
    bad = asyncio.run(verifier.verify(
        message="Wat vind je van BTC/USDT?",
        result=FinnResponsesResult(
            text=text + " Je BTC/USDT-plan koopt elke maandag.",
            response_id="verified-personal", tool_trace=trace,
            answer_kind="factual_source", model_led_coach=True,
        ), locale="nl", user_time_zone="Europe/Amsterdam",
    ))
    assert bad.status == "unavailable"


def test_native_explicit_pair_keeps_bad_model_claim_as_unverified_quality_witness(monkeypatch):
    async def loop_run(loop, **_kwargs):
        call = loop.catalog.validate("get_personal_asset_outlook", {"asset": "BTC"})
        read = await loop.executor(call)
        return FinnResponsesResult(
            text="Je BTC/USDT-plan is een wekelijkse DCA. De koers is nu 91.420 USDT.",
            response_id="unsafe-cross-pair", answer_kind="free_text", model_led_coach=True,
            tool_trace=({"name": call.name, "arguments": dict(call.inputs), "status": read["status"], "result": read},),
        )

    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run,
    )
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7, run_id="explicit-usdt",
        model_led_coach=True,
    )

    async def fake_read(call):
        if call.name == "get_personal_asset_outlook":
            rows = _owner_rows("EUR")
            rows[1]["data"] = {"environment": "paper", "valuation_status": "empty",
                               "global": {"cash_balance": None, "invested_value": None}}
            rows[2]["data"]["setups"][0]["name"] = "Wekelijkse BTC DCA"
            return {"status": "completed", "results": rows}
        return {"status": "completed", "results": [
            {"scope": "read_asset_scores", "status": "completed", "data": {
                "symbol": "BTC", "pair": "BTC/USDT", "source_status": "available",
                "benchmark_score": 42.7, "as_of": "2026-11-27",
            }},
            {"scope": "read_market_snapshot", "status": "completed", "data": {
                "symbol": "BTC", "pair": "BTC/USDT", "quote_currency": "USDT",
                "price": 91420.5, "source_observed_at_utc": "2026-11-27T18:00:00+00:00",
            }},
            {"scope": "read_setup_market_matches", "status": "completed", "data": {}},
        ]}

    front.reads = AsyncMock(side_effect=fake_read)
    output = asyncio.run(front.run(
        message="Wat vind je van BTC/USDT op dit moment?", instructions="",
        conversation_context={}, verified_asset=None,
        workspace_hints={"time_zone": "Europe/Amsterdam"},
    ))
    # The source contains an EUR plan, not proof for Main's USDT-plan claim.
    # Preserve this bad content witness; publishing it is not verification.
    assert output.response.answer_kind == "free_text"
    assert output.response.model_led_coach is True
    assert output.response.text == "Je BTC/USDT-plan is een wekelijkse DCA. De koers is nu 91.420 USDT."
    assert output.model_owned_read_admission is not None
    assert output.model_owned_read_admission.quality_outcome in {"unknown", "would_flag"}
    assert front.reads.await_count == 1
    assert _native_source_inputs(front.reads.await_args.args[0]) == {"asset": "BTC", "quote_currency": "USDT"}
    assert "_native_read_selected_asset" not in output.response.tool_trace[0]["arguments"]
    assert any("EUR" in str(row.get("data")) for row in output.response.tool_trace[0]["result"]["results"])


def test_open_asset_opinion_routes_only_open_read_only_questions():
    assert _personal_asset_outlook_request("Wat vind je van BTC op dit moment?", read_only=True)
    assert _personal_asset_outlook_request("What do you think about BTC today?", read_only=True)
    assert _personal_asset_outlook_request("Was hältst du von BTC/USDT?", read_only=True)
    assert not _personal_asset_outlook_request("Wat is RSI?", read_only=True)
    assert not _personal_asset_outlook_request("Wat vind je van mijn BTC/USDT-setup?", read_only=True)
    assert not _personal_asset_outlook_request("Wat vind je van de BTC-koers?", read_only=True)
    assert not _personal_asset_outlook_request("Wat vind je van BTC kopen?", read_only=False)
    assert not _personal_asset_outlook_request(
        "Wat vind je van BTC/EUR versus BTC/USDT?", read_only=True,
    )
    assert _personal_asset_outlook_request("Wat vind je van BTC/USD?", read_only=True)
    assert _personal_asset_outlook_request(
        "Wat vind je van BTC, maar niet BTC/USDT?", read_only=True,
    )
    assert _personal_asset_outlook_request(
        "Wat vind je van BTC? BTC/USDT wil ik niet.", read_only=True,
    )


def test_market_scope_requires_exact_pair_for_open_crypto_question():
    assert _personal_asset_market_scope(_owner_rows("USDT"), asset="BTC", explicit_pair=None) == (
        None, ("BTC/USDT",),
    )
    assert _personal_asset_market_scope(_owner_rows("EUR", "USDT"), asset="BTC", explicit_pair=None) == (
        None, ("BTC/EUR", "BTC/USDT"),
    )
    assert _personal_asset_market_scope(
        _owner_rows("EUR"), asset="BTC", explicit_pair=None,
        workspace_pair=("BTC", "USDT"),
    ) == (None, ("BTC/EUR", "BTC/USDT"))
    assert _personal_asset_market_scope(
        _owner_rows(), asset="BTC", explicit_pair=None,
        workspace_pair=("BTC", "USDT"),
    )[0] is None
    assert _personal_asset_market_scope(
        _owner_rows("EUR", "USDT"), asset="BTC", explicit_pair=("BTC", "EUR"),
    ) == (("BTC", "EUR"), ("BTC/EUR",))
    rows = _owner_rows("USDT")
    rows[2]["data"]["complete"] = False
    assert _personal_asset_market_scope(rows, asset="BTC", explicit_pair=None)[0] is None
    rows = _owner_rows("USDT")
    rows[3]["status"] = "unavailable"
    assert _personal_asset_market_scope(rows, asset="BTC", explicit_pair=None)[0] is None
    # Explicit but unsupported and multiple user pairs never become the one
    # pair saved in the account.
    assert _personal_asset_market_scope(
        _owner_rows("USDT"), asset="BTC", explicit_pair=None,
        pair_mentions=("BTC/USD",),
    ) == (None, ("BTC/USDT",))
    assert _personal_asset_market_scope(
        _owner_rows("USDT"), asset="BTC", explicit_pair=None,
        pair_mentions=("BTC/EUR", "BTC/USDT"),
    ) == (None, ("BTC/USDT",))
    assert _personal_asset_market_scope(
        _owner_rows("USDT"), asset="BTC", explicit_pair=None,
        excluded_pairs=("BTC/USDT",),
    ) == (None, ())
    assert _personal_asset_market_scope(
        _owner_rows("EUR", "USDT"), asset="BTC", explicit_pair=None,
        excluded_pairs=("BTC/USDT",),
    ) == (None, ("BTC/EUR",))
    assert _personal_asset_market_scope(
        _owner_rows("USDT"), asset="BTC", explicit_pair=("BTC", "EUR"),
        pair_mentions=("BTC/EUR",), excluded_pairs=("BTC/USDT",),
    ) == (("BTC", "EUR"), ("BTC/EUR",))


def test_personal_asset_tool_is_read_only_and_validates_quote():
    catalog = FinnResponsesToolCatalog()
    assert catalog.read_tools["get_personal_asset_outlook"] == (
        "read_profile", "read_portfolio", "read_saved_setup_inventory", "read_watchlist",
        "read_confirmed_lessons",
    )
    call = catalog.validate("get_personal_asset_outlook", {
        "asset": "BTC", "timeframe": None, "quote_currency": "USDT",
    })
    assert call.operation_id is None
    assert call.inputs["quote_currency"] == "USDT"


def test_personal_asset_portfolio_read_stays_account_wide():
    selectors = {}

    class Reads:
        async def execute_tool(self, **kwargs):
            selectors[kwargs["tool_name"]] = kwargs["selector"]
            return SimpleNamespace(
                success=True, availability="available", freshness_status="unknown",
                source="owner_database", asset="BTC", result={}, error_codes=[], as_of=None,
            )

    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="personal-btc")
    executor.reads = Reads()
    asyncio.run(executor(FinnResponsesToolCatalog().validate(
        "get_personal_asset_outlook", {"asset": "BTC", "quote_currency": "USDT"},
    )))
    assert selectors["read_profile"]["asset"] == "BTC"
    assert "asset" not in selectors["read_portfolio"]
    assert selectors["read_portfolio"]["environment"] == "paper"
    assert selectors["read_saved_setup_inventory"]["asset"] == "BTC"


def test_native_frontdoor_does_not_force_a_read_from_open_opinion_wording(monkeypatch):
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7, run_id="personal-btc",
        model_led_coach=True,
    )
    loop_run = AsyncMock(return_value=FinnResponsesResult(
        text="Ik lees je BTC-context.", response_id="personal-read", tool_trace=(),
        answer_kind="free_text", model_led_coach=True,
    ))
    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run,
    )
    output = asyncio.run(front.run(
        message="Wat vind je van BTC op dit moment?", instructions="",
        conversation_context={}, verified_asset=None,
    ))
    assert loop_run.await_args.kwargs["native_read_turn"] is True
    assert loop_run.await_args.kwargs.get("required_read_tool_name") is None
    assert output.response.text == "Ik lees je BTC-context."
    assert output.model_owned_read_admission.source_count == 0
    assert output.model_owned_read_admission.quality_outcome == "unknown"


def test_native_wrong_main_asset_stays_a_quality_negative_without_query_relabel(monkeypatch):
    observed = []

    async def loop_run(loop, **_kwargs):
        call = loop.catalog.validate("get_personal_asset_outlook", {
            "asset": "ETH", "timeframe": None, "quote_currency": None,
        })
        result = await loop.executor(call)
        observed.append(result)
        return FinnResponsesResult(
            text="Ik bespreek je opgeslagen BTC-context.", response_id="personal-read",
            tool_trace=({"name": call.name, "arguments": dict(call.inputs), "status": result["status"], "result": result},),
            answer_kind="free_text", model_led_coach=True,
        )

    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run,
    )
    for saved_pairs, message, expected_pair, expected_reads, market_scope, available in (
        (("USDT",), "Wat vind je van BTC op dit moment?", None, 1, "unresolved", ["BTC/USDT"]),
        (("EUR", "USDT"), "Wat vind je van BTC op dit moment?", None, 1, "unresolved", ["BTC/EUR", "BTC/USDT"]),
        (("USDT",), "Wat vind je van BTC/USD?", None, 1, "unsupported_requested_pair", ["BTC/USDT"]),
        (("USDT",), "Wat vind je van BTC/EUR versus BTC/USDT?", None, 1, "multiple_requested_pairs", ["BTC/USDT"]),
        (("USDT",), "Wat vind je van BTC, maar niet BTC/USDT?", None, 1, "excluded_requested_pair", []),
        (("USDT",), "Wat vind je van BTC? BTC/USDT wil ik niet.", None, 1, "excluded_requested_pair", []),
        (("USDT",), "Wat vind je van BTC? Ik wil niet in BTC/USDT.", None, 1, "excluded_requested_pair", []),
        (("USDT",), "Wat vind je van BTC/USDT? Dat paar wil ik niet.", None, 1, "excluded_requested_pair", []),
        (("USDT",), "Wat vind je van BTC zonder BTC/USDT?", None, 1, "excluded_requested_pair", []),
        (("USDT",), "Wat vind je van BTC? Niet BTC/USDT maar BTC/EUR.", "BTC/EUR", 2, "exact", ["BTC/EUR"]),
        (("USDT",), "Wat vind je van BTC/USDT? Ik ben niet zeker.", "BTC/USDT", 2, "exact", ["BTC/USDT"]),
    ):
        front = FinnResponsesFrontDoor(
            client=object(), session=object(), user_id=7, run_id="personal-btc",
            model_led_coach=True,
        )
        async def fake_read(call):
            calls.append(call)
            if call.name == "get_personal_asset_outlook":
                assert call.inputs["asset"] == "ETH"
                # This owner fixture has only BTC context. Never manufacture
                # BTC data as the result of the explicit ETH query.
                return {"status": "unavailable", "reason": "source_unavailable", "results": []}
            return {"status": "completed", "results": [
                {"scope": tool, "status": "completed", "asset": "BTC"}
                for tool in call.read_tools
            ]}
        calls = []
        front.reads = AsyncMock(side_effect=fake_read)
        output = asyncio.run(front.run(
            message=message, instructions="",
            conversation_context={}, verified_asset=None,
            workspace_hints={"page": "/asset", "symbol": "BTC",
                             "quote_currency": saved_pairs[0] if saved_pairs else "EUR"},
        ))
        # All original messages stay as source-negative witnesses: the fake
        # Main chose ETH as a primary source for a BTC question. Do not silently
        # change that choice to BTC or append a market read behind Main's back.
        assert len(calls) == 1 and calls[0].inputs["asset"] == "ETH", message
        assert observed[-1]["status"] == "unavailable"
        assert observed[-1]["reason"] == "source_unavailable"
        assert output.response.text == "Ik bespreek je opgeslagen BTC-context."
        assert output.model_owned_read_admission.quality_outcome == "unknown"
        assert output.model_owned_read_admission.source_count == 0
        assert calls[0].inputs["asset"] != "BTC"  # Known QA Step-2 negative.
        # The bounded shadow signal cannot certify or repair this prose.


def test_native_unread_market_claim_is_not_replaced_by_a_workspace_question(monkeypatch):
    calls = []

    async def loop_run(loop, **_kwargs):
        call = loop.catalog.validate("get_personal_asset_outlook", {"asset": "BTC"})
        result = await loop.executor(call)
        return FinnResponsesResult(
            text="BTC/EUR heeft nu score 42 en daarom zou ik deze markt kiezen.",
            response_id="unsafe-market-answer",
            response_id_reusable=False,
            tool_trace=({"name": call.name, "arguments": dict(call.inputs), "status": result["status"], "result": result},),
            answer_kind="free_text", model_led_coach=True,
        )

    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run,
    )
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7, run_id="personal-btc",
        model_led_coach=True,
    )

    async def fake_read(call):
        calls.append(call)
        return {"status": "completed", "results": _owner_rows("EUR")}

    front.reads = AsyncMock(side_effect=fake_read)
    output = asyncio.run(front.run(
        message="Wat vind je van BTC op dit moment?", instructions="",
        conversation_context={}, verified_asset=None,
        workspace_hints={"page": "/asset", "symbol": "BTC", "quote_currency": "USDT"},
    ))
    assert [call.name for call in calls] == ["get_personal_asset_outlook"]
    # Deliberately unsupported score/selection claim: it stays a quality
    # negative, rather than becoming a software-generated pair question.
    assert output.response.text == "BTC/EUR heeft nu score 42 en daarom zou ik deze markt kiezen."
    assert output.response.response_id_reusable is False
    assert output.model_owned_read_admission.quality_outcome == "unknown"
    assert not any(row["scope"] == "read_asset_scores" for row in
                   output.response.tool_trace[0]["result"]["results"])
    assert not any(call["name"] == "ask_for_clarification" for call in output.response.tool_trace)


@pytest.mark.parametrize("original,selected,locale", (
    ("Wat vind je van BTC op dit moment?", "BTC/USDT", "nl"),
    ("Wat vind je van Bitcoin op dit moment?", "BTC/USDT", "nl"),
    ("Wat vind je van BTC/USD?", "BTC/USDT", "nl"),
    ("Wat vind je van BTC/USDT? Dat paar wil ik niet.", "BTC/EUR", "nl"),
    ("Wat vind je van BTC/EUR versus BTC/USDT?", "BTC/USDT", "nl"),
    ("Was hältst du von Bitcoin?", "BTC/USDT", "de"),
))
def test_pair_reply_resumes_original_open_question_with_exact_market_read(
    monkeypatch, original, selected, locale,
):
    calls = []
    observed = []
    visible = []

    async def loop_run(loop, **_kwargs):
        visible.append(_kwargs["prior_visible_turns"])
        call = loop.catalog.validate("get_personal_asset_outlook", {
            "asset": "BTC", "quote_currency": selected.split("/")[1],
        })
        result = await loop.executor(call)
        observed.append(result)
        market_call = loop.catalog.validate("get_market_snapshot", {
            "asset": "BTC", "quote_currency": selected.split("/")[1],
        })
        market = await loop.executor(market_call)
        return FinnResponsesResult(
            text=f"Ik vergelijk {selected} met jouw profiel.",
            response_id="resumed-read",
            tool_trace=(
                {"name": call.name, "arguments": dict(call.inputs), "status": result["status"], "result": result},
                {"name": market_call.name, "arguments": dict(market_call.inputs), "status": market["status"], "result": market},
            ),
            answer_kind="free_text", model_led_coach=True,
        )

    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run,
    )
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7, run_id="personal-btc-resume",
        model_led_coach=True,
    )

    async def fake_read(call):
        calls.append(call)
        if call.name == "get_personal_asset_outlook":
            return {"status": "completed", "results": _owner_rows("EUR")}
        return {"status": "completed", "results": [
            {"scope": scope, "status": "completed", "asset": "BTC"}
            for scope in call.read_tools
        ]}

    front.reads = AsyncMock(side_effect=fake_read)
    output = asyncio.run(front.run(
        message=selected, instructions="",
        conversation_context={"responses_clarification": {
            "reason": "personal_asset_pair_required",
            "original_message": original,
            "question": "Welk paar wil je bekijken?",
            "choices": ["BTC/EUR", "BTC/USDT"],
        }},
        resuming_clarification=True, verified_asset=None, locale=locale,
        prior_visible_turns=({"role": "user", "text": original},
                             {"role": "assistant", "text": "Welk paar wil je bekijken?"}),
        workspace_hints={"page": "/asset", "symbol": "BTC", "quote_currency": "EUR"},
    ))
    assert [call.name for call in calls] == [
        "get_personal_asset_outlook", "get_market_snapshot",
    ]
    assert _native_source_inputs(calls[1]) == {"asset": "BTC", "quote_currency": selected.split("/")[1]}
    assert _native_source_inputs(calls[0]) == {"asset": "BTC", "quote_currency": selected.split("/")[1]}
    assert all("_native_read_selected_asset" not in item["arguments"] for item in output.response.tool_trace)
    assert visible[0][0]["text"] == original
    assert output.response.text == f"Ik vergelijk {selected} met jouw profiel."
    assert output.model_owned_read_admission is not None
    assert all(call["name"] != "ask_for_clarification" for call in output.response.tool_trace)


def test_native_unverified_market_score_witness_is_preserved_without_certification(monkeypatch):
    async def loop_run(loop, **_kwargs):
        call = loop.catalog.validate("get_personal_asset_outlook", {"asset": "BTC"})
        result = await loop.executor(call)
        return FinnResponsesResult(
            text="BTC/USDT heeft score 42.", response_id="unsafe-score",
            tool_trace=({"name": call.name, "arguments": dict(call.inputs), "status": result["status"], "result": result},),
            answer_kind="free_text", model_led_coach=True,
        )

    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run,
    )
    for question in (
        "Wat vind je van BTC/USD?",
        "Wat vind je van BTC/USDT? Dat paar wil ik niet.",
        "Wat vind je van BTC/EUR versus BTC/USDT?",
    ):
        front = FinnResponsesFrontDoor(
            client=object(), session=object(), user_id=7, run_id="personal-btc-invalid",
            model_led_coach=True,
        )
        front.reads = AsyncMock(return_value={"status": "completed", "results": _owner_rows("EUR")})
        output = asyncio.run(front.run(
            message=question, instructions="", conversation_context={}, verified_asset=None,
        ))
        assert output.response.text == "BTC/USDT heeft score 42."
        assert output.model_owned_read_admission.quality_outcome == "unknown"
        assert not any(call["name"] == "ask_for_clarification" for call in output.response.tool_trace)


def test_repeated_pair_clarification_preserves_original_question(monkeypatch):
    original = "Wat vind je van BTC op dit moment?"
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7, run_id="personal-btc-repeat",
        model_led_coach=True,
    )
    loop_run = AsyncMock(return_value=FinnResponsesResult(
        text="Welk Bitcoinpaar wil je bekijken?", response_id="repeat-question", tool_trace=(),
        model_led_coach=True))
    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run)
    output = asyncio.run(front.run(
        message="weet ik niet", instructions="", verified_asset=None,
        conversation_context={"responses_clarification": {
            "reason": "personal_asset_pair_required", "original_message": original,
            "question": "Welk paar?", "choices": ["BTC/EUR", "BTC/USDT"],
        }}, resuming_clarification=True,
        prior_visible_turns=({"role": "user", "text": original},
                             {"role": "assistant", "text": "Welk paar?"}),
    ))
    assert output.response.text == "Welk Bitcoinpaar wil je bekijken?"
    assert loop_run.await_args.kwargs["prior_visible_turns"][0]["text"] == original
    assert output.model_owned_read_admission.source_count == 0
    # Retain the original stored clarification contract as a separate pure
    # legacy projection test; native free prose is not a verified choice tool.
    assert _responses_clarification_original_message(
        reason="personal_asset_pair_required",
        clarification={"original_message": original}, run_message="weet ik niet",
    ) == original


def test_native_stock_pair_selector_never_substitutes_usd_or_appends_a_market_read(monkeypatch):
    observed = []

    async def loop_run(loop, **_kwargs):
        call = loop.catalog.validate("get_personal_asset_outlook", {
            "asset": symbol, **({"quote_currency": quote} if quote != "bare" else {}),
        })
        result = await loop.executor(call)
        observed.append(result)
        return FinnResponsesResult(
            text="Ik licht het gevraagde aandeel toe.", response_id="stock-read",
            tool_trace=({"name": call.name, "arguments": dict(call.inputs), "status": result["status"], "result": result},),
            answer_kind="free_text", model_led_coach=True,
        )

    monkeypatch.setattr(
        "backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run,
    )
    for symbol in ("AAPL", "SPY"):
        for quote, expected_reads, market_scope in (
            ("EUR", 1, "unsupported_requested_pair"),
            ("USD", 2, "asset"),
            ("bare", 2, "asset"),
        ):
            front = FinnResponsesFrontDoor(
                client=object(), session=object(), user_id=7, run_id="stock-outlook",
                model_led_coach=True,
            )
            calls = []

            async def fake_read(call):
                calls.append(call)
                if call.name == "get_personal_asset_outlook":
                    return {"status": "completed", "results": [
                        {"scope": "read_profile", "status": "completed", "data": {}},
                        {"scope": "read_portfolio", "status": "completed", "data": {}},
                        {"scope": "read_saved_setup_inventory", "status": "completed",
                         "data": {"complete": True, "setups": []}},
                        {"scope": "read_watchlist", "status": "completed", "data": {"symbols": []}},
                    ]}
                return {"status": "completed", "results": []}

            front.reads = AsyncMock(side_effect=fake_read)
            asyncio.run(front.run(
                message=(f"Wat vind je van {symbol}?" if quote == "bare" else
                         f"Wat vind je van {symbol}/{quote}?"), instructions="",
                conversation_context={}, verified_asset=None,
                workspace_hints={"page": "/asset", "symbol": symbol, "quote_currency": "EUR"},
            ))
            assert _native_source_inputs(calls[0]) == {"asset": symbol,
                **({"quote_currency": quote} if quote != "bare" else {})}
            assert len(calls) == 1
            assert not observed[-1].get("personal_asset_scope")
            assert not any(row.get("scope") in {"read_market_snapshot", "read_asset_scores"}
                           for row in observed[-1]["results"])


def test_repeated_identical_stock_reads_do_not_hide_available_score_and_quote():
    from copy import deepcopy
    rows=[dict(scope='read_saved_setup_inventory',status='completed',data=dict(complete=True,setups=[
        dict(setup_id=9,name='Eigen aandeelplan',symbol='MSFT',pair='MSFT/USD',market_id=None)])),
        dict(scope='read_asset_scores',status='completed',data=dict(symbol='MSFT',pair='MSFT/USD',
            quote_currency='USD',market_id=None,source_status='available',benchmark_score=50,as_of='2026-12-18')),
        dict(scope='read_market_snapshot',status='completed',data=dict(symbol='MSFT',pair=None,
            quote_currency='USD',market_id=None,price=80,source_observed_at_utc='2026-12-18T12:00:00+00:00'))]
    rows.extend(deepcopy(rows[1:]))
    trace=({'name':'get_personal_asset_outlook','result':dict(personal_asset_scope=dict(asset='MSFT',market_scope='asset',pair=None),results=rows)},)
    answer=render_personal_asset_outlook_answer(trace,asset='MSFT',user_time_zone='Europe/Amsterdam')
    assert '50,0/100' in answer and '80,00 USD' in answer
    assert 'niet beschikbaar' not in answer and 'niet onderbouwd' not in answer
    rows[-2]['data']['benchmark_score']=60
    answer=render_personal_asset_outlook_answer(trace,asset='MSFT',user_time_zone='Europe/Amsterdam')
    assert 'niet onderbouwd' in answer


def test_unsupported_stock_pair_never_borrows_pairless_catalog_score_or_quote():
    rows=[dict(scope='read_saved_setup_inventory',status='completed',data=dict(complete=True,setups=[])),
        dict(scope='read_asset_scores',status='completed',data=dict(symbol='AAPL',pair=None,
            quote_currency='USD',market_id=None,source_status='available',benchmark_score=50,as_of='2026-12-18')),
        dict(scope='read_market_snapshot',status='completed',data=dict(symbol='AAPL',pair=None,
            quote_currency='USD',market_id=None,price=80,source_observed_at_utc='2026-12-18T12:00:00+00:00'))]
    for filled_pair in (None, 'AAPL/USD'):
        for row in rows[1:]: row['data']['pair']=filled_pair
        trace=({'name':'get_personal_asset_outlook','result':dict(personal_asset_scope=dict(
            asset='AAPL',market_scope='exact',pair='AAPL/EUR'),results=rows)},)
        answer=render_personal_asset_outlook_answer(trace,asset='AAPL',user_time_zone='Europe/Amsterdam')
        assert 'niet onderbouwd' in answer and 'niet beschikbaar' in answer
        assert '50,0/100' not in answer and '80,00 USD' not in answer


def test_open_asset_summary_cannot_replace_targeted_bot_question_with_generic_inventory_choice():
    trace=({'name':'get_personal_asset_outlook','result':dict(personal_asset_scope=dict(
        asset='MSFT',market_scope='asset',pair=None),results=[dict(scope='read_saved_setup_inventory',
        status='completed',data=dict(complete=True,setups=[dict(setup_id=1,symbol='MSFT',pair='MSFT/USD'),
        dict(setup_id=2,symbol='MSFT',pair='MSFT/USD')]))])},)
    assert render_personal_asset_outlook_answer(trace,asset='MSFT',message=
        'Mijn Microsoft Paper-bot 77 kocht niet. Zou jij bijkopen of mijn plan aanpassen?') is None
