import asyncio
import copy
import json
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_factual_source_answer import (
    complete_historical_week_exit_moments,
    mentions_technical_indicator, render_bot_decision, render_closed_paper_exit_facts,
    render_account_market_report_facts,
)
from backend.services.asset_catalog_service import requested_catalog_trading_pair


def test_historical_week_exit_moments_use_user_zone_and_are_idempotent():
    evidence = ({"scope": "read_review_history", "status": "completed", "data": {
        "weekly_reflection": {"week_start": "2026-11-09", "week_end": "2026-11-15",
                              "generated_at": "2026-11-16T05:15:00+00:00"},
        "closed_trades": [{"symbol": "AAPL", "environment": "paper",
                           "exit_at": "2026-11-12T14:59:00+00:00"}],
    }},)
    question = "Bespreek de AAPL Paper-exit en mijn weekreflectie van 9–15 november."
    answer = complete_historical_week_exit_moments(
        "Het eerste doel werd bereikt.", evidence, question=question,
        user_time_zone="Europe/Amsterdam",
    )
    assert "2026-11-12 15:59:00 CET" in answer
    assert "2026-11-16 06:15:00 CET" in answer
    assert complete_historical_week_exit_moments(
        answer, evidence, question=question, user_time_zone="Europe/Amsterdam",
    ) == answer
    ny = complete_historical_week_exit_moments(
        "Bronmomenten: 14:59 UTC en 05:15 UTC.", evidence, question=question,
        user_time_zone="America/New_York",
    )
    assert "2026-11-12 09:59:00 EST" in ny
    assert "2026-11-16 00:15:00 EST" in ny
    corrected_ny = complete_historical_week_exit_moments(
        "Opgeslagen weekreflectie gegenereerd: 16 november 2026, 05:15:00 EST. "
        "Botbeslissing: 12 november 14:59 UTC.", evidence, question=question,
        user_time_zone="America/New_York",
    )
    assert "Geverifieerd opslagmoment week 2026-11-09 t/m 2026-11-15: 2026-11-16 00:15:00 EST (America/New_York)" in corrected_ny
    assert "05:15:00 EST" not in corrected_ny
    assert "Botbeslissing: 12 november 14:59 UTC." in corrected_ny
    earlier_week = complete_historical_week_exit_moments(
        "De week 2–8 november had een ander resultaat. "
        "Opgeslagen weekreflectie gegenereerd: 16 november 2026, 05:15:00 CET.",
        evidence, question=question, user_time_zone="Europe/Amsterdam",
    )
    assert "05:15:00 CET" not in earlier_week
    assert "Geverifieerd opslagmoment week 2026-11-09 t/m 2026-11-15: 2026-11-16 06:15:00 CET" in earlier_week
    earlier_storage = complete_historical_week_exit_moments(
        "Opgeslagen weekreflectie gegenereerd: 9 november 2026, 05:15:00 CET.",
        evidence, question=question, user_time_zone="Europe/Amsterdam",
    )
    assert "9 november 2026, 05:15:00 CET" not in earlier_storage
    two_weeks_same_save_day = complete_historical_week_exit_moments(
        "De week 2 tot 8 november: opgeslagen weekreflectie gegenereerd: "
        "16 november 2026, 05:15:00 CET. De week 9 tot 15 november: "
        "opgeslagen weekreflectie gegenereerd: 16 november 2026, 05:15:00 CET.",
        evidence, question=question, user_time_zone="Europe/Amsterdam",
    )
    assert "05:15:00 CET" not in two_weeks_same_save_day
    assert "Geverifieerd opslagmoment week 2026-11-09 t/m 2026-11-15: 2026-11-16 06:15:00 CET" in two_weeks_same_save_day
    relative_weeks = complete_historical_week_exit_moments(
        "De voorgaande week: opgeslagen weekreflectie gegenereerd: "
        "16 november 2026, 05:15:00 CET (geen bewijs van plantrouw). "
        "De gevraagde week: opgeslagen weekreflectie gegenereerd: "
        "16 november 2026, 05:15:00 CET (Europe/Amsterdam).",
        evidence, question=question, user_time_zone="Europe/Amsterdam",
    )
    assert relative_weeks.count("Opslagmoment van deze weekreflectie niet geverifieerd") == 2
    assert "(geen bewijs van plantrouw)" in relative_weeks
    assert "05:15:00 CET" not in relative_weeks
    assert "Geverifieerd opslagmoment week 2026-11-09 t/m 2026-11-15: 2026-11-16 06:15:00 CET" in relative_weeks
    markdown_claim = complete_historical_week_exit_moments(
        "- **Weekreflectie opgeslagen:** 16 november 2026, 05:15:00 "
        "Europe/Amsterdam (geen bewijs van plantrouw).",
        evidence, question=question, user_time_zone="Europe/Amsterdam",
    )
    assert "05:15:00 Europe/Amsterdam" not in markdown_claim
    assert "(geen bewijs van plantrouw)" in markdown_claim
    assert "2026-11-16 06:15:00 CET (Europe/Amsterdam)" in markdown_claim
    assert complete_historical_week_exit_moments(
        "antwoord", evidence, question=question, user_time_zone=None,
    ) == "antwoord"
    assert complete_historical_week_exit_moments(
        "antwoord", evidence, question=question, user_time_zone="Invalid/Zone",
    ) == "antwoord"
    mismatched = ({**evidence[0], "data": {**evidence[0]["data"],
                  "closed_trades": [{**evidence[0]["data"]["closed_trades"][0],
                                     "symbol": "MSFT"}]}},)
    assert complete_historical_week_exit_moments(
        "antwoord", mismatched, question=question,
        user_time_zone="Europe/Amsterdam",
    ) == "antwoord"
    assert complete_historical_week_exit_moments(
        "De gevraagde exit was op 5 november.", evidence,
        question="Vergelijk mijn AAPL Paper-exit van 5 november met de weekreflectie van 9–15 november.",
        user_time_zone="Europe/Amsterdam",
    ) == "De gevraagde exit was op 5 november."
    for reference in ("trade-reflectie #999", "trade-review #999", "review #999", "dossier #999"):
        assert complete_historical_week_exit_moments(
            "antwoord", evidence,
            question=f"Bespreek de afgesloten AAPL Paper-trade in {reference} en de weekreflectie van 9–15 november.",
            user_time_zone="Europe/Amsterdam",
        ) == "antwoord"
    assert complete_historical_week_exit_moments(
        "De gevraagde exit was op 05/11/2026.", evidence,
        question="Vergelijk mijn AAPL Paper-exit van 05/11/2026 met de weekreflectie van 9–15 november.",
        user_time_zone="Europe/Amsterdam",
    ) == "De gevraagde exit was op 05/11/2026."
    iso_week = complete_historical_week_exit_moments(
        "antwoord", evidence,
        question="Bespreek mijn afgesloten AAPL Paper-trade en weekreflectie 2026-11-09 tot 2026-11-15.",
        user_time_zone="Europe/Amsterdam",
    )
    assert "2026-11-12 15:59:00 CET" in iso_week


def test_historical_week_answer_verifier_completes_utc_only_draft():
    question = ("Bespreek mijn afgesloten AAPL Paper-trade en de weekreflectie "
                "van 9–15 november. Wat was de exitreden? Lees alleen.")
    row = {"scope": "read_review_history", "status": "completed", "data": {
        "weekly_reflection": {"week_start": "2026-11-09", "week_end": "2026-11-15",
                              "generated_at": "2026-11-16T05:15:00+00:00",
                              "time_zone": "Europe/Amsterdam"},
        "closed_trades": [{"symbol": "AAPL", "environment": "paper",
                           "exit_at": "2026-11-12T14:59:00+00:00"}],
    }}
    draft = "AAPL exit: 12 november 14:59 UTC. Week opgeslagen: 16 november 05:15 UTC."
    result = FinnResponsesResult(
        text=draft, response_id="historical-week", answer_kind="free_text",
        tool_trace=({"name": "get_review_history", "status": "completed",
                     "result": {"results": [row]}},),
    )
    semantic = SimpleNamespace(verify_async=AsyncMock(return_value=SimpleNamespace(
        available=True, passes=True, reason_codes=[],
    )))
    verified = asyncio.run(FinnResponsesAnswerVerifier(semantic=semantic).verify(
        message=question, result=result, locale="nl", user_time_zone="Europe/Amsterdam",
    ))
    assert verified.status == "completed"
    assert "2026-11-12 15:59:00 CET" in verified.text
    assert "2026-11-16 06:15:00 CET" in verified.text
    assert "als gesloten geregistreerd" in verified.text


def test_historical_bot_clock_verifier_uses_the_user_zone_on_all_paths():
    question = ("Bespreek mijn afgesloten AAPL Paper-trade van 12 november en "
                "weekreflectie van 9–15 november. Noem de bronmomenten apart.")
    row = {"scope": "read_review_history", "status": "completed", "data": {
        "weekly_reflection": {"week_start": "2026-11-09", "week_end": "2026-11-15",
                              "generated_at": "2026-11-16T05:15:00+00:00",
                              "time_zone": "Europe/Amsterdam"},
        "latest_bot_decisions": [{"bot_id": 129, "symbol": "AAPL",
                                  "decision_at": "2026-11-27T18:48:00+00:00"}],
        "closed_trades": [{"review_id": 2127, "bot_id": 129, "symbol": "AAPL",
                           "environment": "paper", "exit_at": "2026-11-12T15:00:30+00:00",
                           "paper_exit_decision_at": "2026-11-12T14:59:00+00:00",
                           "paper_exit_evidence": {"trigger": "first_target"}}],
    }}
    result = FinnResponsesResult(
        text="De historische AAPL-botbeslissing was 12 november 2026 14:59 UTC.",
        response_id="historical-bot-clock", answer_kind="free_text",
        tool_trace=({"name": "get_review_history", "status": "completed",
                     "result": {"results": [row]}},),
    )
    semantic = SimpleNamespace(verify_async=AsyncMock(return_value=SimpleNamespace(
        available=True, passes=True, reason_codes=[],
    )))
    verified = asyncio.run(FinnResponsesAnswerVerifier(semantic=semantic).verify(
        message=question, result=result, locale="nl", user_time_zone="Europe/Amsterdam",
    ))
    assert verified.status == "completed", verified.reason
    assert "12 november 2026 14:59 UTC" in verified.text
    assert "AAPL Paper-trade als gesloten geregistreerd" in verified.text
    without_zone = asyncio.run(FinnResponsesAnswerVerifier(semantic=semantic).verify(
        message=question, result=result, locale="nl",
    ))
    assert without_zone.status == "unavailable"


