from types import SimpleNamespace

from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
from backend.services.finn_v2_guided_read_scope import (
    known_read_facts, narrowed_read_question, qualify_current_score_wording,
)
from backend.services.finn_v2_run_service import (
    _guided_read_recovery, _responses_clarification_original_message,
    _responses_verification_message,
)


QUESTION = "Wat zegt mijn BTC/EUR-plan en het laatste botbesluit voor mijn Paper-positie? Lees alleen."


def _prepared(*, reads, kind="free_text", tools=("read_active_setup", "read_review_history"),
              locale="nl"):
    return SimpleNamespace(locale=locale, response=SimpleNamespace(
        answer_kind=kind,
        text="Koop nu BTC: dit is zeker goed.",
        turn_contract={"coach_evidence_plan": {"read_tools": tools}},
        tool_trace=({"result": {"results": reads}},),
    ))


def _rejected(reason="coach_source_incomplete"):
    return FinnResponsesVerifiedAnswer(
        "unavailable", "Ik kan de bronnen niet eenduidig verifiëren.", reason, (),
    )


def test_incomplete_coach_read_asks_one_source_choice_and_keeps_original_question():
    prepared = _prepared(reads=[
        {"scope": "read_active_setup", "status": "completed",
         "data": {"pair": "BTC/EUR", "setup_id": 12}},
        {"scope": "read_review_history", "status": "completed",
         "data": {"latest_bot_decisions": [{"bot_id": 304, "action": "hold"}]}},
    ])

    recovered = _guided_read_recovery(
        message=QUESTION, prepared=prepared, answer=_rejected(),
    )

    assert recovered.status == "clarification_required"
    assert recovered.reason == "coach_read_scope_choice"
    assert recovered.text.count("?") == 1
    assert "je opgeslagen setup" in recovered.text
    assert "het botbesluit" in recovered.text
    assert "Koop nu" not in recovered.text
    assert recovered.clarification["original_message"] == QUESTION


def test_one_completed_source_offers_narrow_answer_but_no_read_stays_unavailable():
    read = {"scope": "read_active_setup", "status": "completed",
            "data": {"pair": "BTC/EUR", "setup_id": 12}}
    recovered = _guided_read_recovery(
        message=QUESTION, prepared=_prepared(reads=[read]), answer=_rejected(),
    )
    assert recovered.status == "clarification_required"
    assert "alleen je opgeslagen setup" in recovered.text
    no_source = _guided_read_recovery(
        message=QUESTION, prepared=_prepared(reads=[
            {"scope": "read_active_setup", "status": "unavailable"},
        ]), answer=_rejected(),
    )
    assert no_source.status == "unavailable"


def test_recovery_never_recasts_safety_or_action_failure_as_clarification():
    prepared = _prepared(reads=[
        {"scope": "read_active_setup", "status": "completed", "data": {"setup_id": 12}},
    ])
    assert _guided_read_recovery(
        message=QUESTION, prepared=prepared,
        answer=_rejected("user_condition_bypass_blocked"),
    ).status == "unavailable"
    prepared.response.answer_kind = "manual_trade_action"
    assert _guided_read_recovery(
        message=QUESTION, prepared=prepared, answer=_rejected(),
    ).status == "unavailable"


def test_source_conflict_stays_rejected_and_english_choice_uses_english():
    reads = [
        {"scope": "read_active_setup", "status": "completed",
         "data": {"pair": "BTC/EUR", "setup_id": 12}},
        {"scope": "read_review_history", "status": "completed",
         "data": {"latest_bot_decisions": [{"bot_id": 304, "action": "hold"}]}},
    ]
    prepared = _prepared(reads=reads, locale="en")
    rejected = _guided_read_recovery(
        message=QUESTION, prepared=prepared,
        answer=_rejected("source_moment_conflicts_with_source"),
    )
    assert rejected.status == "unavailable"
    recovered = _guided_read_recovery(
        message=QUESTION, prepared=prepared, answer=_rejected(),
    )
    assert recovered.status == "clarification_required"
    assert recovered.text.startswith("I read")
    assert recovered.clarification["choices"] == ["your saved setup", "the bot decision"]


