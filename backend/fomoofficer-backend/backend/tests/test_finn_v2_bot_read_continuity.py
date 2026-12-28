"""Owner-bound, read-only continuation of one saved Paper bot decision."""

import asyncio
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_bot_read_continuity import (
    bot_subject_from_trace, continued_bot_subject, continuation_history_inputs,
    render_bot_read_continuation,
)
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


QUESTION = "Wat zijn de positiewaarde, kostprijs en botkas bij dat koopvoorstel?"


def decision(**changes):
    return {"bot_id": 7, "decision_id": 31, "symbol": "SOL", "pair": "SOL/EUR",
            "bot_pair_bound": True, "is_live": False,
            "decision_at": "2026-12-18T12:09:27+00:00", "action": "buy",
            "persistence_status": "planned", "amount_eur": 10.0,
            "paper_order_filled": False,
            "decision_reason": "Het voorstel is volgens het opgeslagen plan gemaakt.",
            **changes}


def previous(**changes):
    call = {"name": "get_decision_history", "arguments": {"asset": "SOL", "bot_id": 7},
            "result": {"results": [{"scope": "read_review_history", "status": "completed",
                "data": {"latest_bot_decisions": [decision()]}}]}}
    return {"run_id": "previous-run", "owner_user_id": 42,
            "terminal_status": "completed", "terminal_kind": "factual_source",
            "read_focus_is_immediate": True, "tool_trace": [call], **changes}


def fresh_trace(subject, *, fresh_decision=None, selected_value=8.0, valuation=True):
    found = decision() if fresh_decision is None else fresh_decision
    return (
        {"name": "get_decision_history", "arguments": continuation_history_inputs(subject),
         "result": {"status": "completed", "results": [
             {"scope": "read_review_history", "status": "completed",
              "data": {"referenced_bot_decisions": [found], "latest_bot_decisions": [found],
                       "paper_fills": []}}]}},
        {"name": "get_portfolio_and_exposure", "arguments": {"environment": "paper"},
         "result": {"status": "completed", "results": [
             {"scope": "read_portfolio", "status": "completed", "asset": None,
              "data": {"environment": "paper", "global": {"cash_balance": 340.0},
                  "valuation_as_of_utc": "2026-12-18T12:19:00+00:00",
                  "read_at_utc": "2026-12-18T12:22:00+00:00",
                  "bots": [
                      {"bot_id": 7, "symbol": "SOL", "is_live": False,
                       "position_qty": 0.1, "position_value_eur": selected_value,
                       "invested_eur": 10.0, "paper_cash_eur": 240.0,
                       "valuation_available": valuation},
                      {"bot_id": 8, "symbol": "SOL", "is_live": False,
                       "position_qty": 2.0, "position_value_eur": 160.0,
                       "invested_eur": 120.0, "paper_cash_eur": 100.0,
                       "valuation_available": True}]}}]}}
    )


def test_previous_subject_requires_exact_selected_paper_decision_and_typed_clock():
    subject = bot_subject_from_trace(previous()["tool_trace"])
    assert subject == {"bot_id": 7, "decision_id": 31, "asset": "SOL",
                       "pair": "SOL/EUR", "environment": "paper",
                       "decision_at": "2026-12-18T12:09:27+00:00",
                       "window_start": "2026-12-18T12:09:00+00:00",
                       "window_end": "2026-12-18T12:10:00+00:00"}
    assert continuation_history_inputs(subject) == {
        "asset": "SOL", "bot_id": 7, "environment": "paper",
        "_previous_bot_decision_id": 31,
        "_decision_window_start_utc": "2026-12-18T12:09:00+00:00",
        "_decision_window_end_utc": "2026-12-18T12:10:00+00:00"}
    for changed in ({"is_live": True}, {"decision_id": None},
                    {"decision_at": "2026-12-18 12:09:27"}):
        prior = previous()
        prior["tool_trace"][0]["result"]["results"][0]["data"]["latest_bot_decisions"] = [decision(**changed)]
        assert bot_subject_from_trace(prior["tool_trace"]) is None
    no_selector = previous()
    del no_selector["tool_trace"][0]["arguments"]["bot_id"]
    assert bot_subject_from_trace(no_selector["tool_trace"]) is None
    two = previous()
    two["tool_trace"][0]["result"]["results"][0]["data"]["latest_bot_decisions"].append(
        decision(decision_id=32))
    assert bot_subject_from_trace(two["tool_trace"]) is None