class _ScriptedReadResponses:
    def __init__(self, tool, arguments, text):
        self.requests = []
        self.responses = [
            SimpleNamespace(id="native-read", status="completed", output_text="", output=[
                SimpleNamespace(type="function_call", call_id="native-call", name=tool,
                                arguments=json.dumps(arguments))]),
            SimpleNamespace(id="native-final", status="completed", output_text=text, output=[]),
        ]

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        return self.responses.pop(0)


def _native_source_contrast(message, rows, legacy_call, *, verified_asset=None,
                            workspace_hints=None, previous_response=None):
    """Per-fixture native protocol counterpart, not a Main-quality proof.

    The legacy renderer assertions below stay active for legacy action/repair
    consumers. This scripted Main independently chooses the same registered
    READ and publishes a fact-free literal; it must never be replaced by that
    renderer. Server-only selectors are not submitted as model arguments.
    """
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
    catalog = FinnResponsesToolCatalog()
    definitions = {d["name"]: d for d in catalog.definitions()}
    definition = definitions[legacy_call.name]
    allowed = set(definition["parameters"]["properties"])
    server_only = set(legacy_call.inputs).difference(allowed)
    assert server_only.issubset({
        "bot_id", "setup_id", "strategy_id", "quote_currency", "environment",
        "historical_date", "historical_time_zone_name", "_verified_coach_read_pair",
        "_decision_window_start_utc", "_decision_window_end_utc",
        "_report_comparison_bot_id", "_report_comparison_pair", "_selected_feed_setup_id",
        "report_date", "report_date_unresolved", "_latest_bot_decisions_only", "pair",
        "_selected_feed_source_at", "_selected_paper_feed_decision",
        "_expected_bot_decision_fingerprint", "_expected_report_fingerprint",
    }), server_only
    arguments = {key: value for key, value in legacy_call.inputs.items() if key in allowed}
    catalog.validate(legacy_call.name, arguments)  # Reject invalid old SDK shapes.
    text = "Dit is Main's ongewijzigde uitleg; er is niets uitgevoerd."
    sdk = _ScriptedReadResponses(legacy_call.name, arguments, text)
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=sdk), session=object(),
                                   user_id=7, run_id="native-factual-contrast", model_led_coach=True)
    observed = []

    async def read(call):
        observed.append(call)
        return {"status": "completed", "results": copy.deepcopy(rows)}

    front.reads = read
    result = asyncio.run(front.run(
        message=message, instructions="", conversation_context={}, verified_asset=verified_asset,
        locale="nl", workspace_hints=workspace_hints, previous_response=previous_response,
    ))
    assert sdk.requests[0]["tool_choice"] == "auto"
    assert len(observed) == 1 and observed[0].name == legacy_call.name
    for key, value in arguments.items():
        if value is not None:
            assert observed[0].inputs.get(key) == value
    assert result.response.tool_trace[0]["result"]["results"] == rows
    assert result.response.text == text
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    return result


def _native_missing_card_contrast():
    text = "Welke opgeslagen kaart bedoel je? Ik heb nog geen kaartgegevens gelezen."
    sdk = _ScriptedReadResponses("get_decision_history", {}, text)
    sdk.responses.pop(0)  # Main elects a source-free clarification.
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=sdk), session=object(),
                                   user_id=7, run_id="missing-card-native", model_led_coach=True)
    front.reads = SimpleNamespace(session_factory=None)
    result = asyncio.run(front.run(
        message="Bespreek dit opgeslagen Paper-botbesluit voor AAPL.", instructions="",
        conversation_context={}, verified_asset="AAPL", locale="nl"))
    assert result.response.text == text and result.response.tool_trace == ()
    assert result.model_owned_read_admission.source_count == 0
    assert result.proposal_analysis is None


def _run(message, results, *, verified_asset=None, workspace_hints=None, previous_response=None):
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="factual-source-test", model_led_coach=True)
    calls = []

    async def read(call):
        calls.append(call)
        return {"status": "completed", "results": results}

    front.reads = read
    prepared = asyncio.run(front.run(
        message=message, instructions="", conversation_context={},
        verified_asset=verified_asset, locale="nl", workspace_hints=workspace_hints,
        previous_response=previous_response, force_read_repair=True,
    ))
    assert len(calls) == 1
    checked = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=message, result=prepared.response, locale="nl",
        user_time_zone=(workspace_hints or {}).get("time_zone"),
    ))
    assert checked.status == "completed", (checked.reason, checked.rejection_details)
    assert checked.text == prepared.response.text
    _native_source_contrast(message, results, calls[0], verified_asset=verified_asset,
                            workspace_hints=workspace_hints, previous_response=previous_response)
    return prepared.response, calls[0]


def test_paper_four_amounts_verify_in_user_time_zone():
    question = (
        "Wat is de ingestelde budgetlimiet van mijn BTC Paper-bot, hoeveel is "
        "werkelijk belegd, hoeveel kas heeft die bot en hoeveel kas heeft mijn "
        "totale Paper-portefeuille? Noem deze vier bedragen afzonderlijk met "
        "bronmoment. Lees alleen en verander niets."
    )
    rows = [{"scope": "read_portfolio", "status": "completed", "asset": None,
             "data": {"environment": "paper", "read_at_utc": "2026-11-24T05:25:00+00:00",
                      "global": {"cash_balance": 10000, "invested_value": 0},
                      "bots": [{"symbol": "BTC", "is_live": False, "position_qty": 0,
                                "invested_eur": 0, "paper_cash_eur": 10000,
                                "budget_total_eur": 1000}]}}]
    for zone, moment in (("Europe/Amsterdam", "2026-11-24 06:25:00 CET"),
                         ("America/Los_Angeles", "2026-11-23 21:25:00 PST")):
        answer, call = _run(question, rows, workspace_hints={"time_zone": zone})
        assert call.name == "get_portfolio_and_exposure"
        assert "budgetlimiet van je BTC Paper-bot is €1000" in answer.text
        assert "In die bot is €0 werkelijk belegd" in answer.text
        assert "totale Paper-portefeuille heeft €0 belegd en €10000 kas" in answer.text
        assert "BTC-botkas is daarvan €10000" in answer.text
        assert moment in answer.text
        wrong_zone = "America/Los_Angeles" if zone == "Europe/Amsterdam" else "Europe/Amsterdam"
        rejected = asyncio.run(FinnResponsesAnswerVerifier().verify(
            message=question, result=answer, locale="nl", user_time_zone=wrong_zone,
        ))
        assert rejected.status == "unavailable"
        assert rejected.reason == "factual_source_mismatch"
    invested_question = question.replace("werkelijk belegd", "werkelijk geïnvesteerd")
    invested_answer, _ = _run(
        invested_question, rows, workspace_hints={"time_zone": "Europe/Amsterdam"},
    )
    assert "€0 werkelijk belegd" in invested_answer.text


def test_paper_cash_verifier_rejects_cash_only_answer_to_hold_review():
    question = (
        "Wat is de reden van de laatste Hold van mijn BTC Paper-bot? Leg ook uit "
        "hoeveel van de budgetlimiet echt belegd is en hoeveel Paper-kas er is. Lees alleen."
    )
    read = {"status": "completed", "results": [{
        "scope": "read_portfolio", "status": "completed", "asset": None,
        "data": {"environment": "paper", "global": {"cash_balance": 10000,
                 "invested_value": 0}, "bots": [{"symbol": "BTC", "is_live": False,
                 "position_qty": 0, "invested_eur": 0, "paper_cash_eur": 10000,
                 "budget_total_eur": 1000}]},
    }]}
    result = FinnResponsesResult(
        text="De budgetlimiet is €1000, belegd €0 en Paper-kas €10000.",
        response_id="paper-position-hold-review", answer_kind="factual_source",
        tool_trace=({"name": "get_portfolio_and_exposure", "status": "completed",
                     "arguments": {"environment": "paper"}, "result": read},),
    )
    checked = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=question, result=result, locale="nl",
    ))
    assert checked.status == "unavailable"
    assert checked.reason == "factual_source_mismatch"


def _dated_aapl_account_rows():
    return [
        {"scope": "read_active_setup", "source": "setups", "status": "completed",
         "data": {"symbol": "AAPL", "setup_id": 11}},
        {"scope": "read_linked_strategy", "source": "strategies", "status": "completed",
         "data": {"symbol": "AAPL", "setup_id": 11, "strategy_id": 12}},
        {"scope": "read_asset_scores", "source": "daily_scores_and_source_indicators",
         "status": "completed", "data": {"symbol": "AAPL", "benchmark_score": 52.7,
                                        "reported_scores": {"market_score": 52.7}}},
        {"scope": "read_market_snapshot", "source": "market_data", "status": "completed",
         "data": {"symbol": "AAPL", "quote_currency": "USD", "price": 341.92,
                  "source_observed_at_utc": "2026-11-20T20:58:00+00:00"}},
        {"scope": "read_latest_report", "source": "daily_reports", "status": "completed",
         "data": {"report_date": "2026-11-09", "score_source_snapshot": {"assets": [{
             "symbol": "AAPL", "market_snapshot": {"price": 351.19,
                 "quote_currency": "USD", "as_of": "2026-11-09T19:03:00+00:00"}}]}}},
        {"scope": "read_bot_status", "source": "bot_configs", "status": "completed",
         "data": {"bot_id": 13, "is_live": False,
                  "latest_decision": {"reason_code": "market_price_stale"}}},
    ]


