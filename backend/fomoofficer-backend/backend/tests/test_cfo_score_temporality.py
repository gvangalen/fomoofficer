"""A score report, its read, its quote, and its indicators have different clocks."""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_source_moment_claims import current_source_moments_supported


CHECKED = "2026-12-18T19:10:00+00:00"
OLDEST = "2026-12-17T00:00:00+00:00"  # 17 Dec 01:00 CET


def score_data(*, pair="BTC/USDT", oldest=OLDEST, status="available", components=None):
    asset, quote = pair.split("/")
    return {
        "symbol": asset, "pair": pair, "quote_currency": quote,
        "market_id": 21 if quote == "USDT" else 22,
        "as_of": "2026-12-18", "source_status": status,
        "benchmark_score": 41.7,
        "component_source_status": components or {
            "market_score": "fresh", "macro_score": "fresh", "technical_score": "fresh",
        },
        "oldest_indicator_source_observed_at": oldest,
    }


def score_evidence(*, pair="BTC/USDT", oldest=OLDEST, status="available", components=None):
    from backend.services.finn_v2_source_moment_claims import score_temporality

    data = score_data(pair=pair, oldest=oldest, status=status, components=components)
    return ({
        "scope": "read_asset_scores", "status": "completed", "asset": pair.split("/")[0],
        "as_of": data["as_of"], "checked_at": CHECKED, "freshness": "fresh",
        "data": data, "score_temporality": score_temporality(data, CHECKED),
    },)


def test_score_snapshot_keeps_report_read_and_oldest_indicator_clock_separate():
    from backend.services.finn_v2_source_moment_claims import score_temporality

    snapshot = score_temporality(score_data(), CHECKED)
    assert snapshot["kind"] == "last_available_snapshot"
    assert snapshot["report_date"] == "2026-12-18"
    assert snapshot["checked_at"] == CHECKED
    assert snapshot["oldest_indicator_source_observed_at"] == OLDEST
    assert snapshot["policy_status"] == "available"
    assert snapshot["checked_at"] != snapshot["oldest_indicator_source_observed_at"]


def test_score_snapshot_does_not_infer_fresh_sources_from_today_report_or_read():
    from backend.services.finn_v2_source_moment_claims import score_temporality

    data = score_data(components={
        "market_score": "fresh", "macro_score": "stale_source", "technical_score": "fresh",
    })
    assert score_temporality(data, CHECKED)["policy_status"] == "unavailable"
    data["component_source_status"].pop("macro_score")
    assert score_temporality(data, CHECKED)["policy_status"] != "available"
    data["source_status"] = "unavailable"
    data["component_source_status"]["macro_score"] = "fresh"
    assert score_temporality(data, CHECKED)["policy_status"] != "available"


def test_old_monthly_macro_source_can_remain_policy_available_without_becoming_new():
    from backend.services.finn_v2_source_moment_claims import score_temporality

    old_monthly_observation = "2026-10-10T00:00:00+00:00"
    snapshot = score_temporality(
        score_data(oldest=old_monthly_observation), CHECKED,
    )
    assert snapshot["policy_status"] == "available"
    assert snapshot["oldest_indicator_source_observed_at"] == old_monthly_observation
    assert snapshot["kind"] == "last_available_snapshot"


def test_explicit_oldest_must_match_minimum_scored_source_not_newer_clock():
    from backend.services.finn_v2_source_moment_claims import score_temporality

    data = score_data(oldest="2026-12-18T18:00:00+00:00")
    data["indicator_evidence"] = {
        "macro": {"monthly": {"score": 20, "source_observed_at": OLDEST}},
        "market": {"price": {"score": 60, "source_observed_at": "2026-12-18T18:00:00+00:00"}},
    }
    assert score_temporality(data, CHECKED)["source_clock_valid"] is False
    evidence = score_evidence(oldest="2026-12-18T18:00:00+00:00")
    evidence[0]["data"]["indicator_evidence"] = data["indicator_evidence"]
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported
    evidence[0]["score_temporality"] = score_temporality(evidence[0]["data"], CHECKED)
    assert not score_snapshot_claims_supported(
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 18 december 2026 om 19:00 CET.", evidence,
    )


@pytest.mark.parametrize("field", ["oldest_indicator_source_observed_at", "checked_at"])
def test_naive_timestamp_cannot_create_new_score_attestation(field):
    from backend.services.finn_v2_source_moment_claims import score_temporality

    data = score_data()
    checked_at = CHECKED
    if field == "checked_at":
        checked_at = "2026-12-18T19:10:00"
    else:
        data[field] = "2026-12-17T00:00:00"
    assert score_temporality(data, checked_at)["source_clock_valid"] is False


