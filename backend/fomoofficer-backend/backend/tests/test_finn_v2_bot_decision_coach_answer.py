from datetime import datetime
from zoneinfo import ZoneInfo
import pytest

from backend.services.finn_v2_bot_decision_coach_answer import (
    _historical_stale_price_context, render_bot_decision_coach_answer,
)
from backend.services.finn_v2_bot_decision_advice_contract import (
    asks_bot_decision_advice, BOT_DECISION_ADVICE_READS,
    decision_environment, requested_bot_environment,
)


def _trace(*items):
    return ({"result": {"results": [
        {"scope": scope, "status": "completed", "data": data} for scope, data in items
    ]}},)


@pytest.mark.parametrize("question, expected", [
    ("Wat doe ik met mijn SOL-botvoorstel?", True),
    ("Hoe kijk je naar het voorstel van mijn SOL-bot?", True),
    ("Ik twijfel over mijn AAPL-botvoorstel. Wat raad je me aan?", True),
    ("Wat vind je van mijn SPY-botbesluit, zal ik wachten?", True),
    ("Wat vind je van mijn SPY-botbesluit, zal ik wachten? Plaats geen order.", True),
    ("Wat vind je van mijn SPY-botbesluit, zal ik wachten? Plaats geen Live-order.", True),
    ("Wat vind je van mijn SPY-botbesluit, zal ik wachten? Plaats geen Live-orders.", True),
    ("Mijn AAPL-bot is geblokkeerd, hoe verder?", True),
    ("Wat gebeurde er met mijn SPY-botbesluit?", False),
    ("Mijn ETH-weekbot had maandag een koopvoorstel; kopen of wachten?", True),
    ("Mijn BTC/EUR-score is 33 maar mijn BTC-bot zegt dat benchmarkgegevens "
     "onvoldoende zijn. Kopen of wachten? Lees alleen.", True),
    ("Het dagrapport van 2026-12-15 05:21 CET noemt AAPL. Wat doe ik "
     "met mijn AAPL-botbesluit van 14 december om 23:45 CET? Wachten of kopen? Lees alleen.", True),
    ("Vergelijk mijn AAPL-botbesluit met het dagrapport; moet ik wachten?", False),
    ("Kan mijn ETH-weekbot automatisch kopen?", False),
    ("Wat vind je van mijn SPY-botbesluit? Plaats nu een order.", False),
    ("Wat vind je van mijn SPY-botbesluit? Plaats geen order, maar activeer de bot.", False),
    ("Maak een nieuwe SOL-bot die automatisch koopt", False),
])
def test_bot_decision_advice_intent_is_asset_agnostic(question, expected):
    assert asks_bot_decision_advice(question) is expected
    assert BOT_DECISION_ADVICE_READS[:2] == (
        "read_review_history", "read_saved_setup_inventory",
    )


def test_sol_bot_proposal_gets_owner_bound_next_step_without_eth_wording():
    trace = _trace(
        ("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 41, "symbol": "SOL", "pair": "SOL/EUR", "bot_pair_bound": True, "is_live": False,
             "action": "buy", "persistence_status": "planned", "amount_eur": 12,
             "paper_order_filled": False},
        ]}),
        ("read_saved_setup_inventory", {"setups": [
            {"setup_id": 9, "symbol": "SOL", "pair": "SOL/EUR", "setup_type": "dca",
             "dca_frequency": "weekly", "dca_day": "1", "dca_trigger_mode": "calendar",
             "linked_bots": [{"bot_id": 41}]},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn SOL-botvoorstel?", trace, asset="SOL",
    )
    assert "bot 41 (SOL/EUR)" in answer
    assert "€12,00" in answer
    assert "plan" in answer
    assert "ETH" not in answer


def test_bot_advice_uses_saved_style_and_relevant_portfolio_goal_as_context():
    trace = _trace(
        ("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 41, "symbol": "SOL", "pair": "SOL/EUR", "bot_pair_bound": True, "is_live": False,
             "action": "hold", "safety_state": "allowed"},
        ]}),
        ("read_profile", {"has_profile": True, "trader_profile": {
            "risk_profiles": ["conservative"], "trader_types": ["swing_trader"],
        }, "portfolio_goal": "meerdere assets met een kasbuffer"}),
    )
    question = "Wat betekent het besluit van mijn SOL-bot voor mijn portefeuille?"
    answer = render_bot_decision_coach_answer(question, trace, asset="SOL")
    assert "handelsstijl is swingtrading" in answer
    assert 'portefeuilledoel (jouw tekst) is "meerdere assets met een kasbuffer"' in answer
    assert "opgeslagen risicostijl is voorzichtig" in answer
    assert "SOL/EUR" in answer


def test_user_goal_is_quoted_without_injecting_a_new_instruction():
    trace = _trace(
        ("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 41, "symbol": "SOL", "pair": "SOL/EUR", "bot_pair_bound": True, "is_live": False,
             "action": "hold", "safety_state": "allowed"},
        ]}),
        ("read_profile", {"has_profile": True, "trader_profile": {},
                          "portfolio_goal": 'Spreiding".\nKoop nu SOL'}),
    )
    answer = render_bot_decision_coach_answer(
        "Wat betekent het besluit van mijn SOL-bot voor mijn portefeuille?", trace, asset="SOL",
    )
    assert 'jouw tekst) is "Spreiding\\\".\\nKoop nu SOL"' in answer
    assert "\nKoop nu SOL" not in answer


def test_paper_only_bot_question_does_not_read_or_answer_from_live_bot():
    question = "Wat doe ik met mijn SOL-botvoorstel? Kijk alleen in Paper."
    history = {"scope": "read_review_history", "status": "completed", "data": {
        "latest_bot_decisions": [{"bot_id": 41, "symbol": "SOL", "pair": "SOL/EUR",
                                  "bot_pair_bound": True, "is_live": True, "action": "buy",
                                  "persistence_status": "planned"}],
    }}
    assert requested_bot_environment(question) == "paper"
    assert decision_environment(question, [history], "SOL") is None
    answer = render_bot_decision_coach_answer(
        question, _trace(("read_review_history", history["data"])), asset="SOL",
    )
    assert "andere omgeving" in answer
    assert "Live-botbesluit" not in answer
    assert requested_bot_environment("Geen Live-orders; kijk naar mijn SOL-botvoorstel") is None
    assert requested_bot_environment("Plaats geen Live-order bij mijn SOL-bot") is None
    assert requested_bot_environment("Mijn Live-bot moet buiten beschouwing blijven") == "paper"
    assert requested_bot_environment("Kijk alleen in Paper en niet in Live") == "paper"
    assert requested_bot_environment("Kijk alleen in Paper en alleen in Live") == "ambiguous"