def test_closed_market_account_comparison_completes_without_a_second_model_round():
    question = ("Lees mijn AAPL-plan en score, de nieuwste AAPL-marktkoers met exact UTC-bronmoment, "
                "het oudere opgeslagen dagrapport met USD 351,19 op 9 november 19:03 UTC, "
                "en de Paper-botstatus met market_price_stale. Welke koers is nu de nieuwste bron? "
                "Bespreek alleen; wijzig niets en plaats geen order.")
    answer, call = _run(question, _dated_aapl_account_rows(), verified_asset="AAPL")
    assert answer.answer_kind == "factual_source"
    assert set(call.read_tools) == {row["scope"] for row in _dated_aapl_account_rows()}
    assert call.inputs["report_date"] == "2026-11-09"
    assert "benchmarkscore is 52.7/100" in answer.text
    assert "USD 341,92 met bronmoment 2026-11-20 20:58 UTC" in answer.text
    assert "historisch USD 351,19 met bronmoment 2026-11-09 19:03 UTC" in answer.text
    assert "geen geverifieerde uitvoeringskoers" in answer.text


def test_closed_market_account_followup_rechecks_both_sources():
    question = ("Eerder noemden we USD 351,19 om 19:03 UTC. Is dat nu de actuele AAPL-koers? "
                "Controleer opnieuw plan, score, marktbron, oud rapport en Paper-botstatus. "
                "Geef de twee UTC-bronmomenten en wijzig niets.")
    answer, call = _run(question, _dated_aapl_account_rows(), verified_asset="AAPL")
    assert answer.answer_kind == "factual_source"
    assert call.name == "get_active_plan_and_strategy"
    assert "2026-11-20 20:58 UTC" in answer.text
    assert "2026-11-09 19:03 UTC" in answer.text


def test_account_market_report_refuses_cross_asset_or_unlinked_sources():
    rows = _dated_aapl_account_rows()
    rows[1]["data"] = {**rows[1]["data"], "setup_id": 99}
    answer = render_account_market_report_facts({"results": rows}, symbol="AAPL")
    assert "niet eenduidig koppelen" in answer
    assert "341,92" not in answer


def test_named_paper_exit_facts_use_exact_owner_review_and_both_currencies():
    question = ("Wat was bij mijn trade-reflectie #77 de vastgelegde Paper-exitreden? "
                "Noem de oorspronkelijke koersvaluta, het opgeslagen eerste doel en de "
                "wisselkoers bij uitvoering. Alleen teruglezen; geen voorstel of actie.")
    trace = ({"name": "get_closed_trade_review", "result": {"results": [{
        "scope": "read_review_history", "status": "completed", "data": {"closed_trades": [
            {"review_id": 76, "environment": "paper", "paper_exit_evidence": {
                "trigger": "stop_loss", "source_price_currency": "USD",
                "saved_first_target": 999, "execution_fx_eur_per_unit": 0.5}},
            {"review_id": 77, "environment": "paper", "paper_exit_evidence": {
                "trigger": "first_target", "source_price_currency": "USD",
                "saved_first_target": 320, "execution_fx_eur_per_unit": 0.920000}},
        ]},
    }]}},)

    answer = render_closed_paper_exit_facts(question, trace)

    assert "trade-reflectie #77" in answer
    assert "eerste koersdoel" in answer
    assert "eerste doel was 320 USD" in answer
    assert "wisselkoers bij uitvoering was 0.92 EUR per USD" in answer
    assert "999" not in answer
    assert render_closed_paper_exit_facts(question.replace("#77", "#78"), trace) is None


def test_named_paper_exit_facts_require_verified_fx_and_paper_origin():
    question = ("Wat was bij mijn trade-reflectie #77 de vastgelegde Paper-exitreden? "
                "Noem de oorspronkelijke koersvaluta, het opgeslagen eerste doel en de "
                "wisselkoers bij uitvoering.")
    row = {"review_id": 77, "environment": "paper", "paper_exit_evidence": {
        "trigger": "stop_loss", "source_price_currency": "USD",
        "saved_first_target": 320, "execution_fx_eur_per_unit": None}}
    trace = ({"result": {"results": [{"scope": "read_review_history",
              "status": "completed", "data": {"closed_trades": [row]}}]}},)

    assert render_closed_paper_exit_facts(question, trace) is None
    row["paper_exit_evidence"]["execution_fx_eur_per_unit"] = 0.92
    row["environment"] = "live"
    assert render_closed_paper_exit_facts(question, trace) is None


def test_explicit_bot_id_selects_only_its_saved_decision():
    result = {"results": [{"scope": "read_review_history", "status": "completed",
                           "data": {"latest_bot_decisions": [
                               {"bot_id": 129, "symbol": "BTC", "is_live": False,
                                "action": "hold", "persistence_status": "completed",
                                "decision_at": "2026-11-16T08:45:18+00:00"},
                               {"bot_id": 131, "symbol": "BTC", "is_live": False,
                                "action": "buy", "persistence_status": "completed",
                                "decision_at": "2026-11-16T09:00:18+00:00"},
                           ]}}]}
    answer = render_bot_decision(result, symbol="BTC", paper=False, bot_id=129)
    assert "bot 129" in answer
    assert "09:45:18 CET" in answer
    assert "10:00:18 CET" not in answer


def test_historical_block_keeps_saved_and_guardrail_reasons_distinct():
    row = {
        "bot_id": 130, "symbol": "AAPL", "pair": "AAPL/USD",
        "bot_pair_bound": True, "is_live": False,
        "action": "hold", "safety_state": "blocked", "persistence_status": "skipped",
        "decision_at": "2026-12-14T22:45:00+00:00",
        "decision_reason": "De reguliere AAPL-beurssessie was gesloten.",
        "guardrail_reason": "De marktprijs is te oud voor een Paper-order.",
        "safety_reason": "De reguliere AAPL-beurssessie was gesloten.",
        "paper_order_filled": False,
    }
    result = {"results": [{"scope": "read_review_history", "status": "completed",
                           "data": {"referenced_bot_decisions": [row]}}]}
    answer = render_bot_decision(result, symbol="AAPL", paper=False, pair="AAPL/USD",
                                 bot_id=130, referenced_minute=True)
    assert "Reden: De reguliere AAPL-beurssessie was gesloten." in answer
    assert "Veiligheidsblokkade: De marktprijs is te oud voor een Paper-order." in answer
    assert "geen order" in answer


def test_factual_bot_read_separates_decision_market_from_legacy_bot_binding():
    row = {
        "bot_id": 129, "symbol": "BTC", "pair": "BTC/USDT",
        "bot_pair_bound": False, "is_live": False,
        "action": "hold", "persistence_status": "completed",
        "decision_at": "2026-12-15T10:00:00+00:00",
    }
    result = {"results": [{"scope": "read_review_history", "status": "completed",
                           "data": {"latest_bot_decisions": [row]}}]}
    answer = render_bot_decision(result, symbol="BTC", paper=False, bot_id=129)
    assert "bot 129 (BTC)" in answer
    assert "De beslismarkt was BTC/USDT" in answer
    assert "geen vast handelspaar bewezen" in answer
    assert "bot 129 (BTC/USDT)" not in answer
    explicit = render_bot_decision(result, symbol="BTC", paper=False,
                                   pair="BTC/USDT", bot_id=129)
    assert "bot 129 (BTC)" in explicit
    assert "De beslismarkt was BTC/USDT" in explicit
    assert "geen bewezen vast handelspaar" in explicit
    assert "bot 129 (BTC/USDT)" not in explicit
    conflict = {**row, "bot_pair_configured": True}
    conflict_result = {"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"latest_bot_decisions": [conflict]}}]}
    conflicted = render_bot_decision(conflict_result, symbol="BTC", paper=False,
                                     bot_id=129)
    assert "niet aan het vaste botpaar gekoppeld" in conflicted
    assert "geen vast handelspaar bewezen" not in conflicted


def test_clicked_paper_wait_card_uses_selected_decision_not_later_history():
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="selected-feed-test", model_led_coach=True)
    calls = []

    async def read(call):
        calls.append(call)
        return {"status": "completed", "results": [{"scope": "read_review_history",
            "status": "completed", "data": {
                "selected_feed_decision": {"symbol": "BTC", "pair": "BTC/USDT",
                    "action": "hold", "decision_at": "2026-11-16T06:00:18+00:00",
                    "paper_executed": False},
                "latest_bot_decisions": [{"symbol": "BTC", "action": "hold",
                    "decision_at": "2026-11-16T09:45:18+00:00"}],
            }}]}

    front.reads = read
    message = ("Bespreek dit opgeslagen Paper-botbesluit voor BTC: Je BTC-bot wacht · Paper. "
               "Controleer de beslissing en eventuele uitvoering in de botgeschiedenis.")
    result = asyncio.run(front.run(message=message, instructions="", conversation_context={}, force_read_repair=True,
        verified_asset="BTC", locale="nl", workspace_hints={"time_zone": "America/New_York"},
        feed_evidence=[{"source": "owner_scoped_feed",
            "facts": {"event_type": "bot_decision", "historical_notification": True,
                      "selection_origin": "current_run", "symbol": "BTC",
                      "historical_source_observed_at": "2026-11-16T06:00:18+00:00",
                      "historical_event_facts": {"action": "hold"}}}]))
    _native_source_contrast(message, result.response.tool_trace[0]["result"]["results"],
                            calls[0], verified_asset="BTC" if "BTC" in message else "AAPL")
    assert len(calls) == 1 and calls[0].read_tools == ("read_review_history",)
    assert "2026-11-16 01:00:18 EST (America/New_York)" in result.response.text
    assert "10:45" not in result.response.text
    assert "geen gevulde Paper-order" in result.response.text
    checked = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=message, result=result.response, locale="nl",
        user_time_zone="America/New_York"))
    assert checked.status == "completed", (checked.reason, checked.rejection_details)