@pytest.mark.parametrize("misleading", [
    "De actuele scorecomponenten zijn als beschikbaar en vers gemeld op 18 december 2026.",
    "Dat is de huidige scoremeting voor BTC/USDT: 41,7/100.",
    "De benchmarkscore voor BTC/USDT is 41,7/100, vandaag gecontroleerd.",
])
def test_current_score_claim_without_oldest_source_is_not_supported(misleading):
    evidence = score_evidence()
    diagnostics = []
    assert not current_source_moments_supported(
        misleading, evidence, question="Wat zegt mijn BTC/USDT-setup?",
        diagnostics=diagnostics, user_time_zone="Europe/Amsterdam",
    )
    assert diagnostics


def test_last_available_score_with_actual_oldest_source_is_supported():
    evidence = score_evidence()
    truthful = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert current_source_moments_supported(
        truthful, evidence, question="Wat zegt mijn BTC/USDT-setup?",
        user_time_zone="Europe/Amsterdam",
    )


@pytest.mark.parametrize("oldest", [None, "2026-12-18T19:11:00+00:00"])
def test_missing_or_future_indicator_clock_cannot_support_numeric_current_claim(oldest):
    evidence = score_evidence(oldest=oldest)
    assert evidence[0]["score_temporality"]["source_clock_valid"] is False
    assert not current_source_moments_supported(
        "De huidige benchmarkscore voor BTC/USDT is 41,7/100.", evidence,
        question="Hoe staat mijn BTC/USDT-plan ervoor?",
    )


def test_instruction_to_check_current_score_does_not_assert_one_was_read():
    evidence = score_evidence()
    assert current_source_moments_supported(
        "Controleer eerst de actuele scorecomponenten en hun bronmoment voordat je een nieuw besluit neemt.",
        evidence, question="Wat moet ik nu controleren?",
    )


def test_missing_current_score_statement_is_not_a_positive_freshness_claim():
    assert current_source_moments_supported(
        "De actuele scorecomponenten zijn niet bewezen; controleer eerst hun bronmoment.",
        score_evidence(), question="Zijn mijn scorecomponenten actueel?",
    )


def test_current_score_assertion_with_question_tag_is_still_a_claim():
    answer = (
        "De actuele benchmarkscore voor BTC/USDT is 41,7/100, klopt dat? "
        "Oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert not current_source_moments_supported(
        answer, score_evidence(), question="Hoe staat mijn BTC/USDT-plan ervoor?",
    )


@pytest.mark.parametrize("status,components", [
    ("stale_sources", {"market_score": "fresh", "macro_score": "stale_source", "technical_score": "fresh"}),
    ("available", {"market_score": "fresh", "macro_score": "stale_source", "technical_score": "fresh"}),
])
def test_numeric_score_with_unavailable_policy_is_not_certified_by_right_clock(status, components):
    evidence = score_evidence(status=status, components=components)
    answer = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert evidence[0]["score_temporality"]["policy_status"] == "unavailable"
    assert not current_source_moments_supported(
        answer, evidence, question="Hoe staat mijn BTC/USDT-plan ervoor?",
    )


def test_score_source_clock_must_match_exact_pair_not_other_pair_or_quote():
    usdt = score_evidence()[0]
    eur = score_evidence(pair="BTC/EUR", oldest="2026-12-18T18:00:00+00:00")[0]
    evidence = (usdt, eur, {
        "scope": "read_market_snapshot", "status": "completed", "asset": "BTC",
        "data": {"symbol": "BTC", "pair": "BTC/USDT", "quote_currency": "USDT",
                 "source_observed_at": "2026-12-18T19:09:00+00:00"},
    })
    wrong_source = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 18 december 2026 om 19:00 CET."
    )
    assert not current_source_moments_supported(
        wrong_source, evidence, question="Mijn BTC/USDT-plan", user_time_zone="Europe/Amsterdam",
    )
    correct = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert current_source_moments_supported(
        correct, evidence, question="Mijn BTC/USDT-plan", user_time_zone="Europe/Amsterdam",
    )


def test_second_pair_named_as_context_does_not_require_its_score_source_clock():
    usdt = score_evidence()[0]
    eur = score_evidence(pair="BTC/EUR", oldest="2026-12-18T18:00:00+00:00")[0]
    answer = (
        "De BTC/EUR-setup is een ander plan. Laatst beschikbare benchmarkscore voor "
        "BTC/USDT: 41,7/100; oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert current_source_moments_supported(
        answer, (usdt, eur), question="Vergelijk mijn BTC/USDT-plan met BTC/EUR.",
        user_time_zone="Europe/Amsterdam",
    )


