"""A dated quote is rendered as one complete source-bound answer."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.tests.test_finn_v2_historical_week_runtime import (
    QUESTION as HISTORICAL_QUESTION, _prepared as historical_prepared,
)


QUESTION = "Wat is de AAPL-koers en het bronmoment? Lees alleen."
OBSERVED = "2026-11-19T20:29:00+00:00"
CORRECT = "- Koers: 349,34 USD, bronmoment 2026-11-19 21:29:00 CET."


def _market_row():
    return {"scope": "read_market_snapshot", "status": "completed", "data": {
        "symbol": "AAPL", "price": 349.34, "quote_currency": "USD",
        "source_observed_at_utc": OBSERVED,
    }}


def _answer(raw, rows=None, question=QUESTION, contract=None):
    trace = ({"name": "get_market_snapshot", "result": {
        "results": deepcopy([_market_row()] if rows is None else rows)}},)
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=raw, tool_trace=trace, uses_previous_response=False,
                                 turn_contract=contract if contract is not None else {"targets": []}))
    return _minimal_read_answer(message=question, prepared=prepared,
                                user_time_zone="Europe/Amsterdam")


@pytest.mark.parametrize("raw", [
    "- Koers: 349,34 USD, bronmoment 2026-11-18 21:29:00 CET.",
    "- Koers: 349,34 USD, bronmoment 2026-11-19 20:29:00 CET.",
    "- Koers: 349,34 USD, bronmoment 2026-11-19 21:29:00 UTC.",
    CORRECT,
    CORRECT + " De Paper-bot kocht ook.",
    CORRECT + " De Paper-bot plaatste een kooporder.",
    CORRECT + " De Paper-bot voerde de aankoop uit.",
    CORRECT + " Bot 999 heeft dezelfde koers.",
    CORRECT + " De laatste score is 99.",
])
def test_complete_quote_moment_uses_only_exact_freshly_rendered_source(raw):
    answer = _answer(raw)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "349,34 USD, bronmoment 2026-11-19 21:29:00 CET" in answer.text
    assert answer.text != raw
    assert not any(term in answer.text for term in ("kocht ook", "kooporder", "aankoop uit",
                                                    "Bot 999", "score is 99"))


def test_complete_quote_moment_does_not_trust_free_model_even_with_full_market_metadata():
    row = _market_row()
    row.update(source="market_data", availability="stale", freshness="stale", as_of=OBSERVED)
    row["data"]["as_of"] = OBSERVED
    answer = _answer(CORRECT + " De Paper-bot kocht ook.", [row])
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "kocht" not in answer.text
    assert "21:29:00 CET" in answer.text


@pytest.mark.parametrize("change", [
    ("data", "source_observed_at_utc", None),
    ("data", "price", None),
    ("data", "quote_currency", "EUR"),
    ("data", "symbol", "BTC"),
    ("outer", "source", "other_source"),
    ("outer", "availability", "unavailable"),
    ("outer", "as_of", "2026-11-19T18:29:00+00:00"),
])
def test_missing_or_conflicting_quote_proof_cannot_complete_free_line(change):
    row = _market_row()
    target, key, value = change
    (row["data"] if target == "data" else row)[key] = value
    answer = _answer(CORRECT, [row])
    assert answer.status != "completed", (answer.reason, answer.text)


def test_future_observation_cannot_be_rendered_as_a_past_source():
    row = _market_row()
    row["data"]["source_observed_at_utc"] = (
        datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert _answer(CORRECT, [row]).status != "completed"


def test_observation_in_an_unrelated_tool_scope_is_not_market_evidence():
    row = _market_row()
    row["scope"] = "read_active_setup"
    answer = _answer(CORRECT, [row])
    assert answer.status == "clarification_required"
    assert answer.reason == "dated_quote_source_required"


def test_market_adapter_asof_alias_can_supply_a_dated_quote_without_read_clock():
    row = _market_row()
    del row["data"]["source_observed_at_utc"]
    row.update(source="market_data", availability="stale", freshness="stale", as_of=OBSERVED)
    row["data"]["as_of"] = OBSERVED
    answer = _answer("De AAPL-koers is 999 USD om 18:00 CET.", [row])
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "349,34 USD, bronmoment 2026-11-19 21:29:00 CET" in answer.text
    assert "999" not in answer.text


def _broad_answer(market_row):
    question = "Beoordeel mijn AAPL-setup, score, bot, rapport, koers en Paper-kas. Wijzig niets."
    rows = [
        {"scope": "read_active_setup", "status": "completed", "data": {
            "symbol": "AAPL", "name": "AAPL setup", "min_benchmark_score": 61,
            "max_benchmark_score": 75}},
        {"scope": "read_review_history", "status": "completed", "data": {
            "latest_bot_decisions": [{"symbol": "AAPL", "action": "hold",
                "decision_at": "2026-11-19T20:30:00+00:00",
                "safety_reason": "Reguliere sessie gesloten"}]}},
        market_row,
    ]
    return _answer("De actuele AAPL-koers is $349,34 van 19 november 2026 om 18:00 CET.",
                   rows, question, {"coach_evidence_plan": {"topics": (
                       "setup", "score", "bot", "report", "quote", "portfolio")}})


@pytest.mark.parametrize("change", [
    ("outer", "source", "other"),
    ("outer", "availability", "unavailable"),
    ("outer", "status", "unavailable"),
    ("outer", "scope", "read_active_setup"),
    ("outer", "as_of", "2026-11-19T18:29:00+00:00"),
    ("data", "quote_currency", "EUR"),
])
def test_broad_coach_cannot_publish_quote_from_inadmissible_market_row(change):
    row = _market_row()
    target, key, value = change
    (row["data"] if target == "data" else row)[key] = value
    answer = _broad_answer(row)
    assert "- Koers: 349,34 USD" not in answer.text


def test_broad_coach_uses_explicit_legacy_utc_observation_but_not_future():
    normal = _broad_answer(_market_row())
    assert normal.status == "completed", (normal.reason, normal.text)
    assert "- Koers: 349,34 USD, bronmoment 2026-11-19 21:29:00 CET" in normal.text
    future = _market_row()
    future_clock = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    future.update(source="market_data", availability="available", freshness="fresh",
                  as_of=future_clock)
    future["data"].update(source_observed_at_utc=future_clock, as_of=future_clock)
    rejected = _broad_answer(future)
    assert rejected.status != "completed"
    assert "- Koers: 349,34 USD" not in rejected.text


def test_current_quote_keeps_fresh_policy_while_dated_stale_quote_is_attributed():
    observed_now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    row = _market_row()
    row.update(source="market_data", availability="available", freshness="fresh",
               as_of=observed_now)
    row["data"].update(source_observed_at_utc=observed_now, as_of=observed_now,
                       pair="AAPL/USD")
    question = "Wat is de AAPL/USD-koers? Lees alleen."
    current = _answer("De AAPL/USD-koers is $349,34.", [row], question)
    assert current.status == "completed", (current.reason, current.text)
    row["availability"] = row["freshness"] = "stale"
    stale_current = _answer("De AAPL/USD-koers is $349,34.", [row], question)
    assert stale_current.status != "completed"
    dated_row = _market_row()
    dated_row.update(source="market_data", availability="stale", freshness="stale",
                     as_of=OBSERVED)
    dated_row["data"]["as_of"] = OBSERVED
    stale_dated = _answer(CORRECT, [dated_row])
    assert stale_dated.status == "completed", (stale_dated.reason, stale_dated.text)


@pytest.mark.parametrize("field", ["source_price_at", "execution_source_price_at",
                                    "paper_exit_decision_at", "week_generated_at"])
def test_typed_historical_dossier_never_prints_a_future_price_or_event_clock(field):
    prepared = historical_prepared(text="Onjuist modelantwoord.",
                                   trade_date="2026-11-12T15:00:30+00:00")
    history = prepared.response.tool_trace[0]["result"]["results"][0]["data"]
    trade = history["closed_trades"][0]
    trade["paper_exit_decision_at"] = "2026-11-12T15:00:30+00:00"
    trade["paper_exit_evidence"].update(
        source_price_currency="USD", source_price=358.60,
        source_price_at="2026-11-12T14:59:00+00:00",
        execution_source_price=320.25, execution_source_price_currency="EUR",
        execution_source_price_at="2026-11-12T14:59:00+00:00")
    future = "2099-01-01T00:00:00+00:00"
    if field == "week_generated_at":
        history["weekly_reflection"]["generated_at"] = future
    elif field == "paper_exit_decision_at":
        trade[field] = future
    else:
        trade["paper_exit_evidence"][field] = future
    answer = _minimal_read_answer(message=HISTORICAL_QUESTION, prepared=prepared,
                                  user_time_zone="Europe/Amsterdam")
    assert answer.status != "completed", (answer.reason, answer.text)
    assert "2099" not in answer.text


def test_free_current_quote_does_not_inherit_dated_source_exception():
    row = _market_row()
    assert not FinnResponsesAnswerVerifier._usd_price_fields_supported(
        "De actuele AAPL/USD-koers is $349,34.", (row,), user_message=QUESTION)


def test_real_history_evidence_is_not_a_request_to_assert_execution():
    row = _market_row()
    history = {"scope": "read_review_history", "status": "completed", "data": {
        "closed_trades": [{"review_id": 9, "symbol": "AAPL", "bot_id": 7953,
                           "exit_at": "2026-11-18T15:00:00+00:00"}]}}
    answer = _answer(CORRECT + " De Paper-bot kocht ook.", [row, history])
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "kocht" not in answer.text and "Paper-bot" not in answer.text
