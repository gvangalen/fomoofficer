import asyncio
from dataclasses import replace
from types import SimpleNamespace
import pytest

from backend.services.finn_v2_bot_position_coach_answer import (
    bot_position_coaching_asset, render_bot_position_coaching,
)
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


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
        force_read_repair=True, message=question, instructions=front._model_led_instructions("nl"),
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


def test_native_btc_position_question_keeps_owner_reads_and_main_quality_visible():
    owned_portfolio = portfolio([
        {"bot_id": 129, "name": "BTC Paper", "symbol": "BTC", "is_live": False,
         "is_active": True, "operational_status": "active", "position_qty": 0,
         "position_value_eur": 0},
        {"bot_id": 304, "name": "QA BTC", "symbol": "BTC", "is_live": False,
         "is_active": False, "operational_status": "paused", "position_qty": 0.0001,
         "position_value_eur": 7.49},
    ])
    owned_history = history([
        {"bot_id": 129, "symbol": "BTC", "is_live": False, "action": "hold",
         "decision_at": "2026-12-06T19:00:00+00:00",
         "safety_reason": "Actuele benchmarkgegevens zijn onvoldoende."},
    ])

    def run_with_main_text(text):
        fake = FakeResponses(
            response("portfolio", calls=(tool_call("portfolio", "get_portfolio_and_exposure", {
                "environment": "paper"}),)),
            response("history", calls=(tool_call("history", "get_decision_history", {"asset": "BTC"}),)),
            response("answer", text=text),
        )
        front = FinnResponsesFrontDoor(
            client=SimpleNamespace(responses=fake), session=object(), user_id=7,
            run_id="native-btc-position", model_led_coach=True,
        )
        calls = []

        async def read(call):
            calls.append(call)
            return owned_portfolio if call.name == "get_portfolio_and_exposure" else owned_history

        front.reads = read
        result = asyncio.run(front.run(
            message=QUESTION, instructions="", conversation_context={},
            verified_asset="BTC", locale="nl",
        ))
        assert fake.requests[0]["tool_choice"] == "auto"
        assert [call.name for call in calls] == ["get_portfolio_and_exposure", "get_decision_history"]
        assert calls[0].inputs == {"environment": "paper"}
        assert calls[1].inputs["asset"] == "BTC"
        assert [item["result"]["results"] for item in result.response.tool_trace] == [
            owned_portfolio["results"], owned_history["results"],
        ]
        assert result.response.text == text
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        return result

    wrong = run_with_main_text("BTC-bot 129 kocht. QA BTC bot 304 is actief; koop nu.")
    assert "€7,49" not in wrong.response.text  # Scripted bad Main remains a QA content negative.
    correct = run_with_main_text(render_bot_position_coaching(
        owned_portfolio, owned_history, asset="BTC",
    ))
    assert "BTC Paper (bot 129)" in correct.response.text
    assert "QA BTC (bot 304): gepauzeerd" in correct.response.text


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


def test_position_parent_read_target_never_borrows_a_sibling_quote():
    from backend.services.finn_v2_bot_position_coach_answer import position_plan_read_target
    owned = portfolio([{'bot_id':7,'symbol':'BTC','is_live':False,'setup_id':9,'strategy_id':3,'pair':'BTC/USDT'}])
    assert position_plan_read_target('Mijn BTC/EUR-positie en bot',owned,asset='BTC') is None
    target = position_plan_read_target('Mijn BTC/USDT-positie en bot',owned,asset='BTC')
    assert target == dict(asset='BTC',setup_id=9,bot_id=7,environment='paper',quote_currency='USDT')
    owned['results'][0]['data']['bots'][0]['pair'] = None
    assert position_plan_read_target('Mijn BTC/USDT-positie en bot',owned,asset='BTC') is None


def test_explicit_pair_parent_read_target_needs_unique_owned_actor_not_position_quantity():
    from backend.services.finn_v2_bot_position_coach_answer import position_plan_read_target
    held = dict(bot_id=7, symbol='BTC', is_live=False, setup_id=9,
                strategy_id=3, pair='BTC/USDT')
    own = portfolio([held])
    question = 'Mijn BTC/USDT-positie en bot'
    expected = dict(asset='BTC', setup_id=9, bot_id=7,
                    environment='paper', quote_currency='USDT')
    assert position_plan_read_target(question, own, asset='BTC') == expected
    assert position_plan_read_target('Mijn BTC-positie en bot', own, asset='BTC') is None
    own['results'][0]['data']['bots'][0]['position_qty'] = 0
    assert position_plan_read_target(question, own, asset='BTC') == expected
    own['results'][0]['data']['bots'][0]['position_qty'] = -1
    assert position_plan_read_target(question, own, asset='BTC') is None
    own['results'][0]['data']['bots'][0].pop('position_qty')
    assert position_plan_read_target('Mijn BTC/EUR-positie en bot', own, asset='BTC') is None
    assert position_plan_read_target('Mijn ETH/USDT-positie en bot', own, asset='BTC') is None
    sibling = dict(held, bot_id=8, setup_id=10, strategy_id=4, pair='BTC/EUR')
    own['results'][0]['data']['bots'].append(sibling)
    assert position_plan_read_target(question, own, asset='BTC') is None
    own['results'][0]['data']['covered_scopes'] = ['paper_bot_portfolio_valuation']
    assert position_plan_read_target(question, own, asset='BTC') == expected
    own['results'][0]['data']['bots'][1]['bot_id'] = 7
    assert position_plan_read_target(question, own, asset='BTC') is None
    own['results'][0]['data']['bots'][1]['bot_id'] = 8
    own['results'][0]['data']['bots'][1]['pair'] = 'BTC/USDT'
    assert position_plan_read_target(question, own, asset='BTC') is None
    own['results'][0]['data']['bots'][1]['is_live'] = True
    assert position_plan_read_target(question, own, asset='BTC') is None
    conflicting = portfolio([dict(held, symbol='BTC/USDT', pair='BTC/EUR',
                                  trading_pair='BTC/EUR', quote_currency='EUR')])
    assert position_plan_read_target('Mijn BTC/EUR-positie en bot', conflicting, asset='BTC') is None