def test_source_clock_for_one_pair_cannot_certify_other_pair_claim_in_same_answer():
    usdt = score_evidence()[0]
    eur = score_evidence(pair="BTC/EUR", oldest="2026-12-18T18:00:00+00:00")[0]
    answer = (
        "BTC/EUR: oudste indicatorbron 18 december 2026 om 19:00 CET. "
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 18 december 2026 om 19:00 CET."
    )
    assert not current_source_moments_supported(
        answer, (usdt, eur), question="Wat zegt mijn BTC/USDT-plan?",
        user_time_zone="Europe/Amsterdam",
    )


def test_score_read_executor_attaches_server_owned_snapshot_to_typed_read():
    class Reads:
        async def execute_tool(self, **kwargs):
            if kwargs["tool_name"] == "read_asset_scores":
                return SimpleNamespace(
                    success=True, availability="available", freshness_status="fresh",
                    source="daily_scores_and_source_indicators", asset="BTC",
                    as_of="2026-12-18", result=score_data(), error_codes=[],
                )
            return SimpleNamespace(
                success=True, availability="available", freshness_status="unknown",
                source="asset_catalog", asset="BTC", as_of=None,
                result={"symbol": "BTC", "pair": "BTC/USDT"}, error_codes=[],
            )

    executor = FinnResponsesReadExecutor(session=object(), user_id=42, run_id="score-temporality")
    executor.reads = Reads()
    read = asyncio.run(executor(FinnResponsesToolCatalog().validate(
        "get_current_asset_scores", {"asset": "BTC", "quote_currency": "USDT"},
    )))
    item = next(row for row in read["results"] if row["scope"] == "read_asset_scores")
    snapshot = item["score_temporality"]
    assert snapshot["kind"] == "last_available_snapshot"
    assert snapshot["report_date"] == "2026-12-18"
    assert snapshot["oldest_indicator_source_observed_at"] == OLDEST
    assert datetime.fromisoformat(snapshot["checked_at"]) == datetime.fromisoformat(
        item["checked_at"],
    ).replace(microsecond=0)
    assert datetime.fromisoformat(snapshot["checked_at"]).tzinfo == timezone.utc


def test_setup_market_matches_read_carries_same_score_temporality_boundary():
    class Reads:
        async def execute_tool(self, **kwargs):
            assert kwargs["tool_name"] == "read_setup_market_matches"
            return SimpleNamespace(
                success=True, availability="available", freshness_status="fresh",
                source="daily_scores_and_source_indicators", asset="BTC",
                as_of="2026-12-18", result={**score_data(), "matches": []},
                error_codes=[],
            )

    executor = FinnResponsesReadExecutor(session=object(), user_id=42, run_id="setup-score-temporality")
    executor.reads = Reads()
    read = asyncio.run(executor(FinnResponsesToolCatalog().validate(
        "get_setup_market_matches", {"asset": "BTC", "quote_currency": "USDT"},
    )))
    item = next(row for row in read["results"] if row["scope"] == "read_setup_market_matches")
    assert item["score_temporality"]["kind"] == "last_available_snapshot"
    assert item["score_temporality"]["oldest_indicator_source_observed_at"] == OLDEST
    assert item["score_temporality"]["checked_at"] == item["checked_at"]


def test_setup_collection_does_not_inherit_last_pair_source_row(monkeypatch):
    from backend.services import finn_v2_tool_execution_service as tool_module

    last_pair_row = {"indicator_evidence": {
        "technical": {"rsi": {"score": 40, "source_observed_at": OLDEST}},
    }}

    class Context:
        def __init__(self, _session):
            self.matches = self
            self.last_source_row = last_pair_row

        async def for_all_assets(self, _user_id):
            return {"symbol": "ALL", "as_of": None, "source_status": "per_asset",
                    "matches": [
                        {"symbol": "BTC", "pair": "BTC/EUR", "setup_id": 11},
                        {"symbol": "BTC", "pair": "BTC/USDT", "setup_id": 12},
                    ]}

    seen_sources = []

    def verified(_assessment, source_row):
        seen_sources.append(source_row)
        return (source_row or {}).get("indicator_evidence") or {}

    monkeypatch.setattr(tool_module, "FinnSharedContextService", Context)
    monkeypatch.setattr(
        "backend.services.setup_market_match_service.verified_indicator_evidence", verified,
    )
    service = tool_module.FinnV2ToolExecutionService(object())
    result = asyncio.run(service._dispatch_tool(
        tool_name="read_setup_market_matches", user_id=42, selector={"asset": "BTC"},
        run=SimpleNamespace(workspace_hints_json={}, client_context_json={}), shared_state={},
    ))
    payload = result["data"]
    assert len(payload.matches) == 2
    assert seen_sources == [None]
    assert payload.oldest_indicator_source_observed_at is None
    assert payload.indicator_evidence == {}