def test_scope_choice_keeps_original_request_and_only_safe_identifiers_on_resume():
    original = "Wat zeggen mijn SOL/EUR-plan en bot #812? Lees alleen."
    assert _responses_clarification_original_message(
        reason="coach_read_scope_choice",
        clarification={"original_message": original}, run_message="het botbesluit",
    ) == original
    narrowed = narrowed_read_question(original, "read_review_history", "nl")
    assert narrowed == "Wat zegt het laatste besluit van bot #812 voor SOL/EUR? Lees alleen."
    assert narrowed_read_question(
        "Vergelijk BTC/EUR met BTC/USDT en bot #1", "read_review_history", "nl",
    ) is None
    assert narrowed_read_question(
        "Wat staat in mijn Live SOL/EUR-portefeuille?", "read_portfolio", "nl",
    ) == "Wat staat in mijn Live-portefeuille voor SOL/EUR? Lees alleen."
    assert narrowed_read_question(
        "Wat staat in mijn Live en Paper SOL/EUR-portefeuille?", "read_portfolio", "nl",
    ) is None
    assert narrowed_read_question(
        "Wat deed bot #812 op 7 december 2026 voor SOL/EUR?", "read_review_history", "nl",
    ) is None
    assert narrowed_read_question(
        "Niet BTC/EUR: wat zegt het botbesluit over mijn positie?",
        "read_review_history", "nl",
    ) is None
    for rejected_pair in (
        "Vermijd BTC/EUR; wat zegt het botbesluit?",
        "Behalve BTC/EUR, wat zegt het botbesluit?",
        "BTC/EUR bedoel ik niet; wat zegt het botbesluit?",
        "Avoid BTC/EUR; what was the latest bot decision?",
        "Except BTC/EUR, what was the latest bot decision?",
    ):
        assert narrowed_read_question(rejected_pair, "read_review_history", "nl") is None


def test_second_turn_verification_uses_narrow_read_or_new_question_only():
    pending = {
        "reason": "coach_read_scope_choice",
        "original_message": "Wat zeggen mijn BTC/EUR-setup en het laatste besluit van bot #304? Lees alleen.",
        "choices": ["je opgeslagen setup", "het botbesluit"],
    }
    narrowed = _responses_verification_message(
        pending_clarification=pending, message="het botbesluit", locale="nl",
    )
    assert narrowed == "Wat zegt het laatste besluit van bot #304 voor BTC/EUR? Lees alleen."
    assert "setup" not in narrowed
    new_question = _responses_verification_message(
        pending_clarification=pending, message="Wat is de actuele SOL/EUR-koers?", locale="nl",
    )
    assert new_question == "Wat is de actuele SOL/EUR-koers?"


def test_partial_read_names_verified_pair_score_and_unbound_bot_without_buy_claim():
    question = ("Wat weet je van mijn BTC/USDT-plan, score en het laatste "
                "besluit van bot 129? Lees alleen.")
    evidence = (
        {"scope": "read_active_setup", "status": "completed",
         "data": {"pair": "BTC/USDT", "name": "Rustige BTC-opbouw"}},
        {"scope": "read_asset_scores", "status": "completed",
         "data": {"pair": "BTC/USDT", "source_status": "available", "benchmark_score": 36.7,
                  "oldest_indicator_source_observed_at": "2026-12-16T00:00:00+00:00"}},
        {"scope": "read_review_history", "status": "completed",
         "data": {"latest_bot_decisions": [
             {"bot_id": 129, "pair": None, "action": "hold",
              "decision_at": "2026-12-17T19:00:00+00:00"},
         ]}},
        {"scope": "read_portfolio", "status": "completed",
         "data": {"bots": [{"bot_id": 129, "is_live": False,
                            "symbol": "BTC", "position_qty": 0.125}]}},
    )
    facts = known_read_facts(question, evidence, "nl", "Europe/Amsterdam")
    assert "Rustige BTC-opbouw" in facts[0]
    assert "36.7/100" in facts[1]
    assert "2026-12-16 01:00:00 CET" in facts[1]
    assert "bot 129" in facts[2].lower()
    assert "BTC/USDT" not in facts[2]
    assert "zonder bevestigd handelspaar" in facts[2]
    assert "Paper-positie van bot 129: 0,125 BTC" in facts[3]
    assert "koop" not in " ".join(facts).lower()
    other_pair = ({"scope": "read_review_history", "status": "completed",
                   "data": {"latest_bot_decisions": [{"bot_id": 129, "pair": "BTC/EUR",
                       "bot_pair_bound": True, "is_live": False, "action": "hold"}]}},)
    assert "voor BTC/EUR" in known_read_facts(question, other_pair, "nl")[0]


def test_current_score_wording_is_qualified_by_oldest_indicator_source():
    answer = "Voor BTC/USDT is de actuele geverifieerde benchmarkscore 36,7/100."
    evidence = ({"scope": "read_asset_scores", "status": "completed",
                 "data": {"source_status": "available", "pair": "BTC/USDT",
                          "benchmark_score": 36.7,
                          "oldest_indicator_source_observed_at": "2026-12-16T00:00:00+00:00"}},)
    revised = qualify_current_score_wording(answer, evidence, "Europe/Amsterdam")
    assert "laatst beschikbare benchmarkscore" in revised
    assert "2026-12-16 01:00:00 CET" in revised
    assert qualify_current_score_wording(answer, (), "Europe/Amsterdam") == answer
    assert qualify_current_score_wording(
        "Voor AAPL/USD is de actuele geverifieerde benchmarkscore 36,7/100.",
        evidence, "Europe/Amsterdam",
    ).endswith("36,7/100.")
    assert qualify_current_score_wording(
        "BTC/USDT is 40/100 en BTC/EUR heeft de actuele geverifieerde benchmarkscore 36,7/100.",
        evidence, "Europe/Amsterdam",
    ).endswith("36,7/100.")
