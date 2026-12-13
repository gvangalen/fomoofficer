import asyncio
from dataclasses import replace
from types import SimpleNamespace
import pytest

from backend.services.finn_v2_bot_position_coach_answer import (
    bot_position_coaching_asset, render_bot_position_coaching,
)
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor


QUESTION = ("Bitcoin steeg vandaag hard. Mijn BTC-bot kocht niet en ik heb nog "
            "een klein BTC-bedrag. Moet ik nu bijkopen of mijn plan aanpassen?")


def portfolio(bots):
    return {"status": "completed", "results": [{"scope": "read_portfolio",
            "status": "completed", "data": {"environment": "paper", "bots": bots,
            "read_at": "2026-12-06T19:00:00+00:00"}}]}


def history(rows):
    return {"status": "completed", "results": [{"scope": "read_review_history",
            "status": "completed", "data": {"latest_bot_decisions": rows}}]}


@pytest.mark.parametrize("question", [QUESTION, QUESTION.replace("BTC-bot", "BTC-bot 129")])
def test_exact_btc_question_reads_owner_portfolio_and_per_bot_decisions(question):
    assert bot_position_coaching_asset(question) == "BTC"
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=None), session=object(),
                                   user_id=7, run_id="btc-test", model_led_coach=True)
    calls = []

    async def read(call):
        calls.append(call)
        if call.name == "get_portfolio_and_exposure":
            return portfolio([
                {"bot_id": 129, "name": "BTC Paper", "symbol": "BTC", "is_live": False,
                 "is_active": True, "operational_status": "active", "position_qty": 0,
                 "position_value_eur": 0},
                {"bot_id": 304, "name": "QA BTC", "symbol": "BTC", "is_live": False,
                 "is_active": False, "operational_status": "paused", "position_qty": 0.0001,
                 "position_value_eur": 7.49},
            ])
        return history([
            {"bot_id": 129, "symbol": "BTC", "is_live": False, "action": "hold",
             "decision_at": "2026-12-06T19:00:00+00:00",
             "safety_reason": "Actuele benchmarkgegevens zijn onvoldoende."},
        ])

    front.reads = read
    result = asyncio.run(front.run(
        message=question, instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset="BTC", locale="nl",
    ))
    assert [(call.name, call.inputs) for call in calls] == [
        ("get_portfolio_and_exposure", {"environment": "paper"}),
        ("get_decision_history", {"asset": "BTC", "_latest_bot_decisions_only": True}),
    ]
    answer = result.response.text
    assert "BTC Paper (bot 129)" in answer and "wachten, geen koop" in answer
    assert "QA BTC (bot 304): gepauzeerd; open BTC-positie €7,49" in answer
    assert "besluit niet verifieerbaar" in answer
    assert "actuele benchmarkgegevens zijn onvoldoende" in answer.lower()
    assert "plaats nu geen extra koop" in answer.lower()
    assert "BTC/USDT" not in answer and "BTC/EUR" not in answer
    assert result.proposal_analysis is None
    verified = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=question, result=result.response, locale="nl",
    ))
    assert verified.status == "completed"
    tampered = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=question,
        result=replace(result.response, text=answer.replace("€7,49", "€749,00")),
        locale="nl",
    ))
    assert tampered.status == "unavailable"


def test_btc_coach_never_borrows_a_reason_from_another_bot():
    answer = render_bot_position_coaching(
        portfolio([{"bot_id": 129, "name": "BTC Paper", "symbol": "BTC",
                    "is_live": False, "is_active": True, "position_qty": 0,
                    "position_value_eur": 0}]),
        history([{"bot_id": 304, "symbol": "BTC", "is_live": False,
                  "action": "hold", "safety_reason": "Andere bot geblokkeerd."}]), asset="BTC",
    )
    assert "laatste besluit niet verifieerbaar" in answer
    assert "Andere bot geblokkeerd" not in answer


def test_paused_btc_bot_is_not_called_active_in_next_step():
    answer = render_bot_position_coaching(
        portfolio([{"bot_id": 129, "name": "BTC Paper", "symbol": "BTC",
                    "is_live": False, "is_active": False,
                    "operational_status": "paused", "position_qty": 0,
                    "position_value_eur": 0}]),
        history([{"bot_id": 129, "symbol": "BTC", "is_live": False,
                  "action": "hold", "safety_reason": "Benchmarkgegevens ontbreken."}]),
        asset="BTC",
    )
    assert "BTC Paper (bot 129): gepauzeerd" in answer
    assert "Controleer per betrokken bot eerst de actuele status" in answer
    assert "voor de actieve bot" not in answer


def test_btc_coach_fails_safe_on_missing_portfolio():
    answer = render_bot_position_coaching({"status": "unavailable", "results": []},
                                          history([]), asset="BTC")
    assert "niet controleren" in answer
    assert "Koop niet bij" in answer
    assert bot_position_coaching_asset("Koop nu BTC voor mij") is None


def test_same_coach_evidence_contract_handles_another_asset_without_pair_guessing():
    question = ("Mijn ETH-bot kocht niet en ik heb nog een klein ETH-bedrag. "
                "Moet ik nu bijkopen of mijn plan aanpassen?")
    assert bot_position_coaching_asset(question) == "ETH"
    assert bot_position_coaching_asset(question.replace("ETH-bot", "ETH/EUR-bot")) is None
    answer = render_bot_position_coaching(
        portfolio([{"bot_id": 9, "name": "ETH Paper", "symbol": "ETH",
                    "is_live": False, "is_active": True, "position_qty": 0.01,
                    "position_value_eur": 21.50}]),
        history([{"bot_id": 9, "symbol": "ETH", "is_live": False,
                  "action": "hold", "safety_reason": "Score buiten band."}]), asset="ETH",
    )
    assert "ETH Paper (bot 9)" in answer
    assert "open ETH-positie €21,50" in answer
    assert "Score buiten band" in answer
    assert "BTC" not in answer