def test_clicked_paper_card_without_owner_feed_context_fails_closed():
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="missing-feed-test", model_led_coach=True)
    result = asyncio.run(front.run(force_read_repair=True,
        message="Bespreek dit opgeslagen Paper-botbesluit voor AAPL: Je AAPL-bot wacht · Paper.",
        instructions="", conversation_context={}, verified_asset="AAPL", locale="nl",
    ))
    assert "kaart niet verifiëren" in result.response.text

    _native_missing_card_contrast()


def test_clicked_paper_sale_uses_selected_historical_decision_without_model_clock():
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="selected-sale-test", model_led_coach=True)
    calls = []

    async def read(call):
        calls.append(call)
        return {"status": "completed", "results": [{"scope": "read_review_history",
            "status": "completed", "data": {"selected_feed_decision": {
                "symbol": "AAPL", "action": "sell", "decision_at": "2026-11-10T14:45:00+00:00",
                "paper_executed": True, "filled_amount_eur": 393.01,
                "reasons": ["Opgeslagen stop geraakt"]}}}]}

    front.reads = read
    message = ("Controleer deze uitgevoerde Paper-verkoop voor AAPL in de botgeschiedenis, "
               "order en portefeuille. Leg uit of de positie echt is gesloten en bied een reflectievraag aan.")
    result = asyncio.run(front.run(message=message, instructions="", conversation_context={}, force_read_repair=True,
        verified_asset="AAPL", locale="nl", feed_evidence=[{"source": "owner_scoped_feed",
            "facts": {"event_type": "bot_decision", "historical_notification": True,
                      "selection_origin": "current_run", "symbol": "AAPL",
                      "historical_source_observed_at": "2026-11-10T14:45:00+00:00"}}]))
    _native_source_contrast(message, result.response.tool_trace[0]["result"]["results"],
                            calls[0], verified_asset="BTC" if "BTC" in message else "AAPL")
    assert len(calls) == 1 and calls[0].read_tools == ("read_review_history",)
    assert "Opgeslagen stop geraakt" in result.response.text
    assert "controleer de resterende hoeveelheid AAPL" in result.response.text
    checked = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=message, result=result.response, locale="nl"))
    assert checked.status == "completed", (checked.reason, checked.rejection_details)


def test_clicked_paper_card_without_matching_saved_decision_never_uses_latest():
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="unmatched-feed-test", model_led_coach=True)

    async def read(_call):
        return {"status": "completed", "results": [{"scope": "read_review_history",
            "status": "completed", "data": {"selected_feed_decision": None,
                "latest_bot_decisions": [{"symbol": "AAPL", "action": "hold",
                    "decision_at": "2026-11-16T09:45:18+00:00"}]}}]}

    front.reads = read
    result = asyncio.run(front.run(force_read_repair=True,
        message="Bespreek dit opgeslagen Paper-botbesluit voor AAPL.", instructions="",
        conversation_context={}, verified_asset="AAPL", locale="nl",
        feed_evidence=[{"source": "owner_scoped_feed", "facts": {
            "event_type": "bot_decision", "historical_notification": True,
            "selection_origin": "current_run", "symbol": "AAPL",
            "historical_event_facts": {"action": "hold"}}}],
    ))
    assert "niet aan een opgeslagen beslissing koppelen" in result.response.text
    assert "10:45" not in result.response.text

    _native_missing_card_contrast()


def test_clicked_paper_card_rejects_decision_from_later_source_moment():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "symbol": "BTC", "action": "hold", "decision_at": "2026-11-16T10:45:17+00:00",
            "paper_executed": False}}}]}, symbol="BTC",
        expected_source_at="2026-11-16T06:00:18+00:00")
    assert "hoort niet bij het bronmoment" in text
    assert "11:45" not in text


def test_clicked_paper_buy_card_keeps_verified_filled_amount():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "symbol": "AAPL", "action": "buy", "decision_at": "2026-11-10T14:45:00+00:00",
            "paper_executed": True, "filled_amount_eur": 393.01}}}]}, symbol="AAPL",
        expected_source_at="2026-11-10T14:45:00+00:00")
    assert "kopen (buy)" in text and "€393.01" in text


def test_clicked_weekly_paper_proposal_shows_amount_and_day_in_dutch():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "symbol": "ETH/EUR", "pair": "ETH/EUR", "action": "buy",
            "decision_at": "2026-12-13T23:00:18+00:00", "paper_executed": False,
            "proposal_amount_eur": 10,
            "reasons": ["Scheduled DCA amount selected from the confirmed plan"],
            "current_setup": {"setup_type": "dca", "dca_frequency": "weekly",
                              "dca_trigger_mode": "calendar", "dca_day": "1"},
        }}}]}, symbol="ETH", user_time_zone="Europe/Amsterdam")
    assert "2026-12-14 00:00:18 CET" in text
    assert "koopvoorstel was €10" in text
    assert "maandag als koopdag" in text
    assert "Het periodieke aankoopbedrag volgt je bevestigde plan" in text
    assert "Scheduled DCA" not in text
    assert "geen gevulde Paper-order bevestigd" in text


def test_legacy_houd_vast_action_is_a_selected_wait_card():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "symbol": "AAPL", "action": "houd_vast",
            "decision_at": "2026-11-16T06:00:18+00:00", "paper_executed": False,
        "reasons": ["Score buiten de opgeslagen koopzone"]}}}]}, symbol="AAPL",
        user_time_zone="Europe/Amsterdam")
    assert "wachten (hold)" in text
    assert "2026-11-16 07:00:18 CET" in text
    assert "Score buiten de opgeslagen koopzone" in text
    assert "controleer of er een nieuwe score voor AAPL beschikbaar is" in text


def test_selected_paper_card_does_not_repeat_identical_saved_reasons():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "symbol": "AAPL", "action": "hold",
            "decision_at": "2026-11-16T06:00:18+00:00", "paper_executed": False,
            "reasons": ["Score buiten de koopzone.", "score buiten de koopzone", "Beurs gesloten"],
        }}}]}, symbol="AAPL")
    assert text.count("Score buiten de koopzone") == 1
    assert "Beurs gesloten" in text


def test_clicked_filled_paper_exit_offers_reflection_without_claiming_flat_position():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "symbol": "AAPL", "action": "sell", "decision_at": "2026-11-10T14:45:00+00:00",
            "paper_executed": True, "filled_amount_eur": 393.01,
            "reasons": ["Opgeslagen stop geraakt"]}}}]}, symbol="AAPL",
        expected_source_at="2026-11-10T14:45:00+00:00")
    assert "Opgeslagen stop geraakt" in text
    assert "niet dat de hele positie is gesloten" in text
    assert "controleer de resterende hoeveelheid AAPL" in text


def test_clicked_paper_decision_uses_user_time_zone_and_one_review_question():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "pair": "BTC/USDT", "action": "hold",
            "decision_at": "2026-11-16T06:00:18+00:00", "paper_executed": False,
            "reasons": ["Score buiten de opgeslagen koopzone"]}}}]}, symbol="BTC",
        user_time_zone="America/New_York")
    assert "2026-11-16 01:00:18 EST (America/New_York)" in text
    assert "Europe/Amsterdam" not in text
    assert "Volgende stap: controleer of er een nieuwe score" in text
    assert "Wil je" not in text
    assert "BTC/USDT" in text


def test_clicked_paper_wait_card_gives_current_setup_and_price_recovery_step():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "pair": "AAPL/USD", "action": "hold", "decision_at": "2026-12-12T18:30:18+00:00",
            "paper_executed": False,
            "reasons": ["De marktprijs is te oud voor een Paper-order"],
            "current_setup": {"min_benchmark_score": 61, "max_benchmark_score": 75},
        }}}]}, symbol="AAPL", user_time_zone="Europe/Amsterdam")
    assert "geen gevulde Paper-order" in text
    assert "huidige setup voor AAPL/USD vraagt een score van 61–75/100" in text
    assert "na een nieuwe koersupdate voor AAPL/USD" in text
    assert "Wil je dat ik" not in text


def test_clicked_legacy_paper_card_labels_current_bot_rule_without_inventing_pair():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "symbol": "AAPL", "pair": None, "action": "hold",
            "decision_at": "2026-12-11T22:45:33+00:00", "paper_executed": False,
            "reasons": ["De marktprijs is te oud voor een Paper-order"],
            "current_setup": {"min_benchmark_score": 61, "max_benchmark_score": 75},
            "current_setup_label": "AAPL",
        }}}]}, symbol="AAPL", user_time_zone="Europe/Amsterdam")
    assert "huidige setup van deze bot voor AAPL gebruikt een score van 61–75/100" in text
    assert "AAPL/USD" not in text
    assert "na een nieuwe koersupdate voor AAPL" in text


def test_clicked_paper_wait_card_rejects_invalid_current_setup_bounds():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "symbol": "AAPL", "action": "hold", "decision_at": "2026-12-12T18:30:18+00:00",
            "paper_executed": False, "reasons": ["De marktprijs is te oud"],
            "current_setup": {"min_benchmark_score": 75, "max_benchmark_score": 61},
        }}}]}, symbol="AAPL")
    assert "scorevoorwaarde" not in text
    assert "nieuwe koersupdate voor AAPL" in text


def test_clicked_paper_wait_card_does_not_treat_price_limit_as_stale_quote():
    from backend.services.finn_v2_factual_source_answer import render_selected_paper_feed_decision
    text = render_selected_paper_feed_decision({"results": [{"scope": "read_review_history",
        "status": "completed", "data": {"selected_feed_decision": {
            "symbol": "AAPL", "action": "hold", "decision_at": "2026-12-12T18:30:18+00:00",
            "paper_executed": False,
            "reasons": ["Koers boven opgeslagen instapgrens", "Score ontbreekt"],
            "source_row_changed": True,
        }}}]}, symbol="AAPL")
    assert "nieuwe koersupdate" not in text
    assert "controleer of er een nieuwe score voor AAPL beschikbaar is" in text
    assert "opgeslagen besluit is later opnieuw beoordeeld" in text
    assert "beslisregel is later bijgewerkt" not in text