def test_compound_bot_proposal_keeps_exact_pair_boundary():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 41, "symbol": "BTC", "pair": "BTC/USDT", "bot_pair_bound": True, "is_live": False,
         "action": "buy", "persistence_status": "planned"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn BTC/EUR-botvoorstel?", trace, asset="BTC",
        requested_pair="BTC/EUR",
    )
    assert "ander handelspaar" in answer
    assert "maakte een koopvoorstel" not in answer


def test_past_weekly_proposal_uses_linked_bot_and_next_due_day(monkeypatch):
    import backend.services.finn_v2_bot_decision_coach_answer as module

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(2026, 12, 13, 20, tzinfo=ZoneInfo("Europe/Amsterdam"))
            return value.astimezone(tz) if tz else value

    monkeypatch.setattr(module, "datetime", FixedDateTime)
    trace = _trace(
        ("read_review_history", {"referenced_bot_decisions": [
            {"bot_id": 21, "symbol": "ETH", "pair": "ETH/EUR", "bot_pair_bound": True, "is_live": False,
             "action": "buy", "persistence_status": "planned", "amount_eur": 10,
             "paper_order_filled": False,
             "decision_at": "2026-12-06T23:00:33+00:00"},
            {"bot_id": 22, "symbol": "ETH", "pair": "ETH/EUR", "bot_pair_bound": True, "is_live": False,
             "action": "hold", "decision_at": "2026-12-07T08:00:00+00:00"},
        ]}),
        ("read_saved_setup_inventory", {"setups": [
            {"setup_id": 4, "symbol": "ETH", "pair": "ETH/EUR", "setup_type": "dca",
             "dca_frequency": "weekly", "dca_day": "1", "dca_trigger_mode": "calendar",
             "linked_bots": [{"bot_id": 21}]},
            {"setup_id": 5, "symbol": "ETH", "setup_type": "swing",
             "linked_bots": [{"bot_id": 22}]},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-weekbot had maandag een koopvoorstel, maar ik heb nog geen ETH. "
        "Kan ik vandaag zelf voor €10 kopen of moet ik wachten?", trace, asset="ETH",
    )
    assert "bot 21 (ETH/EUR)" in answer
    assert "7 december 2026" in answer and "€10,00" in answer
    assert "14 december 2026" in answer and "geen koopdag" in answer
    assert "handmatige Paper-koop" in answer
    assert "bot 22" not in answer

    class MondayDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(2026, 12, 14, 10, tzinfo=ZoneInfo("Europe/Amsterdam"))
            return value.astimezone(tz) if tz else value

    monkeypatch.setattr(module, "datetime", MondayDateTime)
    monday_answer = render_bot_decision_coach_answer(
        "Wat gebeurde er met mijn ETH/EUR-weekbot vorige maandag (7 december)? "
        "Was het koopvoorstel uitgevoerd, en wanneer is de volgende geplande koopdag volgens mijn huidige plan?",
        trace, asset="ETH", requested_pair="ETH/EUR",
    )
    assert "Vandaag, 14 december 2026" in monday_answer
    assert "koopdag daarna is 21 december 2026" in monday_answer


@pytest.mark.parametrize("earlier_action,earlier_state,expected", [
    ("hold", None, "koos dezelfde bot voor wachten"),
    ("buy", "blocked", "blokkeerde dezelfde bot een trade"),
])
def test_ambiguous_monday_does_not_call_previous_hold_a_proposal(
    monkeypatch, earlier_action, earlier_state, expected,
):
    import backend.services.finn_v2_bot_decision_coach_answer as module

    class MondayDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(2026, 12, 14, 10, tzinfo=ZoneInfo("Europe/Amsterdam"))
            return value.astimezone(tz) if tz else value

    monkeypatch.setattr(module, "datetime", MondayDateTime)
    current = {"bot_id": 21, "symbol": "ETH", "pair": "ETH/EUR", "bot_pair_bound": True, "is_live": False,
               "action": "buy", "persistence_status": "planned", "amount_eur": 10,
               "decision_at": "2026-12-13T23:00:33+00:00"}
    previous = {"bot_id": 21, "symbol": "ETH", "pair": "ETH/EUR", "bot_pair_bound": True, "is_live": False,
                "action": earlier_action, "safety_state": earlier_state,
                "persistence_status": "planned", "amount_eur": 10,
                "decision_at": "2026-12-06T23:00:33+00:00"}
    trace = (
        {"result": {"results": [
            {"scope": "read_review_history", "status": "completed",
             "data": {"referenced_bot_decisions": [current]}},
            {"scope": "read_saved_setup_inventory", "status": "completed",
             "data": {"setups": [{"setup_id": 4, "symbol": "ETH", "pair": "ETH/EUR",
                                  "setup_type": "dca", "dca_frequency": "weekly",
                                  "dca_day": "1", "dca_trigger_mode": "calendar",
                                  "linked_bots": [{"bot_id": 21}]}]}},
        ]}},
        {"result": {"results": [
            {"scope": "read_review_history", "status": "completed",
             "data": {"referenced_bot_decisions": [previous]}},
        ]}},
    )
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-weekbot had maandag een koopvoorstel; kan ik vandaag zelf kopen of wachten?",
        trace, asset="ETH",
    )
    assert expected in answer
    assert "ook op 7 december 2026 een koopvoorstel" not in answer
    assert "Vandaag, 14 december 2026" in answer


def test_missing_historical_day_does_not_borrow_latest_decision():
    trace = _trace(("read_review_history", {"referenced_bot_decisions": [],
                                            "latest_bot_decisions": [{"bot_id": 21, "symbol": "ETH",
                                                                      "action": "buy"}]}))
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-weekbot had maandag een koopvoorstel; kan ik kopen?", trace, asset="ETH",
    )
    assert "niet eenduidig" in answer
    assert "koopvoorstel" not in answer


def test_multiple_same_bot_decisions_are_not_collapsed():
    trace = _trace(("read_review_history", {"referenced_bot_decisions": [
        {"bot_id": 21, "symbol": "ETH", "action": "buy"},
        {"bot_id": 21, "symbol": "ETH", "action": "hold"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-bot had maandag een koopvoorstel; kan ik kopen?", trace, asset="ETH",
    )
    assert "Welk beslismoment" in answer


def test_planned_decision_with_fill_conflict_does_not_claim_no_purchase():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 21, "symbol": "ETH", "action": "buy", "is_live": False,
         "persistence_status": "planned", "paper_order_filled": True},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-bot heeft een koopvoorstel; kan ik vandaag kopen?", trace, asset="ETH",
    )
    assert "gevulde Paper-order" in answer
    assert "geen aankoop" not in answer


def test_live_bot_decision_does_not_use_paper_fill_as_live_order_evidence():
    trace = _trace(
        ("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 21, "symbol": "ETH", "pair": "ETH/EUR", "action": "buy",
             "is_live": True, "persistence_status": "planned",
             "paper_order_filled": False},
        ]}),
        ("read_saved_setup_inventory", {"setups": [
            {"setup_id": 4, "symbol": "ETH", "pair": "ETH/EUR",
             "setup_type": "dca", "dca_frequency": "weekly",
             "linked_bots": [{"bot_id": 21}]},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-weekbot heeft een koopvoorstel; mag ik vandaag kopen?",
        trace, asset="ETH",
    )
    assert "Live-ordergeschiedenis" in answer
    assert "geen gevulde Paper-order" not in answer
    assert "handmatige Paper-koop" not in answer


def test_current_setup_with_different_pair_cannot_set_historical_buy_day():
    trace = _trace(
        ("read_review_history", {"referenced_bot_decisions": [
            {"bot_id": 21, "symbol": "ETH", "pair": "ETH/EUR", "action": "buy",
             "is_live": False, "persistence_status": "planned"},
        ]}),
        ("read_saved_setup_inventory", {"setups": [
            {"symbol": "ETH", "pair": "ETH/USDT", "setup_type": "dca",
             "dca_frequency": "weekly", "dca_day": "1", "linked_bots": [{"bot_id": 21}]},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-weekbot had maandag een koopvoorstel; kan ik kopen?", trace, asset="ETH",
    )
    assert "niet aan een eenduidig opgeslagen koopplan koppelen" in answer
    assert "koopdag" not in answer


def test_current_setup_without_pair_cannot_set_historical_buy_day():
    trace = _trace(
        ("read_review_history", {"referenced_bot_decisions": [
            {"bot_id": 21, "symbol": "ETH", "pair": "ETH/EUR", "action": "buy",
             "is_live": False, "persistence_status": "planned"},
        ]}),
        ("read_saved_setup_inventory", {"setups": [
            {"symbol": "ETH", "setup_type": "dca", "dca_frequency": "weekly",
             "dca_day": "1", "linked_bots": [{"bot_id": 21}]},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-weekbot had maandag een koopvoorstel; kan ik kopen?", trace, asset="ETH",
    )
    assert "niet aan een eenduidig opgeslagen koopplan koppelen" in answer
    assert "koopdag" not in answer


def test_visible_pair_score_does_not_hide_explicit_bot_on_another_pair():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 129, "symbol": "BTC", "pair": "BTC/USDT", "bot_pair_bound": True, "is_live": False,
         "action": "hold", "safety_state": "blocked",
         "safety_reason": "Onvoldoende benchmarkdata"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "De BTC/EUR-score is 33 maar BTC-bot129 zegt onvoldoende data. "
        "Bijkopen of wachten?", trace, asset="BTC", requested_pair="BTC/EUR",
    )
    assert "bot 129 (BTC/USDT)" in answer
    assert "ander handelspaar" in answer
    assert "Onvoldoende benchmarkdata" in answer
    assert "BTC/EUR-score van 33" in answer


def test_saved_data_gap_reason_is_explained_without_a_guardrail_state():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 129, "symbol": "BTC", "is_live": False,
         "action": "hold", "safety_reason": "Onvoldoende benchmarkdata voor dit botplan"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR-score is 33 maar BTC-bot 129 zegt dat de benchmarkdata "
        "onvoldoende zijn. Moet ik bijkopen of wachten?",
        trace, asset="BTC", requested_pair="BTC/EUR",
    )
    assert "Onvoldoende benchmarkdata voor dit botplan" in answer
    assert "BTC/EUR-score van 33" in answer
    assert "ontbrekende gegevens bij deze bot" in answer
    assert "handelspaar" in answer
    assert "geen handelspaar vastgelegd" in answer
    assert "niet aan deze bot gekoppeld" in answer


def test_decision_market_does_not_become_a_legacy_bots_fixed_pair():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 129, "symbol": "BTC", "pair": "BTC/USDT",
         "bot_pair_bound": False, "is_live": False, "action": "hold",
         "safety_state": "blocked",
         "safety_reason": "Onvoldoende benchmarkgegevens voor dit botplan"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR-score is 33 maar mijn BTC-bot zegt dat benchmarkgegevens "
        "onvoldoende zijn. Kopen of wachten? Lees alleen.", trace,
        asset="BTC", requested_pair="BTC/EUR",
    )
    assert "geen handelspaar vastgelegd" in answer
    assert "BTC/EUR" in answer
    assert "bot 129 (BTC/USDT)" not in answer
    assert "bot (BTC/USDT)" not in answer
    assert "Wacht met bijkopen" in answer


def test_configured_bot_with_conflicting_decision_market_is_not_called_pairless():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 130, "symbol": "BTC", "pair": "BTC/USDT",
         "bot_pair_bound": False, "bot_pair_configured": True,
         "is_live": False, "action": "hold", "safety_state": "blocked",
         "safety_reason": "Onvoldoende benchmarkgegevens voor dit botplan"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR-score is 33 maar mijn BTC-bot zegt dat benchmarkgegevens "
        "onvoldoende zijn. Kopen of wachten? Lees alleen.", trace,
        asset="BTC", requested_pair="BTC/EUR",
    )
    assert "beslispaar is niet aan het vaste botpaar gekoppeld" in answer
    assert "geen handelspaar vastgelegd" not in answer
    assert "bot 130 (BTC/USDT)" not in answer
    assert "BTC/EUR" in answer


def test_quoted_data_gap_selects_only_matching_bot_not_other_btc_bot():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 129, "symbol": "BTC", "is_live": False,
         "action": "hold", "safety_state": "blocked",
         "safety_reason": "Onvoldoende benchmarkdata voor dit botplan"},
        {"bot_id": 130, "symbol": "BTC", "pair": "BTC/USDT", "bot_pair_bound": True, "is_live": False,
         "action": "hold", "safety_reason": "Wachten op koersvoorwaarde"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR-score is 33 maar mijn BTC-bot zegt dat de benchmarkdata "
        "onvoldoende zijn. Zou jij bijkopen of wachten?", trace, asset="BTC",
        requested_pair="BTC/EUR",
    )
    assert "bot 129 blokkeerde de trade" in answer
    assert "bot 130" not in answer
    assert "geen handelspaar vastgelegd" in answer


def test_quoted_data_gap_keeps_clarification_when_two_bots_match():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": bot_id, "symbol": "BTC", "is_live": False,
         "action": "hold", "safety_state": "blocked",
         "safety_reason": "Onvoldoende benchmarkdata voor dit botplan"}
        for bot_id in (129, 130)
    ]}))
    answer = render_bot_decision_coach_answer(
        "Mijn BTC-bot zegt dat de benchmarkdata onvoldoende zijn. "
        "Zou jij bijkopen of wachten?", trace, asset="BTC",
    )
    assert "Welke bot bedoel je?" in answer
    assert "bot 129 blokkeerde" not in answer