def test_two_authoritative_prior_reads_must_agree_without_last_read_wins():
    prior = previous()
    same = deepcopy(prior["tool_trace"][0])
    prior["tool_trace"].append(same)
    assert bot_subject_from_trace(prior["tool_trace"])["decision_id"] == 31
    conflicting = deepcopy(same)
    conflicting["arguments"]["bot_id"] = 8
    conflicting["result"]["results"][0]["data"]["latest_bot_decisions"] = [
        decision(bot_id=8, decision_id=32)]
    prior["tool_trace"][-1] = conflicting
    assert bot_subject_from_trace(prior["tool_trace"]) is None
    assert continued_bot_subject(QUESTION, prior, owner_id=42) is None


@pytest.mark.parametrize("message", [
    "Wat zijn de positiewaarde en botkas bij dat voorstel van bot 8?",
    "Wat zijn de positiewaarde en botkas bij dat ADA-voorstel?",
    "Wat zijn de positiewaarde en botkas bij dat SOL/USDT-voorstel?",
    "Wat zijn de positiewaarde en botkas bij dat Live-voorstel?",
    "Wat zijn de positiewaarde en botkas bij dat andere voorstel?",
    "Wat is de positiewaarde bij dat voorstel en kan ik nu kopen?",
    "Wat is je advies: wachten of bijkopen bij dat voorstel, en hoeveel botkas?",
])
def test_continuation_rejects_other_identity_environment_or_trade_advice(message):
    assert continued_bot_subject(message, previous(), owner_id=42) is None


@pytest.mark.parametrize("extra", ["score", "benchmark", "plan", "setup", "profiel",
                                     "rapport", "koers", "risico"])
def test_two_read_route_rejects_extra_requested_source_topic(extra):
    message = QUESTION + f" En wat zegt mijn {extra} hierover?"
    assert continued_bot_subject(message, previous(), owner_id=42) is None


@pytest.mark.parametrize("changes,owner", [
    ({"owner_user_id": 43}, 42), ({"terminal_status": "failed"}, 42),
    ({"terminal_kind": "free_text"}, 42),
    ({"read_focus_is_immediate": False}, 42), ({}, 43),
])
def test_continuation_rejects_stale_failed_or_cross_owner_previous(changes, owner):
    assert continued_bot_subject(QUESTION, previous(**changes), owner_id=owner) is None


def test_fresh_exact_history_and_accountwide_paper_portfolio_keep_cash_distinct():
    subject = continued_bot_subject(QUESTION, previous(), owner_id=42)
    assert subject and subject["bot_id"] == 7
    answer = render_bot_read_continuation(QUESTION, fresh_trace(subject), subject=subject,
                                          user_time_zone="Europe/Amsterdam")
    assert answer is not None
    for fragment in ("bot 7", "€8,00", "€10,00", "Botkas: €240,00",
                     "Totale Paper-kas: €340,00", "telt niet nogmaals mee",
                     "Waarderingsmoment:", "Portefeuille uitgelezen:",
                     "orderkoppeling"):
        assert fragment in answer
    assert "€160,00" not in answer and "Botkas: €100,00" not in answer


def test_fresh_read_never_substitutes_newer_decision_or_unproven_value():
    subject = continued_bot_subject(QUESTION, previous(), owner_id=42)
    for changed in (decision(decision_id=32), decision(bot_id=8),
                    decision(pair="SOL/USDT"), decision(is_live=True),
                    decision(decision_at="2026-12-18T12:09:28+00:00")):
        answer = render_bot_read_continuation(QUESTION, fresh_trace(subject, fresh_decision=changed),
                                              subject=subject)
        assert answer is not None and "Bedoel je nog dat voorstel" in answer
        assert "€8,00" not in answer and "€240,00" not in answer
    no_value = render_bot_read_continuation(QUESTION, fresh_trace(subject, valuation=False),
                                            subject=subject)
    assert no_value and "positiewaarde is niet beschikbaar" in no_value
    assert "Positiewaarde: €0,00" not in no_value
    absent = fresh_trace(subject)
    absent[0]["result"]["results"][0]["data"]["referenced_bot_decisions"] = []
    missing = render_bot_read_continuation(QUESTION, absent, subject=subject)
    assert missing and "Bedoel je nog dat voorstel" in missing
    assert "€8,00" not in missing and "€240,00" not in missing