def test_latest_btc_paper_decision_uses_the_persisted_row():
    message = ("Wat is het laatste opgeslagen besluit van mijn BTC Paper-bot? "
               "Noem actie, besluitmoment met CET/CEST en of dit een historische of actuele beoordeling is.")
    response, call = _run(message, [{"scope": "read_review_history", "status": "completed", "data": {
        "latest_bot_decisions": [
            {"symbol": "BTC", "bot_name": "BTC Paper", "is_live": False, "action": "hold",
             "persistence_status": "planned", "decision_at": "2026-10-18T07:48:54+00:00"},
            {"symbol": "BTC", "bot_name": "BTC Live", "is_live": True, "action": "buy",
             "persistence_status": "completed", "decision_at": "2026-11-13T19:00:00+00:00"},
        ],
    }}])
    assert call.read_tools == ("read_review_history",)
    assert call.inputs["_latest_bot_decisions_only"] is True
    assert "2026-10-18 09:48:54 CEST" in response.text
    assert "geen order" in response.text and "historische" in response.text
    assert "BTC Live" not in response.text


def test_short_bot_reason_rechecks_current_bot_page_after_failed_prior_turn():
    response, call = _run(
        "Wat was de exacte reden?",
        [{"scope": "read_review_history", "status": "completed", "data": {
            "latest_bot_decisions": [{
                "symbol": "AAPL", "bot_name": "AAPL Paper", "is_live": False,
                "action": "hold", "persistence_status": "planned",
                "decision_at": "2026-11-20T17:45:00+00:00",
                "safety_reason": "Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.",
            }],
        }}], verified_asset="AAPL", workspace_hints={"page": "/bot"},
    )
    assert call.inputs["_latest_bot_decisions_only"] is True
    assert "Opgeslagen setupvoorwaarden passen niet" in response.text
    assert "Welke bot" not in response.text


def test_missing_historical_botcheck_names_the_available_report():
    from backend.services.finn_v2_factual_source_answer import render_report_bot_check_comparison
    answer = render_report_bot_check_comparison({"results": [
        {"scope": "read_review_history", "status": "completed",
         "data": {"referenced_bot_decisions": []}},
        {"scope": "read_latest_report", "status": "completed",
         "data": {"generated_at": "2026-11-19T04:21:00+00:00"}},
    ]}, symbol="AAPL", message=(
        "Vergelijk mijn AAPL-botcheck op 19 november rond 10:00 CET met "
        "mijn dagrapport van 05:21 CET."))
    assert "dagrapport van 2026-11-19 05:21:00 CET" in answer
    assert "botcheck ontbreekt" in answer

    response, call = _run(
        "Vergelijk de AAPL-botcheck van 19 november 2026 rond 10:00 CET met "
        "het AAPL-dagrapport van 19 november 2026 om 05:21 CET. Welke bron "
        "heb je werkelijk? Als een bron ontbreekt, noem precies welke en "
        "vervang hem niet door een later rapport. Voer niets uit.",
        [{"scope": "read_review_history", "status": "completed",
          "data": {"referenced_bot_decisions": []}},
         {"scope": "read_latest_report", "status": "completed",
          "data": {"generated_at": "2026-11-19T04:21:00+00:00"}}],
        verified_asset="AAPL",
    )
    assert call.inputs["report_date"] == "2026-11-19"
    assert "dagrapport van 2026-11-19 05:21:00 CET" in response.text

    later = render_report_bot_check_comparison({"results": [
        {"scope": "read_review_history", "status": "completed",
         "data": {"referenced_bot_decisions": []}},
        {"scope": "read_latest_report", "status": "completed",
         "data": {"generated_at": "2026-11-19T19:08:00+00:00"}},
    ]}, symbol="AAPL", message=(
        "Vergelijk de AAPL-botcheck van 19 november 2026 rond 10:00 CET met "
        "het AAPL-dagrapport van 19 november 2026 om 05:21 CET."))
    assert "niet het genoemde uitleesmoment 05:21" in later
    assert "Het specifiek gevraagde rapport is daarmee niet geverifieerd" in later
    assert "20:08" not in later
    assert "botcheck is niet gevonden" in later


def test_report_and_bot_dates_bind_separately_with_explicit_pair():
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor

    question = (
        "Vergelijk het opgeslagen dagrapport van 14 december 2026 om 05:21 CET over BTC/EUR "
        "met het historische botbesluit van bot 304 op 27 november 2026 om 10:08 CET "
        "en de afzonderlijke uitgevoerde trade. Welke bron zegt wat, en wat is nu onzeker? Lees alleen."
    )
    assert FinnResponsesFrontDoor._referenced_bot_check_minute(question) == "2026-11-27T09:08:00+00:00"
    response, call = _run(
        question,
        [{"scope": "read_review_history", "status": "completed", "data": {
            "referenced_bot_decisions": [{
                "bot_id": 304, "decision_id": 44, "symbol": "BTC", "pair": "BTC/EUR",
                "action": "buy", "decision_at": "2026-11-27T09:08:00.123+00:00",
                "safety_reason": "Scheduled DCA amount selected from the confirmed plan",
            }, {
                "bot_id": 305, "decision_id": 45, "symbol": "BTC", "pair": "BTC/USDT",
                "action": "hold", "decision_at": "2026-11-27T09:08:20+00:00",
                "safety_reason": "Ander handelspaar",
            }],
            "paper_fills": [{
                "bot_id": 304, "decision_id": None, "symbol": "BTC", "pair": None,
                "side": "buy", "filled_qty": "0.00017557",
                "executed_at": "2026-11-27T09:08:45+00:00",
                "displayed_trade_amount_eur": "9.8754016662", "filled_amount_eur": "9.90",
            }],
        }},
         {"scope": "read_latest_report", "status": "completed", "data": {
             "report_date": "2026-12-14", "generated_at": "2026-12-14T04:21:00+00:00",
             "score_source_snapshot": {"report_v2": {"automation": {"bots": [{
                 "bot_id": 304, "symbol": "BTC", "trading_pair": "BTC/EUR",
                 "latest_decision": {"id": 44, "at": "2026-11-27T09:08:00+00:00",
                                     "reason": "Scheduled DCA amount selected from the confirmed plan",
                                     "reason_key": "scheduled_dca_amount"},
             }]}}},
         }}],
        verified_asset="BTC", workspace_hints={"page": "/bot", "symbol": "BTC", "trading_pair": "BTC/USDT"},
    )
    assert call.inputs["_decision_window_start_utc"] == "2026-11-27T09:08:00+00:00"
    assert call.inputs["report_date"] == "2026-12-14"
    assert call.inputs["pair"] == "BTC/EUR"
    assert "0.00017557 BTC" in response.text
    assert "los van het voorstel" in response.text
    assert "berekend tradebedrag" in response.text
    assert "€9,88" in response.text and "€9,90" in response.text
    assert "€9,8754016662" not in response.text
    assert "Scheduled DCA amount" not in response.text
    assert "BTC/EUR-dagrapport" in response.text
    assert "niet eenduidig" not in response.text
    assert "Ander handelspaar" not in response.text
    assert "hetzelfde eerdere botbesluit" in response.text
    verified = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=question, result=response, locale="nl",
    ))
    assert verified.status == "completed", (verified.reason, verified.rejection_details)
    prior = {"owner_user_id": 7, "terminal_status": "completed",
             "tool_trace": response.tool_trace}
    followup, followup_call = _run(
        "Welk paar en welke twee momenten zijn hier tegenstrijdig?",
        response.tool_trace[0]["result"]["results"],
        verified_asset="BTC",
        workspace_hints={"page": "/bot", "symbol": "BTC", "trading_pair": "BTC/USDT"},
        previous_response=prior,
    )
    assert followup_call.inputs["pair"] == "BTC/EUR"
    assert "BTC/EUR-dagrapport" in followup.text
    assert "bronmomenten spreken elkaar tegen" not in followup.text
    explicit_followup, explicit_call = _run(
        "Bedoel je in die rapportvergelijking BTC/EUR of BTC/USDT? En welke twee "
        "bronmomenten spreken volgens jou precies tegen? Lees alleen.",
        response.tool_trace[0]["result"]["results"], verified_asset="BTC",
        workspace_hints={"page": "/bot", "symbol": "BTC", "trading_pair": "BTC/USDT"},
        previous_response=prior,
    )
    assert explicit_call.inputs["pair"] == "BTC/EUR"
    assert "Ik bedoel BTC/EUR voor het dagrapport en het botbesluit" in explicit_followup.text
    assert "het botpaar alleen bewijst haar orderpaar niet" in explicit_followup.text
    assert "Het handelspaar van die order is niet opgeslagen" in explicit_followup.text
    assert "Een directe koppeling aan dit voorstel is niet vastgelegd" in explicit_followup.text
    assert "bronmomenten spreken elkaar tegen" not in explicit_followup.text
    known_results = copy.deepcopy(response.tool_trace[0]["result"]["results"])
    known_fill = known_results[0]["data"]["paper_fills"][0]
    known_fill["pair"] = "BTC/EUR"
    known_fill["decision_id"] = 44
    known_first, _ = _run(question, known_results, verified_asset="BTC")
    known_followup, _ = _run(
        "Bedoel je in die rapportvergelijking BTC/EUR of BTC/USDT? En welke twee "
        "bronmomenten spreken volgens jou precies tegen? Lees alleen.",
        known_results, verified_asset="BTC",
        previous_response={"owner_user_id": 7, "terminal_status": "completed",
                           "tool_trace": known_first.tool_trace},
    )
    assert "Bij dit besluit staat een gevulde Paper-koop" in known_followup.text
    assert "Het handelspaar van die order is niet opgeslagen" not in known_followup.text
    assert "Een directe koppeling aan dit voorstel is niet vastgelegd" not in known_followup.text
    changed_results = copy.deepcopy(response.tool_trace[0]["result"]["results"])
    changed_results[1]["data"]["generated_at"] = "2026-12-14T05:21:00+00:00"
    changed_followup, _ = _run(
        "Welk paar en welke twee momenten zijn hier tegenstrijdig?",
        changed_results, verified_asset="BTC", previous_response=prior,
    )
    assert "sinds mijn vorige antwoord gewijzigd" in changed_followup.text
    assert "hetzelfde eerdere botbesluit" not in changed_followup.text
    changed_decision_results = copy.deepcopy(response.tool_trace[0]["result"]["results"])
    changed_decision_results[0]["data"]["referenced_bot_decisions"][0]["safety_reason"] = "Nieuw besluit"
    changed_decision_followup, _ = _run(
        "Welk paar en welke twee momenten zijn hier tegenstrijdig?",
        changed_decision_results, verified_asset="BTC", previous_response=prior,
    )
    assert "botbesluit voor BTC/EUR is sinds mijn vorige antwoord gewijzigd" in changed_decision_followup.text
    assert "Nieuw besluit" not in changed_decision_followup.text