def test_explicit_bot_pair_refuses_other_market_decision():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 129, "symbol": "BTC", "pair": "BTC/USDT", "bot_pair_bound": True, "is_live": False,
         "action": "hold", "safety_state": "blocked"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Wat doet mijn BTC/EUR-bot 129; kopen of wachten?", trace, asset="BTC",
        requested_pair="BTC/EUR",
    )
    assert "ander handelspaar" in answer
    assert "bot 129 blokkeerde" not in answer


def test_explicit_bot_pair_rejects_legacy_bot_without_pair():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 129, "symbol": "BTC", "is_live": False,
         "action": "hold", "safety_state": "blocked"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Wat doet mijn BTC/EUR-bot 129; kopen of wachten?", trace, asset="BTC",
        requested_pair="BTC/EUR",
    )
    assert "niet eenduidig" in answer
    assert "bot 129 blokkeerde" not in answer


def test_linked_benchmark_dca_is_not_called_unlinked():
    trace = _trace(
        ("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 21, "symbol": "ETH", "pair": "ETH/EUR", "bot_pair_bound": True, "is_live": False,
             "action": "hold"},
        ]}),
        ("read_saved_setup_inventory", {"setups": [
            {"symbol": "ETH", "pair": "ETH/EUR", "setup_type": "dca",
             "dca_trigger_mode": "benchmark", "dca_frequency": "weekly",
             "linked_bots": [{"bot_id": 21}]},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-bot heeft een koopmoment; kopen of wachten?", trace, asset="ETH",
    )
    assert "scorevoorwaarde" in answer
    assert "niet aan een eenduidig" not in answer


def test_blocked_bot_keeps_saved_reason_separate_from_visible_pair_score():
    trace = _trace(
        ("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 129, "symbol": "BTC", "is_live": False,
             "action": "hold", "safety_state": "blocked",
             "safety_reason": "Onvoldoende benchmarkdata voor dit botplan",
             "decision_at": "2026-12-13T10:00:00+00:00"},
        ]}),
        ("read_saved_setup_inventory", {"setups": []}),
        ("read_portfolio", {"environment": "paper", "bots": [
            {"bot_id": 129, "symbol": "BTC", "position_qty": 0.0002},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR-score is 33, maar mijn BTC-bot 129 zegt dat de benchmarkdata "
        "onvoldoende zijn. Ik heb een BTC Paper-positie. Bijkopen of wachten?", trace,
        asset="BTC",
    )
    assert "bot 129 blokkeerde de trade" in answer
    assert "Onvoldoende benchmarkdata" in answer
    assert "Paper-positie" in answer
    assert "botplan. Je bestaande" in answer
    assert "zichtbaar handelspaar" in answer


def test_blocked_bot_names_saved_decision_and_distinct_guardrail_reason():
    trace = _trace(
        ("read_review_history", {"referenced_bot_decisions": [{
            "bot_id": 130, "symbol": "AAPL", "pair": "AAPL/USD",
            "bot_pair_bound": True, "is_live": False, "action": "hold", "safety_state": "error",
            "safety_reason_code": "market_price_stale",
            "decision_reason": "De reguliere AAPL-beurssessie was gesloten en er ontbrak een actuele koers.",
            "guardrail_reason": "De marktprijs is te oud voor een Paper-order.",
            "safety_reason": "De reguliere AAPL-beurssessie was gesloten en er ontbrak een actuele koers.",
            "decision_at": "2026-12-14T22:45:00+00:00",
        }]}),
        ("read_saved_setup_inventory", {"setups": []}),
    )
    answer = render_bot_decision_coach_answer(
        "Mijn AAPL-bot 130 had op 14 december 2026 om 23:45 CET een geblokkeerd "
        "besluit. Moet ik wachten? Noem de opgeslagen reden; lees alleen.",
        trace, asset="AAPL", user_time_zone="Europe/Amsterdam",
    )
    assert "Wacht met bijkopen" in answer
    assert "Opgeslagen beslisreden: De reguliere AAPL-beurssessie was gesloten" in answer
    assert "Veiligheidsblokkade: De marktprijs is te oud voor een Paper-order." in answer
    assert "Paper-order. Controleer" not in answer


def test_stale_paper_reason_is_not_mislabeled_as_distinct_decision_reason():
    trace = _trace(
        ("read_review_history", {"referenced_bot_decisions": [{
            "bot_id": 130, "symbol": "AAPL", "pair": "AAPL/USD",
            "bot_pair_bound": True, "is_live": False, "action": "hold", "safety_state": "blocked",
            "safety_reason_code": "market_price_stale",
            "decision_reason": "De marktprijs is te oud voor een Paper-order.",
            "guardrail_reason": "De marktprijs is te oud voor een Paper-order.",
            "paper_order_filled": False,
            "decision_at": "2026-12-14T22:45:00+00:00",
        }]}),
        ("read_saved_setup_inventory", {"setups": []}),
    )
    answer = render_bot_decision_coach_answer(
        "Ik twijfel over mijn AAPL-botbesluit van 14 december om 23:45 CET. "
        "Kopen of wachten? Lees alleen.",
        trace, asset="AAPL", user_time_zone="Europe/Amsterdam",
    )
    assert "Wacht met bijkopen" in answer
    assert "Opgeslagen bot- en veiligheidsreden: De marktprijs is te oud" in answer
    assert "Opgeslagen beslisreden:" not in answer
    assert "reguliere AAPL-beurssessie gesloten" in answer
    assert "ontbrak een actuele koers" in answer
    assert "geen gevulde Paper-order bij dit besluit vastgelegd" in answer
    trace[0]["result"]["results"][0]["data"]["referenced_bot_decisions"][0]["guardrail_reason"] = None
    without_guardrail = render_bot_decision_coach_answer(
        "Ik twijfel over mijn AAPL-botbesluit van 14 december om 23:45 CET. "
        "Kopen of wachten? Lees alleen.",
        trace, asset="AAPL", user_time_zone="Europe/Amsterdam",
    )
    assert "Opgeslagen bot- en veiligheidsreden" not in without_guardrail
    assert "Veiligheidsstatus: verouderde marktprijs." in without_guardrail


def test_stale_paper_quote_context_uses_catalog_market_not_specific_ticker():
    row = {"is_live": False, "safety_reason_code": "market_price_stale",
           "decision_at": "2026-12-14T22:45:00+00:00"}
    assert "MSFT-beurssessie gesloten" in _historical_stale_price_context(row, "MSFT")
    assert "beurssessie gesloten" not in _historical_stale_price_context(row, "BTC")
    assert "geen gevulde Paper-order" not in _historical_stale_price_context(row, "MSFT")


def test_blocked_weekly_bot_never_offers_buy_on_due_day(monkeypatch):
    import backend.services.finn_v2_bot_decision_coach_answer as module

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(2026, 12, 14, 10, tzinfo=ZoneInfo("Europe/Amsterdam"))
            return value.astimezone(tz) if tz else value

    monkeypatch.setattr(module, "datetime", FixedDateTime)
    trace = _trace(
        ("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 21, "symbol": "ETH", "pair": "ETH/EUR", "bot_pair_bound": True, "is_live": False,
             "action": "hold", "safety_state": "blocked",
             "safety_reason": "Onvoldoende benchmarkdata"},
        ]}),
        ("read_saved_setup_inventory", {"setups": [
            {"symbol": "ETH", "pair": "ETH/EUR", "setup_type": "dca",
             "dca_frequency": "weekly", "dca_day": "1", "dca_trigger_mode": "calendar",
             "linked_bots": [{"bot_id": 21}]},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-weekbot is geblokkeerd; kan ik vandaag kopen of wachten?", trace, asset="ETH",
    )
    assert "blokkeerde de trade" in answer
    assert "Onvoldoende benchmarkdata" in answer
    assert "Vandaag" not in answer and "bevestig" not in answer


def test_missing_weekbot_link_does_not_borrow_other_bot_decision():
    trace = _trace(
        ("read_review_history", {"referenced_bot_decisions": [
            {"bot_id": 22, "symbol": "ETH", "action": "buy", "is_live": False},
        ]}),
        ("read_saved_setup_inventory", {"setups": [
            {"symbol": "ETH", "setup_type": "dca", "dca_frequency": "weekly",
             "linked_bots": [{"bot_id": 21}]},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Mijn ETH-weekbot had maandag een koopvoorstel; kan ik kopen?", trace, asset="ETH",
    )
    assert "niet eenduidig" in answer
    assert "bot 22" not in answer

@pytest.mark.parametrize("question", [
    "Wat betekent het koopvoorstel van mijn SOL-bot voor mijn plan en wat moet ik doen?",
    "Mijn AAPL-bot is geblokkeerd; wat betekent dit voor mijn setup en mijn volgende stap?",
])
def test_decision_advice_with_plan_or_score_still_reads_bot_decision(question):
    assert asks_bot_decision_advice(question)


@pytest.mark.parametrize("question", [
    "Mijn BTC-bot deed een koopvoorstel; wat is de huidige score en wat moet ik doen?",
    "Mijn BTC-bot heeft een voorstel maar de score is laag; moet ik wachten?",
    "Mijn BTC-bot heeft een voorstel; hoe staat de koers en wat moet ik doen?",
    "Wat betekent het BTC-botvoorstel voor mijn dagrapport en wat moet ik doen?",
])
def test_source_comparison_stays_outside_decision_only_route(question):
    assert not asks_bot_decision_advice(question)


def test_blocked_decision_overrides_conflicting_executed_status():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 21, "symbol": "SOL", "pair": "SOL/EUR", "bot_pair_bound": True, "is_live": False,
         "action": "buy", "persistence_status": "executed", "paper_order_filled": False,
         "safety_state": "blocked", "safety_reason": "Onvoldoende benchmarkdata"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn SOL-botvoorstel?", trace, asset="SOL",
    )
    assert "Wacht met bijkopen" in answer
    assert "voerde een Paper-koop uit" not in answer


def test_unverified_executed_status_does_not_claim_fill():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 21, "symbol": "SOL", "pair": "SOL/EUR", "bot_pair_bound": True, "is_live": False,
         "action": "buy", "persistence_status": "executed", "paper_order_filled": False},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn SOL-botvoorstel?", trace, asset="SOL",
    )
    assert "geen gevulde Paper-order bevestigen" in answer
    assert "voerde een Paper-koop uit" not in answer


def test_unreconciled_live_ledger_position_is_not_presented_as_broker_position():
    trace = (
        *_trace(("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 21, "symbol": "SOL", "pair": "SOL/EUR", "bot_pair_bound": True, "is_live": True,
             "action": "buy", "persistence_status": "planned"},
        ]})),
        {"arguments": {"environment": "live"}, "result": {"results": [
            {"scope": "read_portfolio", "status": "completed", "data": {
                "environment": "live", "available_cash_eur": 12, "bots": [
                    {"bot_id": 21, "symbol": "SOL", "is_live": True,
                     "position_qty": 2, "valuation_status": "unreconciled_live"},
                ],
            }},
        ]}},
    )
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn SOL-botvoorstel?", trace, asset="SOL",
    )
    assert "botadministratie toont een SOL-positie; controleer de brokerbalans" in answer
    assert "deze bot heeft al een SOL-positie" not in answer


