from types import SimpleNamespace

from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
from backend.services.finn_v2_guided_read_scope import (
    known_read_facts, narrowed_read_question, qualify_current_score_wording,
    render_guided_score_read,
)
from backend.services.finn_v2_run_service import (
    _guided_read_recovery, _responses_clarification_original_message,
    _responses_verification_message, _exact_guided_read_choice,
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


def test_missing_plan_check_gives_verified_partial_and_question_instead_of_dead_end():
    question = "Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen."
    prepared = _prepared(reads=[
        {"scope": "read_active_setup", "status": "completed", "data": {
            "setup_id": 12, "pair": "BTC/USDT", "name": "Rustig USDT-plan"}},
    ], tools=("read_active_setup", "read_asset_scores", "read_review_history"))
    rejected = FinnResponsesVerifiedAnswer("unavailable", "Ik heb je vraag nog niet volledig beantwoord.",
        "turn_contract_mismatch", (), rejection_details={"gap": "coach_plan_check_missing"})
    recovered = _guided_read_recovery(message=question, prepared=prepared, answer=rejected)
    assert recovered.status == "clarification_required"
    assert "Rustig USDT-plan" in recovered.text and "BTC/USDT" in recovered.text
    assert recovered.text.endswith("?")
    for gap in ("paper_cash_total_conflict", "bot_subject_conflicts_with_source", "unknown"):
        unsafe = FinnResponsesVerifiedAnswer("unavailable", "Rejected", "turn_contract_mismatch", (),
                                            rejection_details={"gap": gap})
        assert _guided_read_recovery(message=question, prepared=prepared, answer=unsafe).status == "unavailable"


def test_source_conflict_discards_claim_and_offers_only_verified_english_read_choices():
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
    assert rejected.status == "clarification_required"
    assert rejected.text.startswith("I read")
    assert prepared.response.text not in rejected.text
    assert "Koop nu" not in rejected.text
    assert rejected.clarification["choices"] == ["your saved setup", "the bot decision"]
    assert rejected.clarification["original_message"] == QUESTION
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


def test_exact_score_choice_bypasses_model_relevance_but_new_request_does_not():
    pending = {
        "reason": "coach_read_scope_choice",
        "original_message": "Wat zegt mijn BTC/USDT-plan en actuele score? Lees alleen.",
        "choices": ["de score", "je opgeslagen setup"],
    }
    assert _exact_guided_read_choice(pending, "de score", "nl")
    assert not _exact_guided_read_choice(
        pending, "Wat is de BTC/EUR-score?", "nl",
    )
    assert not _exact_guided_read_choice(
        {**pending, "choices": ["je opgeslagen setup"]}, "de score", "nl",
    )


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
    assert any("voor BTC/EUR" in fact for fact in known_read_facts(question, other_pair, "nl"))


def test_missing_score_is_named_and_other_paper_bots_are_not_hidden_by_bot_zero():
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor

    question = ("Wat weet je uit mijn BTC/USDT-plan, score, Paper-positie "
                "en laatste besluit van bot 129? Als gegevens ontbreken, lees alleen.")
    original = {"results": [{"scope": "read_portfolio", "status": "completed",
                "data": {"environment": "paper", "bots": [
                    {"bot_id": 129, "is_live": False, "symbol": "BTC",
                     "position_qty": 0, "position_value_eur": 0,
                     "valuation_available": True, "valuation_status": "available"},
                    {"bot_id": 304, "is_live": False, "symbol": "BTC",
                     "position_qty": 0.0001, "position_value_eur": 7.41,
                     "valuation_available": True, "valuation_status": "available"},
                    {"bot_id": 77, "is_live": True, "symbol": "BTC",
                     "position_qty": 2, "position_value_eur": 100000,
                     "valuation_available": True, "valuation_status": "available"},
                ]}}]}
    focused = FinnResponsesFrontDoor._focus_portfolio_on_open_bot(original, 129)
    data = focused["results"][0]["data"]
    assert [row["bot_id"] for row in data["bots"]] == [129]
    assert data["paper_asset_positions"] == [{"asset": "BTC", "position_qty": 0.0001,
                                              "position_value_eur": 7.41, "bot_count": 2}]
    evidence = ({"scope": "read_active_setup", "status": "completed",
                 "data": {"pair": "BTC/USDT", "name": "Rustige BTC-opbouw"}},
                {"scope": "read_asset_scores", "status": "completed",
                 "data": {"pair": "BTC/USDT", "source_status": "missing_indicator"}},
                focused["results"][0])
    facts = known_read_facts(question, evidence, "nl")
    assert any("geverifieerde score" in fact and "ontbreekt" in fact for fact in facts)
    assert any("bot 129: 0 BTC" in fact for fact in facts)
    assert any("Alle Paper-bots samen" in fact and "€7,41" in fact for fact in facts)


def test_incomplete_paper_asset_valuation_is_not_summed_as_complete():
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor

    original = {"results": [{"scope": "read_portfolio", "status": "completed",
                "data": {"bots": [
                    {"bot_id": 1, "is_live": False, "symbol": "BTC",
                     "position_qty": 0, "position_value_eur": 0,
                     "valuation_available": True, "valuation_status": "available"},
                    {"bot_id": 2, "is_live": False, "symbol": "BTC",
                     "position_qty": 0.2, "position_value_eur": None,
                     "valuation_status": "missing_price"},
                ]}}]}
    data = FinnResponsesFrontDoor._focus_portfolio_on_open_bot(original, 1)["results"][0]["data"]
    assert data["paper_asset_positions"] == []


def test_missing_score_choice_checks_score_instead_of_repeating_known_strategy():
    question = ("Wat weet je uit mijn opgeslagen BTC/USDT-plan, actuele score, "
                "Paper-positie en laatste besluit van bot 129? "
                "Als gegevens ontbreken, noem wat je wel weet en vraag gericht. Lees alleen.")
    recovered = _guided_read_recovery(
        message=question,
        prepared=_prepared(reads=[
            {"scope": "read_active_setup", "status": "completed",
             "data": {"pair": "BTC/USDT", "name": "Rustige BTC-opbouw"}},
            {"scope": "read_linked_strategy", "status": "completed",
             "data": {"pair": "BTC/USDT", "strategy_id": 2}},
            {"scope": "read_asset_scores", "status": "unavailable"},
        ], tools=("read_active_setup", "read_linked_strategy", "read_asset_scores")),
        answer=_rejected(),
    )
    assert recovered.status == "clarification_required"
    assert "geverifieerde score" in recovered.text
    assert "ontbreekt" in recovered.text
    assert recovered.clarification["choices"] == ["de score", "je opgeslagen setup"]
    assert "de score opnieuw controleer" in recovered.text


def test_full_portfolio_read_without_open_bot_filter_keeps_other_paper_btc():
    question = ("Wat weet je uit mijn opgeslagen BTC/USDT-plan, actuele score, "
                "Paper-positie en laatste besluit van bot 129? Lees alleen.")
    portfolio = {"scope": "read_portfolio", "status": "completed",
                 "data": {"environment": "paper", "bots": [
                     {"bot_id": 129, "is_live": False, "symbol": "BTC",
                      "position_qty": 0, "position_value_eur": 0,
                      "valuation_available": True, "valuation_status": "available"},
                     {"bot_id": 304, "is_live": False, "symbol": "BTC",
                      "position_qty": 0.0001, "position_value_eur": 7.37,
                      "valuation_available": True, "valuation_status": "available"},
                 ]}}
    facts = known_read_facts(question, (portfolio,), "nl")
    assert any("Paper-positie van bot 129: 0 BTC" in fact for fact in facts)
    assert any("Alle Paper-bots samen" in fact and "€7,37" in fact for fact in facts)


def test_paper_asset_value_is_displayed_as_euros_not_raw_float():
    question = "Wat is mijn BTC/USDT Paper-positie?"
    portfolio = {"scope": "read_portfolio", "status": "completed",
                 "data": {"environment": "paper", "bots": [
                     {"bot_id": 304, "is_live": False, "symbol": "BTC",
                      "position_qty": 0.00017557,
                      "position_value_eur": 7.462736283200001,
                      "valuation_available": True, "valuation_status": "available"},
                 ]}}
    facts = known_read_facts(question, (portfolio,), "nl")
    assert any("€7,46" in fact for fact in facts)
    assert all("7,462736283200001" not in fact for fact in facts)


def test_current_score_question_prioritizes_score_reread_even_if_old_score_exists():
    question = ("Wat weet je uit mijn opgeslagen BTC/USDT-plan, actuele score, "
                "Paper-positie en laatste besluit van bot 129? Als gegevens ontbreken, "
                "noem wat je wel weet en vraag gericht. Lees alleen.")
    recovered = _guided_read_recovery(
        message=question,
        prepared=_prepared(reads=[
            {"scope": "read_active_setup", "status": "completed",
             "data": {"pair": "BTC/USDT", "name": "Rustige BTC-opbouw"}},
            {"scope": "read_linked_strategy", "status": "completed",
             "data": {"pair": "BTC/USDT", "strategy_id": 2}},
            {"scope": "read_asset_scores", "status": "completed",
             "data": {"pair": "BTC/USDT", "symbol": "BTC",
                      "quote_currency": "USDT", "market_id": 10, "source_status": "available",
                      "benchmark_score": 36.7,
                      "oldest_indicator_source_observed_at": "2026-12-16T00:00:00+00:00"}},
        ], tools=("read_active_setup", "read_linked_strategy", "read_asset_scores")),
        answer=_rejected(),
    )
    assert recovered.clarification["choices"] == ["de score", "je opgeslagen setup"]
    assert "laatst gelezen score" in recovered.text.lower()


def test_full_read_recovery_answers_account_position_and_refreshes_score_choice():
    question = ("Wat weet je uit mijn opgeslagen BTC/USDT-plan, actuele score, "
                "Paper-positie en laatste besluit van bot 129? Als een bron ontbreekt, "
                "noem wat je wel weet en vraag gericht wat je daarna moet controleren. Lees alleen.")
    reads = [
        {"scope": "read_active_setup", "status": "completed",
         "data": {"pair": "BTC/USDT", "name": "Rustige BTC-opbouw"}},
        {"scope": "read_linked_strategy", "status": "completed",
         "data": {"pair": "BTC/USDT", "strategy_id": 2}},
        {"scope": "read_asset_scores", "status": "completed",
         "data": {"pair": "BTC/USDT", "source_status": "available", "benchmark_score": 36.7,
                  "oldest_indicator_source_observed_at": "2026-12-16T00:00:00+00:00"}},
        {"scope": "read_review_history", "status": "completed",
         "data": {"latest_bot_decisions": [{"bot_id": 129, "action": "hold"}]}},
        {"scope": "read_portfolio", "status": "completed",
         "data": {"environment": "paper", "bots": [
             {"bot_id": 129, "is_live": False, "symbol": "BTC",
              "position_qty": 0, "position_value_eur": 0, "valuation_available": True, "valuation_status": "available"},
             {"bot_id": 304, "is_live": False, "symbol": "BTC",
              "position_qty": 0.0001, "position_value_eur": 7.37,
              "valuation_available": True, "valuation_status": "available"},
         ]}},
    ]
    prepared = _prepared(reads=reads, tools=tuple(item["scope"] for item in reads))
    recovered = _guided_read_recovery(message=question, prepared=prepared,
                                      answer=_rejected())
    assert recovered.status == "clarification_required"
    assert "Paper-positie van bot 129: 0 BTC" in recovered.text
    assert "Alle Paper-bots samen" in recovered.text and "€7,37" in recovered.text
    assert recovered.clarification["choices"][0] == "de score"


def test_conflicting_verified_score_reads_are_not_called_missing():
    question = "Wat is mijn BTC/USDT-score en plan? Lees alleen."
    evidence = tuple({"scope": "read_asset_scores", "status": "completed",
                      "data": {"pair": "BTC/USDT", "source_status": "available",
                               "benchmark_score": score}}
                     for score in (36.7, 42.1))
    facts = known_read_facts(question, evidence, "nl")
    assert facts == ["De gelezen scores voor BTC/USDT spreken elkaar tegen; "
                     "ik kies geen score zonder nieuwe controle."]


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


def test_selected_score_read_uses_verified_pair_and_oldest_source_moment():
    trace = ({"result": {"results": [{
        "scope": "read_asset_scores", "status": "completed",
        "data": {"pair": "BTC/USDT", "source_status": "available",
                 "benchmark_score": 36.7,
                 "oldest_indicator_source_observed_at": "2026-12-16T00:00:00+00:00"},
    }]}},)
    answer = render_guided_score_read(
        "Wat zegt de laatst beschikbare score voor BTC/USDT? Lees alleen.",
        trace, "nl", "Europe/Amsterdam",
    )
    assert answer == ("Voor BTC/USDT is de laatst beschikbare benchmarkscore 36,7/100. "
                      "De oudste indicatorbron voor die score is van 2026-12-16 01:00:00 CET.")
    assert "geen verifieerbare score voor BTC/EUR" in render_guided_score_read(
        "Wat zegt de score voor BTC/EUR?", trace, "nl", "Europe/Amsterdam",
    )
    assert render_guided_score_read(
        "Vergelijk BTC/EUR met BTC/USDT", trace, "nl", "Europe/Amsterdam",
    ) is None
    conflicting = (trace[0], {"result": {"results": [{
        "scope": "read_asset_scores", "status": "completed",
        "data": {"pair": "BTC/USDT", "source_status": "available",
                 "benchmark_score": 42.1,
                 "oldest_indicator_source_observed_at": "2026-12-16T00:00:00+00:00"},
    }]}})
    assert "spreken elkaar tegen" in render_guided_score_read(
        "Wat zegt de score voor BTC/USDT?", conflicting, "nl", "Europe/Amsterdam",
    )
    assert "geen verifieerbare score" in render_guided_score_read(
        "Wat zegt de score voor BTC/USDT?", (), "nl", "Europe/Amsterdam",
    )
    calculated_only = ({"result": {"results": [{
        "scope": "read_asset_scores", "status": "completed",
        "as_of": "2026-12-17T10:00:00+00:00",
        "data": {"pair": "BTC/USDT", "source_status": "available",
                 "benchmark_score": 36.7},
    }]}},)
    answer_without_indicator_time = render_guided_score_read(
        "Wat zegt de score voor BTC/USDT?", calculated_only, "nl", "Europe/Amsterdam",
    )
    assert "bronmoment van de indicatoren is niet bekend" in answer_without_indicator_time
    assert "2026-12-17" not in answer_without_indicator_time