def test_report_followup_does_not_borrow_prior_selectors_for_new_pair_bot_or_date():
    followup = FinnResponsesFrontDoor._report_comparison_anaforic_followup
    assert followup("Welk paar en welke twee momenten zijn hier tegenstrijdig?")
    assert not followup("Welk handelspaar en welke momenten zijn tegenstrijdig voor BTC/USDT?")
    assert not followup("Welk paar en welke momenten zijn tegenstrijdig bij bot 305?")
    assert not followup("Welk paar en welke momenten zijn tegenstrijdig in het rapport van 15 december 2026?")
    assert not followup("Welk paar en welke momenten waren vorige maandag tegenstrijdig?")
    assert not followup("Welk paar en welke momenten zijn in het weekrapport tegenstrijdig?")
    assert not followup("Welk paar en welke twee momenten zijn hier om 11:30 CET tegenstrijdig?")
    assert followup("Bedoel je in die rapportvergelijking BTC/EUR of BTC/USDT? "
                    "En welke twee bronmomenten spreken volgens jou precies tegen? Lees alleen.")
    assert not followup("Bedoel je in die rapportvergelijking BTC/EUR of BTC/USDT van "
                        "15 december? Welke momenten spreken tegen?")


def test_completed_report_comparison_can_be_recovered_without_ui_cursor_only_for_same_owner_conversation():
    from backend.services.finn_v2_run_service import _trusted_latest_factual_response

    trace = [{"name": "get_decision_history", "result": {"results": [
        {"scope": "read_review_history", "status": "completed", "data": {}},
        {"scope": "read_latest_report", "status": "completed", "data": {}},
    ]}}]
    contract = SimpleNamespace(user_id=7, conversation_id="conversation-1", run_id="run-1",
                               state_json={"terminal_status": "completed", "responses_exchange": {
                                   "answer_kind": "factual_source", "tool_trace": trace,
                               }, "terminal_response": {"content": "eerder antwoord"}})
    recovered = _trusted_latest_factual_response(
        contract, user_id=7, conversation_id="conversation-1",
    )
    assert recovered["owner_user_id"] == 7 and recovered["tool_trace"] == trace
    assert recovered["response_id"] is None
    assert _trusted_latest_factual_response(contract, user_id=8, conversation_id="conversation-1") is None
    assert _trusted_latest_factual_response(contract, user_id=7, conversation_id="conversation-2") is None
    contract.state_json["responses_exchange"]["answer_kind"] = "free_text"
    assert _trusted_latest_factual_response(contract, user_id=7, conversation_id="conversation-1") is None


def test_report_clock_is_not_used_as_historical_bot_clock_or_date():
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor

    assert FinnResponsesFrontDoor._referenced_bot_check_minute(
        "Vergelijk het botbesluit in het dagrapport van 14 december 2026 om 05:21 CET "
        "met de botcheck van bot 304 op 27 november 2026 om 10:08 CET."
    ) == "2026-11-27T09:08:00+00:00"
    assert FinnResponsesFrontDoor._referenced_bot_check_minute(
        "Vergelijk het dagrapport van 14 december 2026 om 05:21 CET "
        "met bot 304 zijn check om 10:08 CET."
    ) is None


def test_report_comparison_requires_exact_pair_and_nearby_trade():
    from backend.services.finn_v2_factual_source_answer import render_report_bot_check_comparison

    question = ("Vergelijk het dagrapport van 14 december 2026 om 05:21 CET over BTC/EUR "
                "met bot 304 op 27 november 2026 om 10:08 CET en de trade.")
    history = {"referenced_bot_decisions": [{
        "bot_id": 304, "decision_id": 44, "symbol": "BTC", "pair": "BTC/EUR",
        "decision_at": "2026-11-27T09:08:00+00:00", "safety_reason": "Voorstel",
    }], "paper_fills": [{
        "bot_id": 304, "decision_id": None, "symbol": "BTC", "pair": None,
        "side": "buy", "filled_qty": "0.99", "executed_at": "2026-12-01T10:00:00+00:00",
    }]}
    report = {"generated_at": "2026-12-14T04:21:00+00:00",
              "score_source_snapshot": {"report_v2": {"automation": {"bots": [{
                  "bot_id": 304, "symbol": "BTC", "trading_pair": None,
                  "latest_decision": {"at": "2026-11-27T09:08:00+00:00", "reason": "Voorstel"},
              }]}}}}
    result = {"results": [
        {"scope": "read_review_history", "status": "completed", "data": history},
        {"scope": "read_latest_report", "status": "completed", "data": report},
    ]}
    unknown_pair = render_report_bot_check_comparison(
        result, symbol="BTC", message=question, pair="BTC/EUR", bot_id=304,
    )
    assert "Handelspaar" in unknown_pair or "handelspaar" in unknown_pair
    assert "0.99" not in unknown_pair
    report["score_source_snapshot"]["report_v2"]["automation"]["bots"][0]["trading_pair"] = "BTC/EUR"
    known_pair = render_report_bot_check_comparison(
        result, symbol="BTC", message=question, pair="BTC/EUR", bot_id=304,
    )
    assert "0.99" not in known_pair
    report_decision = report["score_source_snapshot"]["report_v2"]["automation"]["bots"][0]["latest_decision"]
    report_decision["id"] = 45
    different_id = render_report_bot_check_comparison(
        result, symbol="BTC", message=question, pair="BTC/EUR", bot_id=304,
    )
    assert "zonder gelijk besluit-ID" in different_id
    assert "hetzelfde eerdere botbesluit" not in different_id
    report_decision["id"] = 44
    report_decision["at"] = "2026-11-27T09:09:00+00:00"
    conflicting_time = render_report_bot_check_comparison(
        result, symbol="BTC", message=question, pair="BTC/EUR", bot_id=304,
    )
    assert "bronmomenten spreken elkaar tegen" in conflicting_time
    assert "hetzelfde eerdere botbesluit" not in conflicting_time


def test_report_bot_comparison_keeps_displayed_and_raw_block_reasons_distinct():
    from backend.services.finn_v2_factual_source_answer import render_report_bot_check_comparison

    answer = render_report_bot_check_comparison({"results": [
        {"scope": "read_review_history", "status": "completed", "data": {
            "referenced_bot_decisions": [{
                "bot_id": 130, "symbol": "AAPL", "action": "hold",
                "decision_at": "2026-11-21T09:15:17+00:00",
                "safety_state": "blocked",
                "decision_reason": "De reguliere AAPL-beurssessie was gesloten.",
                "guardrail_reason": "De marktprijs is te oud voor een Paper-order.",
                "safety_reason": "De reguliere AAPL-beurssessie was gesloten.",
            }],
        }},
        {"scope": "read_latest_report", "status": "completed", "data": {
            "report_date": "2026-11-21",
            "generated_at": "2026-11-21T04:39:26+00:00",
            "score_source_snapshot": {
                "report_v2": {
                    "automation": {
                        "bots": [{
                            "bot_id": 130, "symbol": "AAPL", "latest_decision": {
                                "at": "2026-11-21T04:30:32+00:00",
                                "reason": "De marktprijs is te oud voor een Paper-order.",
                                "block_code": "market_price_stale",
                            },
                        }],
                    },
                },
            },
        }},
    ]}, symbol="AAPL", message=(
        "Vergelijk de AAPL-botbeslissing in het dagrapport van 21 november om 05:39 CET "
        "met de latere botcheck van 10:15 CET. Noem de exacte opgeslagen reden."
    ))
    assert "Het botbesluit daarin is van" in answer
    assert "05:30" in answer
    assert "Geen recente marktprijs beschikbaar voor deze beoordeling." in answer
    assert "De ruwe opgeslagen botreden in de rapportsnapshot luidt: " \
           "De marktprijs is te oud voor een Paper-order." in answer
    assert "afzonderlijke botcheck van" in answer and "10:15" in answer
    assert "De reguliere AAPL-beurssessie was gesloten" in answer
    assert "De veiligheidsblokkade bij die botcheck luidt: " \
           "De marktprijs is te oud voor een Paper-order." in answer


def test_multi_asset_report_bot_without_report_decision_still_shows_current_check():
    from backend.services.finn_v2_factual_source_answer import render_multi_asset_report_bot_comparison

    result = {"results": [
        {"scope": "read_latest_report", "status": "completed", "data": {
            "report_date": "2026-11-21", "generated_at": "2026-11-21T04:39:26+00:00",
            "score_source_snapshot": {"report_v2": {"automation": {"bots": [
                {"bot_id": 130, "symbol": "AAPL", "is_live": False,
                 "latest_decision": None},
            ]}}},
        }},
        {"scope": "read_review_history", "status": "completed", "data": {
            "latest_bot_decisions": [
                {"bot_id": 130, "symbol": "AAPL", "is_live": False,
                 "decision_at": "2026-11-21T09:15:17+00:00",
                 "safety_reason": "Koerscontrole tijdens de latere Paper-check"},
            ],
        }},
    ]}
    answer = render_multi_asset_report_bot_comparison([result], symbols=("AAPL", "BTC"))
    assert "geen besluit in de rapportmomentopname" in answer
    assert "10:15:17 CET" in answer
    assert "Koerscontrole tijdens de latere Paper-check" in answer