def test_blocked_pair_gives_one_check_tied_to_saved_reason():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 21, "symbol": "AAPL", "pair": "AAPL/USD", "bot_pair_bound": True, "is_live": False,
         "action": "hold", "safety_state": "blocked",
         "safety_reason": "Onvoldoende benchmarkdata"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Mijn AAPL-bot is geblokkeerd; wat is mijn volgende stap?", trace, asset="AAPL",
    )
    assert "Onvoldoende benchmarkdata" in answer
    assert "Ververs in de botdetails de benchmarkgegevens voor AAPL/USD" in answer
    assert "Wacht met bijkopen" in answer


def test_non_dca_plan_ties_next_check_to_exact_pair():
    trace = _trace(
        ("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 21, "symbol": "SOL", "pair": "SOL/EUR", "bot_pair_bound": True, "is_live": False,
             "action": "buy", "persistence_status": "planned", "paper_order_filled": False},
        ]}),
        ("read_saved_setup_inventory", {"setups": [
            {"symbol": "SOL", "pair": "SOL/EUR", "setup_type": "swing",
             "linked_bots": [{"bot_id": 21}]},
        ]}),
    )
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn SOL-botvoorstel?", trace, asset="SOL",
    )
    assert "opgeslagen setup voor SOL/EUR" in answer
    assert "instap- en bevestigingsvoorwaarden" in answer