def test_fresh_trace_can_become_new_verified_previous_without_reusing_old_money():
    first = previous()
    first["tool_trace"].append({"name": "get_portfolio_and_exposure",
        "arguments": {"environment": "paper"}, "result": {"results": [
            {"scope": "read_portfolio", "status": "completed", "data": {
                "environment": "paper", "global": {"cash_balance": 9999},
                "bots": [{"bot_id": 7, "symbol": "SOL", "paper_cash_eur": 7777}]}}]}})
    subject = continued_bot_subject(QUESTION, first, owner_id=42)
    assert subject and subject["decision_id"] == 31
    answer = render_bot_read_continuation(QUESTION, fresh_trace(subject), subject=subject)
    assert answer and "Botkas: €240,00" in answer
    assert "€7777" not in answer and "€9999" not in answer
    second = {**first, "run_id": "current-run", "tool_trace": list(fresh_trace(subject))}
    resumed = continued_bot_subject(QUESTION, second, owner_id=42)
    assert resumed == subject


def test_unlinked_paper_fill_is_not_assumed_manual_or_linked_to_previous_proposal():
    subject = continued_bot_subject(QUESTION, previous(), owner_id=42)
    fresh = fresh_trace(subject)
    fill = {"execution_id": 90, "bot_id": 7, "symbol": "SOL", "side": "buy",
            "decision_id": None, "filled_qty": 0.1, "filled_amount_eur": 8.0,
            "displayed_trade_amount_eur": 8.0, "pair": None}
    fresh[0]["result"]["results"][0]["data"]["paper_fills"] = [fill]
    unlinked = render_bot_read_continuation(QUESTION, fresh, subject=subject)
    assert unlinked and "uitgevoerde Paper-aankoop" in unlinked
    assert "koppeling met juist dit besluit is niet bewezen" in unlinked
    assert "oorspronkelijke handelspaar" in unlinked
    assert "handmatig" not in unlinked.lower()
    assert "exact aan dit voorstel gekoppeld" not in unlinked
    fill["decision_id"] = 31
    linked = render_bot_read_continuation(QUESTION, fresh, subject=subject)
    assert linked and "exact aan dit voorstel gekoppeld" in linked
    assert "gevulde order bewijst uitvoering" in linked
    assert "handmatig" not in linked.lower()


def test_same_decision_id_with_conflicting_historical_fill_pair_is_not_proof_of_eur_execution():
    subject = continued_bot_subject(QUESTION, previous(), owner_id=42)
    fresh = fresh_trace(subject)
    fresh[0]["result"]["results"][0]["data"]["paper_fills"] = [{
        "execution_id": 90, "bot_id": 7, "symbol": "SOL", "side": "buy",
        "decision_id": 31, "filled_qty": 0.1, "filled_amount_eur": 8.0,
        "displayed_trade_amount_eur": 8.0, "pair": "SOL/USDT",
    }]
    answer = render_bot_read_continuation(QUESTION, fresh, subject=subject)
    assert answer and "SOL/USDT" in answer and "SOL/EUR" in answer
    assert "historische orderpaar wijkt af" in answer
    assert "niet dat juist dit voorstel correct is uitgevoerd" in answer
    assert "exact aan dit voorstel gekoppeld" not in answer
    assert "gevulde order bewijst uitvoering" not in answer