def test_blocked_bot_decision_reports_safety_outcome_and_reason():
    response, _ = _run(
        "Wat is het laatste opgeslagen besluit van mijn ETH Paper-bot? "
        "Noem de veiligheidsstatus en reden.",
        [{"scope": "read_review_history", "status": "completed", "data": {
            "latest_bot_decisions": [{
                "symbol": "ETH", "bot_name": "ETH Paper", "is_live": False,
                "action": "hold", "persistence_status": "completed",
                "decision_at": "2026-11-14T22:45:00+00:00",
                "safety_state": "blocked",
                "safety_reason_code": "conversion_unavailable",
                "safety_reason": "Een recente USD/EUR-omrekening ontbreekt.",
            }],
        }}],
    )
    assert "trade geblokkeerd / geen order" in response.text
    assert "Een recente USD/EUR-omrekening ontbreekt" in response.text
    assert "geen order (hold)" not in response.text


def test_report_and_current_pair_sources_keep_separate_cet_moments():
    message = ("Vergelijk mijn dagrapport van 14 november voor BTC/EUR met de nieuwste BTC/EUR-koers. "
               "Noem apart rapportmoment, koersbron in het rapport en huidige koersbronmoment in CET, "
               "en onderscheid historisch van actueel.")
    response, call = _run(message, [
        {"scope": "read_latest_report", "status": "completed", "data": {
            "report_date": "2026-11-14", "generated_at": "2026-11-14T04:33:08+00:00",
            "score_source_snapshot": {"assets": [{"symbol": "BTC", "pair": "BTC/EUR",
                "market_snapshot": {"as_of": "2026-11-14T04:29:59+00:00"}}]},
        }},
        {"scope": "read_market_snapshot", "status": "completed", "data": {
            "symbol": "BTC", "quote_currency": "EUR", "price": 66600,
            "source_observed_at_utc": "2026-11-14T11:19:57+00:00",
        }},
    ], verified_asset="BTC")
    assert call.read_tools == ("read_latest_report", "read_market_snapshot")
    assert call.inputs["quote_currency"] == "EUR"
    assert call.inputs["report_date"] == "2026-11-14"
    assert "2026-11-14 05:33:08 CET" in response.text
    assert "2026-11-14 05:29:59 CET" in response.text
    assert "2026-11-14 12:19:57 CET" in response.text


def test_first_natural_report_indicator_question_reads_both_sources():
    message = ("In het AAPL-dagrapport staat een 50-daags gemiddelde. Leg dat naast wat "
               "Analyse nu voor dezelfde indicator kan lezen. Gaat het om een nieuwe koersdag "
               "of om een latere revisie/uitlezing van dezelfde broncandle? "
               "Noem beide waarden en de drie relevante momenten. Doe geen voorstel of wijziging.")
    response, call = _run(message, [
        {"scope": "read_latest_report", "status": "completed", "data": {
            "report_date": "2026-11-14", "generated_at": "2026-11-14T04:21:34+00:00",
            "score_source_snapshot": {"assets": [{"symbol": "AAPL", "verified_indicator_evidence": {
                "technical": {
                    "ma_50": {"value": 1.0575293, "source_observed_at": "2026-11-13T00:00:00+00:00"},
                    "rsi": {"value": 58.46, "source_observed_at": "2026-11-13T00:00:00+00:00"},
                },
            }}]},
        }},
        {"scope": "read_technical_snapshot", "status": "completed", "data": {
            "symbol": "AAPL", "read_at": "2026-11-14T13:16:23+00:00",
            "items": [
                {"indicator": "ma_50", "value": 1.0508311,
                 "source_observed_at": "2026-11-13T00:00:00+00:00"},
                {"indicator": "rsi", "value": 58.46,
                 "source_observed_at": "2026-11-13T00:00:00+00:00"},
            ],
        }},
    ], verified_asset="AAPL")
    assert call.read_tools == ("read_latest_report", "read_technical_snapshot")
    assert call.inputs["asset"] == "AAPL"
    assert "1.0575293" in response.text and "1.0508311" in response.text
    assert "2026-11-14 05:21:34 CET" in response.text
    assert "2026-11-14 14:16:23 CET" in response.text
    assert "2026-11-13 01:00:00 CET" in response.text
    assert "geen nieuwe candle" in response.text
    assert "RSI" not in response.text


def test_report_indicator_comparison_keeps_exact_pair_and_other_indicator():
    message = "Vergelijk de RSI in mijn dagrapport van 14 november voor ETH/EUR met de huidige RSI in Analyse."
    response, call = _run(message, [
        {"scope": "read_latest_report", "status": "completed", "data": {
            "report_date": "2026-11-14", "generated_at": "2026-11-14T06:00:00+00:00",
            "score_source_snapshot": {"assets": [
                {"symbol": "ETH", "pair": "ETH/USDT", "verified_indicator_evidence": {
                    "technical": {"rsi": {"value": 20, "source_observed_at": "2026-11-13T00:00:00+00:00"}}}},
                {"symbol": "ETH", "pair": "ETH/EUR", "verified_indicator_evidence": {
                    "technical": {"rsi": {"value": 30, "source_observed_at": "2026-11-13T00:00:00+00:00"}}}},
            ]},
        }},
        {"scope": "read_technical_snapshot", "status": "completed", "data": {
            "symbol": "ETH", "pair": "ETH/EUR", "read_at": "2026-11-14T10:00:00+00:00",
            "items": [{"indicator": "rsi", "value": 35,
                       "source_observed_at": "2026-11-14T00:00:00+00:00"}],
        }},
    ], verified_asset="ETH")
    assert call.inputs["quote_currency"] == "EUR"
    assert call.inputs["report_date"] == "2026-11-14"
    assert "ETH/EUR" in response.text and "RSI" in response.text
    assert "rapportwaarde 30" in response.text and "huidige uitlezing 35" in response.text
    assert "rapportwaarde 20" not in response.text
    assert "verschillende candles" in response.text


def test_report_indicator_comparison_does_not_choose_between_two_saved_pairs():
    message = "Vergelijk mijn BTC-dagrapport met de huidige RSI in Analyse."
    response, call = _run(message, [
        {"scope": "read_latest_report", "status": "completed", "data": {
            "report_date": "2026-11-14", "generated_at": "2026-11-14T06:00:00+00:00",
            "score_source_snapshot": {"assets": [
                {"symbol": "BTC", "pair": "BTC/EUR", "verified_indicator_evidence": {
                    "technical": {"rsi": {"value": 31, "source_observed_at": "2026-11-13T00:00:00+00:00"}}}},
                {"symbol": "BTC", "pair": "BTC/USDT", "verified_indicator_evidence": {
                    "technical": {"rsi": {"value": 26, "source_observed_at": "2026-11-13T00:00:00+00:00"}}}},
            ]},
        }},
        {"scope": "read_technical_snapshot", "status": "completed", "data": {
            "symbol": "BTC", "pair": "BTC/EUR", "read_at": "2026-11-14T10:00:00+00:00",
            "items": [{"indicator": "rsi", "value": 35,
                       "source_observed_at": "2026-11-14T00:00:00+00:00"}],
        }},
    ], verified_asset="BTC")
    assert call.inputs == {"asset": "BTC"}
    assert "niet eenduidig koppelen" in response.text
    assert "31" not in response.text and "26" not in response.text


def test_report_indicator_comparison_reports_only_the_missing_source():
    message = "Vergelijk de huidige AAPL RSI met die in mijn dagrapport."
    response, call = _run(message, [
        {"scope": "read_latest_report", "status": "completed", "data": {
            "report_date": "2026-11-14", "generated_at": "2026-11-14T04:21:34+00:00",
            "score_source_snapshot": {"assets": [{"symbol": "AAPL"}]},
        }},
        {"scope": "read_technical_snapshot", "status": "unavailable", "reason": "tool_timeout"},
    ], verified_asset="AAPL")
    assert call.read_tools == ("read_latest_report", "read_technical_snapshot")
    assert "huidige indicatoren: de bron reageerde niet op tijd" in response.text
    assert "dagrapport: " not in response.text


def test_report_indicator_comparison_does_not_parse_unmeasured_report_copy():
    message = "Vergelijk de huidige AAPL RSI met die in mijn dagrapport."
    response, _ = _run(message, [
        {"scope": "read_latest_report", "status": "completed", "data": {
            "report_date": "2026-11-14", "generated_at": "2026-11-14T04:21:34+00:00",
            "score_source_snapshot": {"assets": [{"symbol": "AAPL", "verified_indicator_evidence": []}]},
        }},
        {"scope": "read_technical_snapshot", "status": "completed", "data": {
            "symbol": "AAPL", "read_at": "2026-11-14T10:00:00+00:00",
            "items": [{"indicator": "rsi", "value": 58.46,
                       "source_observed_at": "2026-11-13T00:00:00+00:00"}],
        }},
    ], verified_asset="AAPL")
    assert "geen technische indicator met zowel rapport- als huidige meetwaarde" in response.text
    assert "58.46" not in response.text


def test_technical_request_detection_uses_active_indicator_catalog():
    assert mentions_technical_indicator("vergelijk MACD HIST PCT met mijn rapport")
    assert mentions_technical_indicator("50-daags gemiddelde in Analyse")
    assert not mentions_technical_indicator("vergelijk mijn rapport met de huidige koers")