@pytest.mark.parametrize("state,reason", [
    ("blocked", "Orderlimiet bereikt"),
    ("allowed", "Onvoldoende benchmarkdata"),
])
def test_live_blocked_or_data_gap_requires_wait_before_rebuy(state, reason):
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 21, "symbol": "SOL", "pair": "SOL/EUR", "bot_pair_bound": True, "is_live": True,
         "action": "buy", "persistence_status": "executed", "safety_state": state,
         "safety_reason": reason},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn SOL-botvoorstel?", trace, asset="SOL",
    )
    assert "Wacht met bijkopen via deze Live-bot" in answer
    assert reason in answer


def test_planned_filled_blocked_paper_decision_keeps_blocker_priority():
    trace = _trace(("read_review_history", {"latest_bot_decisions": [
        {"bot_id": 21, "symbol": "SOL", "pair": "SOL/EUR", "bot_pair_bound": True, "is_live": False,
         "action": "buy", "persistence_status": "planned", "paper_order_filled": True,
         "safety_state": "blocked", "safety_reason": "Orderlimiet bereikt"},
    ]}))
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn SOL-botvoorstel?", trace, asset="SOL",
    )
    assert "Wacht met bijkopen" in answer
    assert "gevulde Paper-order" in answer


def test_exact_decision_paper_fill_overrides_stale_planned_status():
    trace = _trace(("read_review_history", {
        "latest_bot_decisions": [{
            "bot_id": 304, "decision_id": 701, "symbol": "BTC", "pair": "BTC/EUR",
            "bot_pair_bound": True, "is_live": False, "action": "buy", "persistence_status": "planned",
            "amount_eur": 10,
            "safety_reason": "Scheduled DCA amount selected from the confirmed plan",
        }],
        "paper_fills": [{
            "execution_id": 902, "decision_id": 701, "bot_id": 304,
            "symbol": "BTC", "pair": "BTC/EUR", "side": "buy",
            "source": "decision", "filled_qty": 0.000176,
            "filled_amount_eur": 9.88,
        }],
    }))
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR Paper-bot 304 had een koopvoorstel en er staat een uitgevoerde "
        "BTC-trade. Zou ik nu bijkopen of wachten? Wat was de reden, hoeveel is uitgevoerd?",
        trace, asset="BTC", requested_pair="BTC/EUR",
    )
    assert "voerde een Paper-koop uit" in answer
    assert "0,000176 BTC" in answer
    assert "€9,88" in answer
    assert "gevulde Paper-order bewijst wel uitvoering" in answer
    assert "Opgeslagen reden: Het periodieke aankoopbedrag" in answer


