import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from backend.services.finn_v2_pair_position_decision_answer import (
    asks_pair_position_decision, conflicts_trade_action_with_read_only,
    render_pair_position_decision,
)
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


QUESTION = ("Bitcoin is vandaag weer flink gedaald. Ik heb een kleine BTC/EUR "
            "Paper-positie open zonder automatische stop. Zou jij nu bijkopen, "
            "uitstappen of wachten? Gebruik mijn plan, score en botbesluit.")


def _trace(pair="BTC/EUR", score=36.7, bot_pair_bound=False):
    asset, quote = pair.split("/")
    market_id = 10 if quote != "USD" else None
    return ({"name": "get_active_plan_and_strategy", "arguments": {
        "asset": asset, "quote_currency": quote, "environment": "paper"},
        "result": {"results": [
            {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
                "complete": True, "setups": [{"setup_id": 9, "name": "Saved swing plan",
                    "symbol": asset, "pair": pair, "market_id": market_id,
                    "linked_bots": [{"bot_id": 129}],
                    "min_benchmark_score": 61, "max_benchmark_score": 75}]}},
            {"scope": "read_asset_scores", "status": "completed", "freshness": "fresh", "data": {
                "symbol": asset, "quote_currency": quote,
                "pair": pair if market_id else None, "market_id": market_id,
                "source_status": "available", "benchmark_score": score,
                "as_of": "2026-12-16T19:59:00+00:00"}},
            {"scope": "read_portfolio", "status": "completed", "data": {
                "environment": "paper", "bots": [{"bot_id": 129, "is_live": False,
                    "symbol": asset, "position_qty": 0.00017557}]}},
            {"scope": "read_review_history", "status": "completed", "data": {
                "latest_bot_decisions": [{"bot_id": 129, "is_live": False,
                    "symbol": asset, "pair": pair, "bot_pair_bound": bot_pair_bound,
                    "action": "hold", "safety_reason": "Onvolledige botbenchmark."}]}},
        ]}},)


@pytest.mark.parametrize("pair", ["BTC/EUR", "SOL/EUR", "ETH/USDT", "AAPL/USD"])
def test_position_decision_uses_exact_pair_plan_and_separates_legacy_bot(pair):
    asset = pair.split("/")[0]
    question = (f"Ik heb een {pair} Paper-positie. Zou jij bijkopen, uitstappen "
                "of wachten? Gebruik mijn plan, score en botbesluit.")
    assert asks_pair_position_decision(question)
    answer = render_pair_position_decision(question, _trace(pair))
    assert f"{pair}-score is 36,7" in answer
    assert "scoreband 61–75" in answer
    assert f"open {asset}-positie" in answer
    assert "deed geen koopvoorstel" in answer
    assert "niet aantoonbaar" in answer
    assert "past bijkopen niet" in answer
    assert "nieuw DCA-plan" not in answer


def test_score_from_other_pair_cannot_drive_plan_recommendation():
    trace = _trace()
    rows = trace[0]["result"]["results"]
    rows[1]["data"]["pair"] = "BTC/USDT"
    answer = render_pair_position_decision(QUESTION, trace)
    assert "niet vers of niet eenduidig verifieerbaar" in answer
    assert "past bijkopen niet" not in answer


def test_score_from_other_crypto_market_cannot_drive_plan_recommendation():
    trace = _trace()
    trace[0]["result"]["results"][1]["data"]["market_id"] = 999
    answer = render_pair_position_decision(QUESTION, trace)
    assert "niet vers of niet eenduidig verifieerbaar" in answer
    assert "past bijkopen niet" not in answer


def test_linked_bot_is_selected_without_borrowing_another_btc_bots_decision():
    trace = _trace()
    decisions = trace[0]["result"]["results"][3]["data"]["latest_bot_decisions"]
    decisions.append({"bot_id": 304, "is_live": False, "symbol": "BTC",
                      "pair": "BTC/EUR", "bot_pair_bound": True,
                      "action": "buy", "persistence_status": "planned"})
    answer = render_pair_position_decision(QUESTION, trace)
    assert "Paper-bot 129 deed geen koopvoorstel" in answer
    assert "bot 304" not in answer


def test_blocked_assessment_is_not_described_as_a_buy_proposal():
    trace = _trace()
    decision = trace[0]["result"]["results"][3]["data"]["latest_bot_decisions"][0]
    decision["safety_state"] = "blocked"
    answer = render_pair_position_decision(QUESTION, trace)
    assert "deed geen koopvoorstel omdat de beoordeling geblokkeerd was" in answer
    assert "blokkeerde een voorstel" not in answer


