"""A dated quote is rendered as one complete source-bound answer."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier


QUESTION = "Wat is de AAPL-koers en het bronmoment? Lees alleen."
OBSERVED = "2026-11-19T20:29:00+00:00"
CORRECT = "- Koers: 349,34 USD, bronmoment 2026-11-19 21:29:00 CET."


def _market_row():
    return {"scope": "read_market_snapshot", "status": "completed", "data": {
        "symbol": "AAPL", "price": 349.34, "quote_currency": "USD",
        "source_observed_at_utc": OBSERVED,
    }}


def _answer(raw, rows=None, question=QUESTION):
    trace = ({"name": "get_market_snapshot", "result": {
        "results": deepcopy([_market_row()] if rows is None else rows)}},)
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=raw, tool_trace=trace, uses_previous_response=False,
                                 turn_contract={"targets": []}))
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