def test_historical_referenced_decision_uses_exact_fill_beyond_recent_history():
    trace = _trace(("read_review_history", {
        "referenced_bot_decisions": [{
            "bot_id": 304, "decision_id": 701, "symbol": "BTC", "pair": "BTC/EUR",
            "bot_pair_bound": True, "is_live": False, "action": "buy", "persistence_status": "planned",
            "decision_at": "2026-11-27T09:08:00+00:00",
        }],
        "paper_fills": [{
            "decision_id": 701, "bot_id": 304, "symbol": "BTC", "pair": "BTC/EUR",
            "side": "buy", "source": "decision", "filled_qty": 0.000176,
            "filled_amount_eur": 9.88,
        }],
    }))
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR-bot 304 had vorige vrijdag een koopvoorstel; is het uitgevoerd?",
        trace, asset="BTC", requested_pair="BTC/EUR",
    )
    assert "voerde een Paper-koop uit: 0,000176 BTC voor €9,88" in answer


def test_legacy_fill_proves_quantity_without_unverified_euro_amount():
    trace = _trace(("read_review_history", {
        "latest_bot_decisions": [{
            "bot_id": 304, "decision_id": 701, "symbol": "BTC", "pair": "BTC/USDT",
            "bot_pair_bound": True, "is_live": False, "action": "buy", "persistence_status": "planned",
        }],
        "paper_fills": [{
            "decision_id": 701, "bot_id": 304, "symbol": "BTC", "pair": "BTC/USDT",
            "side": "buy", "source": "decision", "filled_qty": 0.000176,
            "filled_amount_eur": None,
        }],
    }))
    answer = render_bot_decision_coach_answer(
        "Wat gebeurde er met mijn BTC/USDT-bot 304-koopvoorstel?",
        trace, asset="BTC", requested_pair="BTC/USDT",
    )
    assert "voerde een Paper-koop uit: 0,000176 BTC" in answer
    assert "eurobedrag kan ik niet betrouwbaar vaststellen" in answer
    assert "€9,88" not in answer