def test_correct_and_conflicting_fills_for_one_decision_suppress_all_exact_link_claims():
    subject = continued_bot_subject(QUESTION, previous(), owner_id=42)
    fresh = fresh_trace(subject)
    fills = [{
        "execution_id": 501, "bot_id": 7, "symbol": "SOL", "side": "buy",
        "decision_id": 31, "filled_qty": 0.1, "filled_amount_eur": 8.0,
        "displayed_trade_amount_eur": 8.0, "pair": "SOL/EUR",
    }, {
        "execution_id": 502, "bot_id": 7, "symbol": "SOL", "side": "buy",
        "decision_id": 31, "filled_qty": 0.2, "filled_amount_eur": 16.0,
        "displayed_trade_amount_eur": 16.0, "pair": "SOL/USDT",
    }]
    fresh[0]["result"]["results"][0]["data"]["paper_fills"] = fills
    answer = render_bot_read_continuation(QUESTION, fresh, subject=subject)
    assert answer and "tegenstrijdig over het historische handelspaar" in answer
    assert "uitvoering van juist dit voorstel niet bevestigen" in answer
    assert "Welke order wil je controleren?" in answer
    assert "exact aan dit voorstel gekoppeld" not in answer
    assert "gevulde order bewijst uitvoering" not in answer
    assert "een uitgevoerde Paper-aankoop vastgelegd" not in answer


@pytest.mark.parametrize("filled_qty", [None, 0, -1, "NaN", True])
def test_nonpositive_or_invalid_fill_quantity_is_never_execution_proof(filled_qty):
    subject = continued_bot_subject(QUESTION, previous(), owner_id=42)
    fresh = fresh_trace(subject)
    fresh[0]["result"]["results"][0]["data"]["paper_fills"] = [{
        "execution_id": 90, "bot_id": 7, "symbol": "SOL", "side": "buy",
        "decision_id": 31, "filled_qty": filled_qty, "filled_amount_eur": 8.0,
        "displayed_trade_amount_eur": 8.0, "pair": "SOL/EUR",
    }]
    answer = render_bot_read_continuation(QUESTION, fresh, subject=subject)
    assert answer and "geen exact gekoppelde gevulde Paper-aankoop bevestigen" in answer
    assert "uitgevoerde Paper-aankoop vastgelegd" not in answer
    assert "gevulde order bewijst uitvoering" not in answer


@pytest.mark.parametrize("execution_id", [None, 0, -1, True])
def test_fill_without_positive_integer_execution_id_is_not_execution_proof(execution_id):
    subject = continued_bot_subject(QUESTION, previous(), owner_id=42)
    fresh = fresh_trace(subject)
    fresh[0]["result"]["results"][0]["data"]["paper_fills"] = [{
        "execution_id": execution_id, "bot_id": 7, "symbol": "SOL", "side": "buy",
        "decision_id": 31, "filled_qty": 0.1, "filled_amount_eur": 8.0,
        "displayed_trade_amount_eur": 8.0, "pair": "SOL/EUR",
    }]
    answer = render_bot_read_continuation(QUESTION, fresh, subject=subject)
    assert answer and "geen exact gekoppelde gevulde Paper-aankoop bevestigen" in answer
    assert "gevulde order bewijst uitvoering" not in answer


def test_continuation_requires_exact_two_fresh_reads_and_accountwide_paper_scope():
    subject = continued_bot_subject(QUESTION, previous(), owner_id=42)
    good = fresh_trace(subject)
    for altered in (
        (good[0],),
        (good[0], {**good[1], "arguments": {"asset": "SOL", "environment": "paper"}}),
        (good[0], {**good[1], "result": {"status": "completed", "results": [
            {**good[1]["result"]["results"][0], "asset": "SOL"}]}}),
    ):
        answer = render_bot_read_continuation(QUESTION, altered, subject=subject)
        assert answer is None or "€8,00" not in answer