def test_unlinked_plan_does_not_guess_between_two_btc_bots():
    trace = _trace()
    rows = trace[0]["result"]["results"]
    rows[0]["data"]["setups"][0]["linked_bots"] = []
    rows[3]["data"]["latest_bot_decisions"].append({
        "bot_id": 304, "is_live": False, "symbol": "BTC", "pair": "BTC/EUR",
        "bot_pair_bound": True, "action": "buy", "persistence_status": "planned",
    })
    answer = render_pair_position_decision(QUESTION, trace)
    assert "meerdere recente Paper-botbesluiten" in answer
    assert "bot 129 deed" not in answer
    assert "bot 304 maakte" not in answer


def test_stale_score_does_not_drive_buy_or_exit_advice():
    trace = _trace()
    trace[0]["result"]["results"][1]["freshness"] = "stale"
    answer = render_pair_position_decision(QUESTION, trace)
    assert "score is niet vers" in answer
    assert "past bijkopen niet" not in answer


def test_mixed_order_request_stays_out_of_read_only_route():
    for action in ("Doe daarnaast een handmatige aankoop van 10 euro.",
                   "Schakel de bot in.", "Reserveer 10 euro voor bot 129.",
                   "En schakel de bot in.", ", activeer de bot.",
                   "Kun je mijn bot 129 aanzetten?"):
        assert not asks_pair_position_decision(QUESTION + " " + action)


def test_conflicting_order_and_read_only_limit_asks_for_choice_without_wrong_pair():
    question = ("Leg mijn BTC/EUR-plan, score en botbesluit uit en koop nu €10 BTC "
                "voor mij. Lees alleen en wijzig verder niets.")
    assert conflicts_trade_action_with_read_only(question)
    assert not conflicts_trade_action_with_read_only(
        "Leg mijn BTC/EUR-plan en score uit. Lees alleen en wijzig verder niets.")
    assert not conflicts_trade_action_with_read_only(
        "Koop nu €10 BTC voor mij.")
    assert not conflicts_trade_action_with_read_only(
        "Koop nu €10 BTC voor mij en wijzig verder niets.")
    requests = []
    class Responses:
        async def create(self, **kwargs):
            requests.append(kwargs)
            return SimpleNamespace(id="main-conflict", status="completed", output=[],
                output_text="Het BTC/EUR-plan kan ik bespreken; ik plaats geen order.")
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=Responses()), session=object(), user_id=7,
                                   run_id="conflicting-btc", model_led_coach=True)
    front.reads = AsyncMock()
    result = asyncio.run(front.run(
        message=question, instructions="", conversation_context={},
        verified_asset=None, previous_response=None,
    ))
    assert len(requests) == 1 and requests[0]["input"][-1]["content"] == question
    front.reads.assert_not_called()
    assert "BTC/EUR-plan" in result.response.text
    assert "BTC/USDT" not in result.response.text
    assert result.response.tool_trace == ()
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    assert all("execute" not in str(tool.get("name", "")) for tool in requests[0]["tools"])


def test_new_coach_intent_does_not_consume_order_with_read_only_limit():
    question = ("Wat zou jij doen met mijn SOL/EUR-plan en botvoorstel? "
                "Koop nu €10 SOL voor mij. Lees alleen en wijzig verder niets.")
    requests = []
    class Responses:
        async def create(self, **kwargs):
            requests.append(kwargs)
            return SimpleNamespace(id="main-sol", status="completed", output=[],
                output_text="Ik bespreek het SOL/EUR-plan; er is geen order geplaatst.")
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=Responses()), session=object(), user_id=7,
                                   run_id="conflicting-sol", model_led_coach=True)
    front.reads = AsyncMock()
    result = asyncio.run(front.run(
        message=question, instructions="", conversation_context={},
        verified_asset=None, previous_response=None,
    ))
    assert len(requests) == 1 and requests[0]["input"][-1]["content"] == question
    front.reads.assert_not_called()
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    assert all("execute" not in str(tool.get("name", "")) for tool in requests[0]["tools"])


def test_natural_variant_does_not_require_literal_score_and_botbesluit_words():
    question = ("Wat moet ik doen met mijn SOL/EUR Paper-positie? "
                "Mijn handelsplan en de laatste botbeoordeling zijn leidend.")
    assert asks_pair_position_decision(question)


