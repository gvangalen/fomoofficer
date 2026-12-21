"""A dated typed quote and a historical trade price use their own sources."""

from datetime import datetime, timedelta, timezone

import pytest

from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier


QUESTION = "Beoordeel mijn AAPL-setup, score, bot, rapport, koers en Paper-kas. Wijzig niets."
READBACK = "- Koers: 349,34 USD, bronmoment 2026-11-19 21:29:00 CET."
OBSERVED = "2026-11-19T20:29:00+00:00"


def _market_row():
    return {"scope": "read_market_snapshot", "status": "completed", "data": {
        "symbol": "AAPL", "price": 349.34, "quote_currency": "USD",
        "source_observed_at_utc": OBSERVED,
    }}


def test_typed_dated_readback_uses_explicit_observation_not_read_clock():
    row = _market_row()
    assert FinnResponsesAnswerVerifier._usd_price_fields_supported(
        READBACK, (row,), user_message=QUESTION)
    row["as_of"] = "2026-11-19T20:29:00+00:00"
    row["data"]["as_of"] = row["as_of"]
    assert FinnResponsesAnswerVerifier._usd_price_fields_supported(
        READBACK, (row,), user_message=QUESTION)


@pytest.mark.parametrize("change", [
    ("data", "source_observed_at_utc", None),
    ("data", "price", 10),
    ("data", "quote_currency", "EUR"),
    ("data", "symbol", "BTC"),
    ("outer", "source", "other_source"),
    ("outer", "availability", "unavailable"),
    ("outer", "as_of", "2026-11-19T18:29:00+00:00"),
])
def test_dated_readback_rejects_missing_or_conflicting_quote_proof(change):
    row = _market_row()
    target, key, value = change
    (row["data"] if target == "data" else row)[key] = value
    assert not FinnResponsesAnswerVerifier._usd_price_fields_supported(
        READBACK, (row,), user_message=QUESTION)


def test_dated_readback_rejects_future_observation():
    row = _market_row()
    row["data"]["source_observed_at_utc"] = (
        datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert not FinnResponsesAnswerVerifier._usd_price_fields_supported(
        READBACK, (row,), user_message=QUESTION)


def test_free_current_quote_does_not_inherit_dated_readback_exception():
    row = _market_row()
    assert not FinnResponsesAnswerVerifier._usd_price_fields_supported(
        "De actuele AAPL/USD-koers is $349,34.", (row,), user_message=QUESTION)