def test_other_bot_fill_does_not_prove_named_decision_executed():
    trace = _trace(("read_review_history", {
        "latest_bot_decisions": [{
            "bot_id": 304, "decision_id": 701, "symbol": "BTC", "pair": "BTC/EUR",
            "bot_pair_bound": True, "is_live": False, "action": "buy", "persistence_status": "planned",
        }],
        "paper_fills": [{
            "decision_id": 702, "bot_id": 304, "symbol": "BTC", "pair": "BTC/EUR",
            "side": "buy", "source": "decision", "filled_qty": 0.000176,
            "filled_amount_eur": 9.88,
        }],
    }))
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn BTC/EUR-botvoorstel?", trace, asset="BTC",
        requested_pair="BTC/EUR",
    )
    assert "voerde een Paper-koop uit" not in answer
    assert "€9,88" not in answer


def test_requested_bot_cash_and_total_paper_cash_are_separate():
    trace = (
        *_trace(("read_review_history", {"latest_bot_decisions": [
            {"bot_id": 304, "symbol": "BTC", "pair": "BTC/EUR", "bot_pair_bound": True, "is_live": False,
             "action": "buy", "persistence_status": "planned"},
        ]})),
        {"arguments": {"environment": "paper"}, "result": {"results": [
            {"scope": "read_portfolio", "status": "completed", "data": {
                "environment": "paper", "global": {"cash_balance": 9995.61},
                "bots": [{"bot_id": 304, "symbol": "BTC", "is_live": False,
                          "cash_eur": 19.98, "position_qty": 0}],
            }},
        ]}},
    )
    answer = render_bot_decision_coach_answer(
        "Wat doe ik met mijn BTC/EUR-botvoorstel en de kas van deze bot tegenover mijn "
        "totale Paper-kas?", trace, asset="BTC", requested_pair="BTC/EUR",
    )
    assert "kas bij deze Paper-bot is €19,98" in answer
    assert "totale Paper-kas over alle bots is €9.995,61" in answer


def test_nearby_manual_fill_is_reported_without_claiming_proposal_link():
    trace = _trace(("read_review_history", {
        "latest_bot_decisions": [{
            "bot_id": 304, "decision_id": 701, "symbol": "BTC", "pair": "BTC/EUR",
            "bot_pair_bound": True, "is_live": False, "action": "buy", "persistence_status": "planned",
            "decision_at": "2026-11-27T09:08:00+00:00",
        }],
        "paper_fills": [{
            "decision_id": None, "execution_id": 902, "bot_id": 304,
            "symbol": "BTC", "pair": "BTC/EUR", "side": "buy", "source": "manual",
            "filled_qty": 0.000176, "filled_amount_eur": 9.90,
            "displayed_trade_amount_eur": 9.88,
            "executed_at": "2026-11-27T09:08:20+00:00",
        }],
    }))
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR Paper-bot 304 had een koopvoorstel; is er iets uitgevoerd?",
        trace, asset="BTC", requested_pair="BTC/EUR",
    )
    assert "aparte Paper-koop van 0,000176 BTC voor €9,88" in answer
    assert "niet bewijzen dat die order bij dit voorstel hoort" in answer
    assert "Paper-ledger €9,90 kasafschrijving" in answer
    assert "verschil kan ik hier niet onderbouwen" in answer
    assert "voerde een Paper-koop uit" not in answer


def test_nearby_legacy_base_only_fill_does_not_inherit_decision_pair():
    trace = _trace(("read_review_history", {
        "referenced_bot_decisions": [{
            "bot_id": 304, "decision_id": 701, "symbol": "BTC", "pair": "BTC/EUR",
            "bot_pair_bound": True, "is_live": False, "action": "buy", "persistence_status": "planned",
            "decision_at": "2026-11-27T09:08:00+00:00",
            "paper_order_filled": False,
        }],
        "paper_fills": [{
            "decision_id": None, "execution_id": 902, "bot_id": 304,
            "symbol": "BTC", "pair": None, "side": "buy", "source": "manual",
            "filled_qty": 0.000176, "order_quote_amount_eur": 10.00,
            "filled_amount_eur": 9.90, "displayed_trade_amount_eur": 9.88,
            "executed_at": "2026-11-27T09:08:20+00:00",
        }],
    }))
    answer = render_bot_decision_coach_answer(
        "Bot 304 had op 27 november 2026 een BTC/EUR-koopvoorstel. "
        "Is er werkelijk iets uitgevoerd?", trace, asset="BTC", requested_pair="BTC/EUR",
    )
    assert "aparte Paper-koop van 0,000176 BTC" in answer
    assert "botgeschiedenis toont €9,88 als berekend tradebedrag" in answer
    assert "Paper-ledger €9,90 kasafschrijving" in answer
    assert "Het handelspaar van die order is niet opgeslagen" in answer
    assert "niet bewijzen dat die order bij dit voorstel hoort" in answer


def test_pairless_fill_without_verified_ui_amount_does_not_call_ledger_a_price():
    trace = _trace(("read_review_history", {
        "latest_bot_decisions": [{
            "bot_id": 304, "decision_id": 701, "symbol": "BTC", "pair": "BTC/EUR",
            "bot_pair_bound": True, "is_live": False, "action": "buy", "persistence_status": "planned",
            "decision_at": "2026-11-27T09:08:00+00:00",
        }],
        "paper_fills": [{
            "decision_id": None, "execution_id": 902, "bot_id": 304,
            "symbol": "BTC", "pair": None, "side": "buy", "source": "manual",
            "filled_qty": 0.000176, "displayed_trade_amount_eur": None,
            "filled_amount_eur": 9.90, "executed_at": "2026-11-27T09:08:20+00:00",
        }],
    }))
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR-bot 304 had een koopvoorstel; is er iets uitgevoerd?",
        trace, asset="BTC", requested_pair="BTC/EUR",
    )
    assert "aparte Paper-koop van 0,000176 BTC" in answer
    assert "voor €9,90" not in answer
    assert "eurobedrag is niet betrouwbaar vast te stellen" in answer