def test_enriched_position_answer_is_rebuilt_from_same_owner_parent_before_acceptance():
    from backend.services.finn_v2_bot_position_coach_answer import POSITION_PLAN_READS
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=None),session=object(),
        user_id=7,run_id='position-enrichment',model_led_coach=True)
    async def read(call):
        if call.name == 'get_portfolio_and_exposure':
            value = portfolio([dict(bot_id=129,symbol='BTC',is_live=False,setup_id=9,strategy_id=3,
                setup_name='Mijn bevestigd BTC-plan',strategy_name='Mijn BTC-strategie',name='Mijn BTC-bot',
                paper_cash_eur=20,position_qty=.1)])
            value['results'][0]['data']['global'] = dict(currency='EUR',cash_balance=20)
            return value
        if call.name == 'get_decision_history':
            return history([dict(bot_id=129,symbol='BTC',is_live=False,action='hold',
                decision_at='2026-12-06T18:00:00+00:00',safety_reason='De voorwaarde is niet vervuld.')])
        assert call.inputs == dict(asset='BTC',setup_id=9,bot_id=129,environment='paper')
        assert call.read_tools == POSITION_PLAN_READS
        facts = dict(
            read_active_setup=dict(setup_id=9,name='Mijn bevestigd BTC-plan',symbol='BTC',pair='BTC/EUR',market_id=2,
                min_benchmark_score=60,max_benchmark_score=90),
            read_linked_strategy=dict(setup_id=9,strategy_id=3,name='Mijn BTC-strategie'),
            read_asset_scores=dict(symbol='BTC',pair='BTC/EUR',market_id=2,source_status='available',benchmark_score=40,
                oldest_indicator_source_observed_at='2026-12-06T18:30:00+00:00'),
            read_profile=dict(has_profile=True,trader_profile=dict(trader_types=['swing_trader'],
                primary_timeframes=['4h'],risk_profiles=['conservative'],behavior_flags=[])),
        )
        return {'status':'completed','results':[dict(scope=k,status='completed',data=v) for k,v in facts.items()]}
    front.reads = read
    result = asyncio.run(front.run(force_read_repair=True,message=QUESTION,instructions='',conversation_context={},locale='nl',
        verified_asset='BTC',workspace_hints={'time_zone':'Europe/Amsterdam'}))
    assert '40' in result.response.text and '60–90' in result.response.text
    verified = asyncio.run(FinnResponsesAnswerVerifier().verify(message=QUESTION,result=result.response,
        locale='nl',user_time_zone='Europe/Amsterdam'))
    assert verified.status == 'completed', verified.reason
    from copy import deepcopy
    altered = deepcopy(result.response.tool_trace)
    altered[-1]['arguments']['setup_id'] = 99
    rejected = asyncio.run(FinnResponsesAnswerVerifier().verify(message=QUESTION,
        result=replace(result.response,tool_trace=altered),locale='nl',user_time_zone='Europe/Amsterdam'))
    assert rejected.status == 'unavailable'


def test_native_btc_parent_read_preserves_same_owner_facts_without_main_rewrite():
    parent = {"status": "completed", "results": [
        {"scope": "read_active_setup", "status": "completed", "data": {
            "setup_id": 9, "name": "Mijn bevestigd BTC-plan", "symbol": "BTC",
            "pair": "BTC/EUR", "market_id": 2,
            "min_benchmark_score": 60, "max_benchmark_score": 90,
        }},
        {"scope": "read_linked_strategy", "status": "completed", "data": {
            "setup_id": 9, "strategy_id": 3, "name": "Mijn BTC-strategie",
        }},
        {"scope": "read_linked_bot", "status": "completed", "data": {
            "bot_id": 129, "setup_id": 9, "strategy_id": 3, "symbol": "BTC",
            "is_live": False,
        }},
        {"scope": "read_asset_scores", "status": "completed", "data": {
            "symbol": "BTC", "pair": "BTC/EUR", "market_id": 2,
            "source_status": "available", "benchmark_score": 40,
        }},
    ]}

    def run_with_main_text(text):
        fake = FakeResponses(
            response("read", calls=(tool_call("plan", "get_active_plan_and_strategy", {
                "asset": "BTC", "quote_currency": "EUR",
            }),)),
            response("answer", text=text),
        )
        front = FinnResponsesFrontDoor(
            client=SimpleNamespace(responses=fake), session=object(), user_id=7,
            run_id="native-parent-plan", model_led_coach=True,
        )
        async def read(_call):
            return parent
        front.reads = read
        result = asyncio.run(front.run(
            message=QUESTION, instructions="", conversation_context={}, locale="nl",
            verified_asset="BTC",
        ))
        assert fake.requests[0]["tool_choice"] == "auto"
        assert result.response.tool_trace[0]["result"]["results"] == parent["results"]
        assert result.response.text == text
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        return result

    wrong = run_with_main_text("Mijn BTC-plan scoort 99 en geeft nu koopruimte.")
    assert "60–90" not in wrong.response.text  # QA content negative, never source-certified.
    right = run_with_main_text("Mijn opgeslagen BTC/EUR-plan heeft scoreband 60–90; de gelezen score is 40.")
    assert "60–90" in right.response.text and "score is 40" in right.response.text