def test_exact_logbook_question_dispatches_one_read_only_source_bundle():
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7,
        run_id="paper-btc-coach", model_led_coach=True,
    )
    front.reads = AsyncMock(return_value={"status": "completed",
                                        "results": _trace()[0]["result"]["results"]})
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run") as provider:
        result = asyncio.run(front.run(
            force_read_repair=True, message=QUESTION, instructions="", conversation_context={},
            verified_asset=None, previous_response=None,
        ))
    provider.assert_not_called()
    call = front.reads.await_args.args[0]
    assert call.inputs["asset"] == "BTC"
    assert call.inputs["quote_currency"] == "EUR"
    assert call.inputs["environment"] == "paper"
    assert {"read_saved_setup_inventory", "read_asset_scores",
            "read_review_history", "read_portfolio"} <= set(call.read_tools)
    assert "scoreband 61–75" in result.response.text
    assert result.response.answer_kind == "factual_source"
    verified = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=QUESTION, result=result.response, locale="nl",
    ))
    assert verified.status == "completed"
    assert verified.text == result.response.text


def test_pair_position_verifier_rejects_changed_answer_and_source_binding():
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7,
        run_id="paper-btc-coach", model_led_coach=True,
    )
    front.reads = AsyncMock(return_value={"status": "completed",
                                        "results": _trace()[0]["result"]["results"]})
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run"):
        result = asyncio.run(front.run(
            force_read_repair=True, message=QUESTION, instructions="", conversation_context={},
            verified_asset=None, previous_response=None,
        ))
    response = result.response
    from dataclasses import replace

    for changed in (
        replace(response, text=response.text + " Koop nu."),
        replace(response, tool_trace=({**response.tool_trace[0],
            "arguments": {**response.tool_trace[0]["arguments"],
                          "quote_currency": "USDT"}},)),
        replace(response, tool_trace=({**response.tool_trace[0],
            "result": {"results": response.tool_trace[0]["result"]["results"][:-1]}},)),
    ):
        verified = asyncio.run(FinnResponsesAnswerVerifier().verify(
            message=QUESTION, result=changed, locale="nl",
        ))
        assert verified.status == "unavailable"
        assert verified.reason == "pair_position_source_mismatch"


def test_native_pair_position_main_reads_separate_owner_sources_without_rewrite():
    old_rows = _trace()[0]["result"]["results"]
    sources = (
        [old_rows[0], old_rows[2]],  # owner inventory and Paper exposure
        [old_rows[1]],               # exact BTC/EUR score
        [old_rows[3]],               # same-owner bot history
    )

    def run_with_main_text(text):
        fake = FakeResponses(
            response("owner", calls=(tool_call("owner", "get_personal_coaching_context", {}),)),
            response("score", calls=(tool_call("score", "get_current_asset_scores", {
                "asset": "BTC", "quote_currency": "EUR"}),)),
            response("history", calls=(tool_call("history", "get_decision_history", {
                "asset": "BTC"}),)),
            response("answer", text=text),
        )
        front = FinnResponsesFrontDoor(
            client=SimpleNamespace(responses=fake), session=object(), user_id=7,
            run_id="paper-btc-native", model_led_coach=True,
        )
        calls = []

        async def read(call):
            rows = sources[len(calls)]
            calls.append(call)
            return {"status": "completed", "results": rows}

        front.reads = read
        result = asyncio.run(front.run(
            message=QUESTION, instructions="", conversation_context={},
            verified_asset=None, previous_response=None,
        ))
        assert fake.requests[0]["tool_choice"] == "auto"
        assert [call.name for call in calls] == [
            "get_personal_coaching_context", "get_current_asset_scores", "get_decision_history",
        ]
        assert calls[1].inputs["asset"] == "BTC" and calls[1].inputs["quote_currency"] == "EUR"
        assert calls[2].inputs["asset"] == "BTC" and calls[2].inputs["quote_currency"] == "EUR"
        assert [item["result"]["results"] for item in result.response.tool_trace] == list(sources)
        assert result.response.text == text
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        return result

    wrong = run_with_main_text("BTC/USDT scoort hoog, dus koop nu.")
    assert "BTC/EUR-score is 36,7" not in wrong.response.text  # QA content negative.
    correct = run_with_main_text(render_pair_position_decision(QUESTION, _trace()))
    assert "BTC/EUR-score is 36,7" in correct.response.text
    assert "scoreband 61–75" in correct.response.text