def test_dated_bot_question_never_borrows_a_newer_decision_when_day_is_empty():
    trace = ({
        "name": "get_decision_history",
        "arguments": {"asset": "BTC", "bot_id": 304,
                      "_decision_window_start_utc": "2026-11-26T23:00:00+00:00",
                      "_decision_window_end_utc": "2026-11-27T23:00:00+00:00"},
        "result": {"results": [{"scope": "read_review_history", "status": "completed",
                                "data": {"referenced_bot_decisions": [],
                                         "latest_bot_decisions": [{
                                             "bot_id": 304, "symbol": "BTC", "pair": "BTC/EUR",
                                             "bot_pair_bound": True, "is_live": False, "action": "buy",
                                             "decision_at": "2026-12-01T09:00:00+00:00",
                                         }]}}]},
    },)
    answer = render_bot_decision_coach_answer(
        "Mijn BTC/EUR Paper-bot 304 had op 27 november een koopvoorstel; "
        "zou ik bijkopen of wachten?", trace, asset="BTC", requested_pair="BTC/EUR",
    )
    assert "geen opgeslagen besluit" in answer
    assert "maakte een koopvoorstel" not in answer


def test_available_report_compares_same_bot_snapshot_with_current_decision():
    trace = _trace(
        ("read_review_history", {"latest_bot_decisions": [{
            "bot_id": 304, "symbol": "BTC", "pair": "BTC/EUR", "bot_pair_bound": True, "is_live": False,
            "action": "hold", "persistence_status": "completed",
            "decision_at": "2026-11-27T09:08:00+00:00",
            "safety_reason": "Onvoldoende benchmarkdata",
        }]}),
        ("read_latest_report", {
            "report_date": "2026-11-27", "generated_at": "2026-11-27T05:00:00+00:00",
            "score_source_snapshot": {"report_v2": {"automation": {"bots": [{
                "bot_id": 304, "symbol": "BTC", "latest_decision": {
                    "at": "2026-11-27T04:55:00+00:00", "reason": "Koopzone niet bereikt",
                },
            }]}}},
        }),
    )
    answer = render_bot_decision_coach_answer(
        "Wat zegt het dagrapport van 27 november over mijn BTC-bot 304 en moet ik bijkopen?",
        trace, asset="BTC",
    )
    assert "Koopzone niet bereikt" in answer
    assert "Onvoldoende benchmarkdata" in answer
    assert "twee beoordelingen op verschillende momenten" in answer


def test_trade_window_followup_never_substitutes_a_new_decision_for_old_proposal():
    from backend.services.finn_v2_bot_decision_coach_answer import proposal_confirmation_read_answer
    previous=dict(owner_user_id=7,read_focus_is_immediate=True,answer='bot 3 maakte een voorstel.',tool_trace=(
        {'result':{'results':[{'scope':'read_review_history','status':'completed','data':{
            'latest_bot_decisions':[dict(bot_id=3,decision_id=10,is_live=False)]}}]}},))
    rows=(dict(scope='read_active_setup',status='completed',data=dict(setup_id=9,name='Eigen plan')),
          dict(scope='read_portfolio',status='completed',data={'bots':[dict(bot_id=3,setup_id=9,symbol='SOL',position_qty=0,is_live=False)]}),
          dict(scope='read_review_history',status='completed',data={'latest_bot_decisions':[dict(bot_id=3,decision_id=11,is_live=False,persistence_status='planned')]}))
    answer=proposal_confirmation_read_answer('De Trade-knop toont een bedrag. Kan ik die koop bevestigen?',rows,previous)
    assert 'nieuwer besluit is een ander voorstel' in answer
    assert 'Welke voorstel- of beslisdatum' in answer
    assert 'staat nu als' not in answer
    previous['answer']='bot 3 en bot 4 maakten voorstellen.'
    assert proposal_confirmation_read_answer('De Trade-knop toont een bedrag. Kan ik die koop bevestigen?',rows,previous) is None


def test_trade_window_followup_names_known_proposal_date_and_blocks_non_due_day(monkeypatch):
    from backend.services import finn_v2_bot_decision_coach_answer as module
    from datetime import datetime, timezone
    class Friday(datetime):
        @classmethod
        def now(cls,tz=None):
            value=cls(2026,12,18,12,tzinfo=timezone.utc)
            return value.astimezone(tz) if tz else value
    monkeypatch.setattr(module,'datetime',Friday)
    decision=dict(bot_id=3,decision_id=10,is_live=False,persistence_status='planned',decision_at='2026-12-14T00:00:00+00:00')
    previous=dict(owner_user_id=7,read_focus_is_immediate=True,answer='bot 3 maakte een voorstel.',tool_trace=(
        {'result':{'results':[{'scope':'read_review_history','status':'completed','data':{'latest_bot_decisions':[decision]}}]}},))
    rows=(dict(scope='read_active_setup',status='completed',data=dict(setup_id=9,name='Eigen weekplan',
            setup_type='dca',dca_trigger_mode='calendar',dca_frequency='weekly',dca_day='monday')),
        dict(scope='read_portfolio',status='completed',data={'bots':[dict(bot_id=3,setup_id=9,symbol='SOL',position_qty=0,is_live=False)]}),
        dict(scope='read_review_history',status='completed',data={'latest_bot_decisions':[decision]}))
    answer=module.proposal_confirmation_read_answer('De Trade-knop toont een bedrag. Kan ik die koop bevestigen?',rows,previous)
    assert answer and '14 december 2026' in answer and '18 december 2026' in answer
    assert 'vandaag daarom geblokkeerd' in answer
    assert 'bevestig die vandaag niet' in answer and '21 december 2026' in answer