def test_front_door_reads_exact_history_and_accountwide_paper_then_verifier_recomputes():
    prior = previous()
    subject = continued_bot_subject(QUESTION, prior, owner_id=42)
    expected_trace = fresh_trace(subject)
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=42,
                                   run_id="current-run", model_led_coach=True)
    front._run = AsyncMock(side_effect=AssertionError("model path used for verified read"))
    called = []

    async def read(call):
        called.append((call.name, dict(call.inputs)))
        return expected_trace[len(called)-1]["result"]

    front.reads = read
    result = asyncio.run(front.run(message=QUESTION, instructions="synthetic",
        conversation_context={}, previous_response=prior, locale="nl",
        force_read_repair=True,
        workspace_hints={"time_zone": "Europe/Amsterdam"}))
    assert called == [
        ("get_decision_history", continuation_history_inputs(subject)),
        ("get_portfolio_and_exposure", {"environment": "paper"}),
    ]
    reply = result.response
    assert reply.response_id == "bot-read-continuation-current-run"
    assert reply.answer_kind == "factual_source"
    assert reply.response_id_reusable is False
    verified = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=QUESTION, result=reply, previous_response=prior,
        locale="nl", user_time_zone="Europe/Amsterdam"))
    assert verified.status == "completed" and verified.text == reply.text

    from dataclasses import replace
    changed = replace(reply, text=reply.text.replace("Botkas: €240,00", "Botkas: €999,00"))
    rejected = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=QUESTION, result=changed, previous_response=prior,
        locale="nl", user_time_zone="Europe/Amsterdam"))
    assert rejected.status == "unavailable"


def test_native_continuation_keeps_model_choice_source_and_uncertified_text():
    prior = previous()
    subject = continued_bot_subject(QUESTION, prior, owner_id=42)
    fresh = fresh_trace(subject)

    def run_with_main_text(text):
        fake = FakeResponses(
            response("history", calls=(tool_call("history", "get_decision_history", {"asset": "SOL"}),)),
            response("portfolio", calls=(tool_call("portfolio", "get_portfolio_and_exposure", {
                "environment": "paper"}),)),
            response("answer", text=text),
        )
        front = FinnResponsesFrontDoor(
            client=SimpleNamespace(responses=fake), session=object(), user_id=42,
            run_id="current-run", model_led_coach=True,
        )
        calls = []

        async def read(call):
            calls.append(call)
            return deepcopy(fresh[len(calls) - 1]["result"])

        front.reads = read
        result = asyncio.run(front.run(
            message=QUESTION, instructions="synthetic", conversation_context={},
            previous_response=prior, locale="nl",
            workspace_hints={"time_zone": "Europe/Amsterdam"},
        ))
        assert fake.requests[0]["tool_choice"] == "auto"
        assert [(call.name, dict(call.inputs)) for call in calls] == [
            ("get_decision_history", {"asset": "SOL", "_native_read_selected_asset": "SOL"}),
            ("get_portfolio_and_exposure", {"environment": "paper"}),
        ]
        assert [item["result"]["results"] for item in result.response.tool_trace] == [
            item["result"]["results"] for item in fresh
        ]
        assert result.response.text == text
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        return result

    bad = run_with_main_text("Botkas: €999,00. Dit voorstel is uitgevoerd.")
    assert "€240,00" not in bad.response.text  # Scripted Main is a QA quality negative.
    good = render_bot_read_continuation(
        QUESTION, fresh, subject=subject, user_time_zone="Europe/Amsterdam",
    )
    positive = run_with_main_text(good)
    assert "Botkas: €240,00" in positive.response.text
    assert "€999,00" not in positive.response.text


def test_trusted_previous_factual_contract_requires_same_owner_conversation_and_completion():
    from backend.services.finn_v2_run_service import _trusted_latest_factual_response

    contract = SimpleNamespace(user_id=42, conversation_id="conversation-A",
        run_id="previous-run", state_json={"terminal_status": "completed",
            "terminal_response": {"content": "Bot 7 stelde een Paper-koop voor."},
            "responses_exchange": {"answer_kind": "factual_source",
                                   "tool_trace": previous()["tool_trace"]}})
    trusted = _trusted_latest_factual_response(contract, user_id=42,
                                               conversation_id="conversation-A")
    assert trusted and trusted["owner_user_id"] == 42
    assert trusted["response_id"] is None
    assert bot_subject_from_trace(trusted["tool_trace"])["decision_id"] == 31
    assert _trusted_latest_factual_response(contract, user_id=43,
                                            conversation_id="conversation-A") is None
    assert _trusted_latest_factual_response(contract, user_id=42,
                                            conversation_id="conversation-B") is None
    contract.state_json["terminal_status"] = "failed"
    assert _trusted_latest_factual_response(contract, user_id=42,
                                            conversation_id="conversation-A") is None