def test_latest_aapl_quote_reports_friday_source_on_weekend(monkeypatch):
    import backend.services.finn_v2_factual_source_answer as factual

    class Saturday(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 14, 12, tzinfo=timezone.utc)

    monkeypatch.setattr(factual, "datetime", Saturday)
    message = "Wat is de nieuwste AAPL-koers? Noem prijs, databron, exact bronmoment in CET/CEST en beursstatus."
    response, call = _run(message, [{"scope": "read_market_snapshot", "status": "completed", "data": {
        "symbol": "AAPL", "price": 356.4, "quote_currency": "USD",
        "price_provider": "twelve_data", "source_observed_at_utc": "2026-11-13T21:00:00+00:00",
    }}], verified_asset="AAPL")
    assert call.read_tools == ("read_market_snapshot",)
    assert "356.4 USD" in response.text
    assert "2026-11-13 22:00:00 CET" in response.text
    assert "gesloten" in response.text


def test_last_available_aapl_quote_for_planning_uses_dated_market_read():
    message = ("Wat is de laatst beschikbare AAPL-koers in USD met bronmoment? "
               "Gebruik die alleen voor planning; dit is geen actuele uitvoeringskoers. "
               "Plaats geen order.")
    response, call = _run(message, [{
        "scope": "read_market_snapshot", "status": "completed", "data": {
            "symbol": "AAPL", "price": 341.92, "quote_currency": "USD",
            "source_observed_at": "2026-11-20T20:58:00+00:00",
        },
    }], verified_asset="AAPL")
    assert call.read_tools == ("read_market_snapshot",)
    assert response.answer_kind == "factual_source"
    assert "341.92 USD" in response.text
    assert "2026-11-20 21:58:00 CET" in response.text


def test_explicit_pair_quote_keeps_exact_market_currency():
    message = ("Wat is de nieuwste BTC/USDT-koers? Noem prijs, valuta en exact "
               "bronmoment in CET/CEST.")
    response, call = _run(message, [{"scope": "read_market_snapshot", "status": "completed", "data": {
        "symbol": "BTC", "quote_currency": "USDT", "price": 74000,
        "source_observed_at": "2026-11-14T11:19:57+00:00",
    }}], verified_asset="BTC")
    assert call.inputs == {"asset": "BTC", "quote_currency": "USDT"}
    assert "BTC/USDT" in response.text and "74000 USDT" in response.text
    assert "geen reguliere beurssluiting" in response.text
    assert "Amerikaanse beurssessie" not in response.text


def test_timezone_slash_does_not_obscure_eur_pair_or_two_real_pairs():
    question = ("Wat is de nieuwste BTC/EUR-koers? Noem prijs, valuta en exact "
                "bronmoment in CET/CEST.")
    assert requested_catalog_trading_pair(question) == ("BTC", "EUR")
    assert requested_catalog_trading_pair("BTC/EUR en BTC/USDT, tijden in CET/CEST") is None
    response, call = _run(question, [{"scope": "read_market_snapshot", "status": "completed", "data": {
        "symbol": "BTC", "quote_currency": "EUR", "price": 60900.05,
        "source_observed_at": "2026-11-14T11:19:57+00:00",
    }}], verified_asset="BTC")
    assert call.inputs == {"asset": "BTC", "quote_currency": "EUR"}
    assert "BTC/EUR" in response.text and "60900.05 EUR" in response.text


def test_bot_decision_with_explicit_pair_does_not_mix_pair_rows():
    message = "Wat is het laatste opgeslagen besluit van mijn BTC/USDT Paper-bot?"
    response, _ = _run(message, [{"scope": "read_review_history", "status": "completed", "data": {
        "latest_bot_decisions": [
            {"symbol": "BTC", "pair": "BTC/EUR", "bot_pair_bound": True,
             "bot_name": "EUR", "is_live": False,
             "action": "buy", "decision_at": "2026-11-14T10:00:00+00:00"},
            {"symbol": "BTC", "pair": "BTC/USDT", "bot_pair_bound": True,
             "bot_name": "USDT", "is_live": False,
             "action": "hold", "decision_at": "2026-11-14T09:00:00+00:00"},
        ],
    }}])
    assert "BTC/USDT" in response.text and "geen order" in response.text
    assert "koopbesluit" not in response.text


def test_dated_btc_eur_paper_decision_uses_exact_pair_and_states_no_fill():
    message = ("Wat was het BTC/EUR Paper-botbesluit van 27 november 2026 om "
               "10:08 CET, wat was de reden en status, en is er werkelijk een "
               "order gevuld? Lees alleen.")
    response, call = _run(message, [{"scope": "read_review_history",
        "status": "completed", "data": {"referenced_bot_decisions": [{
            "symbol": "BTC", "pair": "BTC/EUR", "bot_pair_bound": True,
            "bot_id": 304,
            "bot_name": "QA BTC/EUR", "is_live": False, "action": "buy",
            "persistence_status": "planned", "paper_order_filled": False,
            "amount_eur": 10,
            "decision_at": "2026-11-27T09:08:12+00:00",
            "safety_reason": "Scheduled DCA amount selected from the confirmed plan",
        }]}}])
    assert call.inputs["_decision_window_start_utc"] == "2026-11-27T09:08:00+00:00"
    assert "BTC/EUR" in response.text
    assert "periodieke aankoopbedrag" in response.text
    assert "Scheduled DCA amount" not in response.text
    assert "Koopvoorstel van € 10,00" in response.text
    assert "Status: Gepland" in response.text
    assert "Volgende controle:" in response.text
    assert "geen gevulde Paper-order vastgelegd" in response.text


def test_historical_paper_fill_answer_uses_all_order_evidence_and_unknown_state():
    from backend.services.finn_v2_factual_source_answer import render_bot_decision

    row = {"symbol": "BTC", "pair": "BTC/EUR",
           "bot_pair_bound": True, "is_live": False,
           "action": "buy", "persistence_status": "planned",
           "decision_at": "2026-11-27T09:08:12+00:00",
           "safety_reason": "Het periodieke aankoopbedrag is gekozen volgens het plan."}

    def answer(decision):
        return render_bot_decision({"results": [{"scope": "read_review_history",
            "status": "completed", "data": {"referenced_bot_decisions": [decision]}}]},
            symbol="BTC", paper=False, pair="BTC/EUR", referenced_minute=True)

    assert "kan ik niet verifiëren" in answer(row)
    # A later failed order must not hide an earlier filled order for this decision.
    executed = {**row, "persistence_status": "executed", "paper_order_filled": True}
    assert "Koopbesluit" in answer({**executed, "paper_order_status": "failed"})
    assert "een gevulde Paper-order vastgelegd" in answer(executed)
    assert "Koopvoorstel" not in answer(executed)
    assert "past niet bij" in answer({**row, "paper_order_filled": True})
    hold = answer({**row, "action": "hold", "paper_order_filled": True})
    assert "past niet bij" in hold
    assert "uitvoering niet eenduidig" in hold
    assert "past niet bij" in answer({**executed, "safety_state": "blocked"})
    assert "geen order" not in answer({**executed, "safety_state": "blocked"})
    assert "past niet bij" in answer({**row, "persistence_status": "skipped",
                                     "paper_order_filled": True})
    assert "past niet bij" in answer({**row, "persistence_status": "executed",
                                     "paper_order_filled": False})


def test_paper_portfolio_read_time_is_not_quote_source_time():
    message = ("Wanneer heb je mijn Paper-portefeuille uitgelezen? "
               "Geef het exacte uitleesmoment in CET/CEST en leg uit of dat een koersbronmoment is.")
    response, call = _run(message, [{"scope": "read_portfolio", "status": "completed", "data": {
        "read_at": "2026-11-14T11:27:14+00:00", "valuation_as_of": "2026-11-13T21:00:00+00:00",
    }}])
    assert call.read_tools == ("read_portfolio",)
    assert "2026-11-14 12:27:14 CET" in response.text
    assert "niet het bronmoment van een koers" in response.text


def test_missing_source_names_failed_scope_without_inventing_time():
    message = "Wat is de nieuwste AAPL-koers? Noem prijs, databron, exact bronmoment in CET/CEST en beursstatus."
    response, _ = _run(message, [{"scope": "read_market_snapshot", "status": "unavailable",
                                  "reason": "tool_timeout", "data": None}])
    assert "de bron reageerde niet op tijd" in response.text
    assert "tool_timeout" not in response.text
    assert "2026" not in response.text


def test_factual_setup_subject_survives_without_provider_cursor_but_not_owner_or_source_changes():
    from types import SimpleNamespace
    from copy import deepcopy
    from backend.services.finn_v2_run_service import _trusted_latest_factual_response
    state={'terminal_status':'completed','terminal_response':{'content':'Bot 9 maakte een voorstel.'},
        'verified_setup_subject':{'owner_id':7,'setup_id':3,'name':'Eigen weekplan'},
        'responses_exchange':{'answer_kind':'factual_source','response_id_reusable':False,
            'tool_trace':[{'name':'get_saved_setup_inventory','result':{'results':[
                {'scope':'read_saved_setup_inventory','status':'completed','data':{
                    'complete':True,'setups':[{'setup_id':3,'symbol':'SOL'}]}}]}}]}}
    contract=SimpleNamespace(user_id=7,conversation_id='owned',run_id='previous',state_json=state)
    answer=_trusted_latest_factual_response(contract,user_id=7,conversation_id='owned')
    assert answer and answer['response_id'] is None
    assert answer['verified_setup_subject']['setup_id']==3
    for owner,conversation in [(8,'owned'),(7,'foreign')]:
        assert _trusted_latest_factual_response(contract,user_id=owner,conversation_id=conversation) is None
    for change in ['missing_source','wrong_subject','unfinished','not_factual']:
        changed=deepcopy(state)
        if change=='missing_source':changed['responses_exchange']['tool_trace']=[]
        if change=='wrong_subject':changed['verified_setup_subject']['owner_id']=8
        if change=='unfinished':changed['terminal_status']='unavailable'
        if change=='not_factual':changed['responses_exchange']['answer_kind']='free_text'
        contract.state_json=changed
        assert _trusted_latest_factual_response(contract,user_id=7,conversation_id='owned') is None