def previous_score_turn(*, pair="BTC/USDT", oldest=OLDEST):
    return {
        "run_id": "previous-score-run", "terminal_status": "completed",
        "terminal_kind": "factual_source", "answer": "Laatst beschikbare score met bronmoment.",
        "user_message": f"Wat zegt mijn {pair}-score?",
        "tool_trace": ({"name": "get_current_asset_scores", "result": {
            "results": list(score_evidence(pair=pair, oldest=oldest)),
        }},),
    }


def test_verified_previous_turn_preserves_score_source_attestation():
    from backend.services.finn_v2_verified_turn_context import project_verified_turn

    original = score_evidence()[0]
    projected = project_verified_turn(previous_score_turn())
    assert projected is not None
    score = projected["evidence"][0]
    assert score["scope"] == "read_asset_scores"
    assert score["checked_at"] == CHECKED
    assert score["score_temporality"] == original["score_temporality"]
    assert score["data"]["oldest_indicator_source_observed_at"] == OLDEST


def test_exact_same_pair_and_market_refresh_replaces_prior_score_source():
    from backend.services.finn_v2_source_moment_claims import score_evidence_for_followup

    previous = previous_score_turn()
    current = score_evidence(oldest="2026-12-18T18:00:00+00:00")
    selected = score_evidence_for_followup(current, previous)
    assert len(selected) == 1
    assert selected[0]["score_temporality"]["oldest_indicator_source_observed_at"] == (
        "2026-12-18T18:00:00+00:00"
    )
    assert selected[0]["data"]["pair"] == "BTC/USDT"


@pytest.mark.parametrize("changed_field,changed_value", [
    ("quote_currency", "EUR"), ("market_id", 22), ("symbol", "ETH"),
])
def test_different_pair_market_or_asset_cannot_replace_previous_source(changed_field, changed_value):
    from backend.services.finn_v2_source_moment_claims import score_evidence_for_followup

    previous = previous_score_turn()
    current_item = score_evidence(oldest="2026-12-18T18:00:00+00:00")[0]
    current_item["data"][changed_field] = changed_value
    if changed_field == "quote_currency":
        current_item["data"]["pair"] = "BTC/EUR"
    elif changed_field == "symbol":
        current_item["data"]["pair"] = "ETH/USDT"
        current_item["asset"] = "ETH"
    selected = score_evidence_for_followup((current_item,), previous)
    assert len(selected) == 2
    assert any(item["score_temporality"]["oldest_indicator_source_observed_at"] == OLDEST
               for item in selected)


def test_minimal_recovery_without_fresh_score_read_does_not_publish_old_score_as_current():
    from backend.services.finn_v2_run_service import _minimal_read_answer

    previous = previous_score_turn()
    misleading = "De huidige scoremeting voor BTC/USDT is 41,7/100."
    prepared = SimpleNamespace(
        locale="nl", previous_response=previous,
        response=SimpleNamespace(
            text=misleading, tool_trace=(), uses_previous_response=True,
            turn_contract={"targets": [{"evidence": {"symbol": "BTC"}}]},
        ),
    )
    answer = _minimal_read_answer(
        message="En wat betekent die score voor mijn setup?", prepared=prepared,
    )
    assert answer.status == "clarification_required"
    assert answer.reason == "score_source_moment_required"
    assert "huidige scoremeting" not in answer.text
    assert "€" not in answer.text
    assert "oorspronkelijke bronmoment" in answer.text



def test_duplicate_reads_for_one_pair_do_not_create_false_ambiguity():
    first = score_evidence()[0]
    duplicate = {**first, 'scope': 'read_setup_market_matches'}
    assert current_source_moments_supported(
        'Laatst beschikbare benchmarkscore: 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET.',
        (first, duplicate), question='En wat betekent die score?')


@pytest.mark.parametrize('status', ['failed', 'unavailable', 'cancelled', 'queued'])
def test_unverified_prior_turn_is_not_recovered_as_score_evidence(status):
    from backend.services.finn_v2_source_moment_claims import score_evidence_for_followup
    prior = {**previous_score_turn(), 'terminal_status': status}
    assert score_evidence_for_followup((), prior) == ()


@pytest.mark.parametrize('formatted', ['41,70', '41.70', '41,700'])
def test_equivalent_score_number_requires_actual_oldest_source(formatted):
    assert not current_source_moments_supported(
        f'Laatst beschikbare benchmarkscore BTC/USDT: {formatted}/100.', score_evidence())


def test_multiline_score_number_requires_actual_oldest_source():
    assert not current_source_moments_supported(
        'Benchmarkscore BTC/USDT:\n41,70/100', score_evidence())


@pytest.mark.parametrize('claim', ['De beschikbare score is 41,7, dus onder die band.',
                                  'De benchmarkscore is 41.7. Daarmee haal je de band niet.'])
def test_score_followed_by_sentence_punctuation_still_requires_source(claim):
    assert not current_source_moments_supported(claim, score_evidence())
