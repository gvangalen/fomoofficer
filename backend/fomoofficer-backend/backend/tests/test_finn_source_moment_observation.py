"""Consent-only observations describe evaluated source decisions, not new checks."""

import hashlib
import json
import asyncio
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.services.finn_live_diagnostic_sdk import DiagnosticCallBuffer, capture_calls
from backend.services.finn_v2_source_moment_claims import (
    current_source_moments_supported, score_snapshot_claims_supported,
)


def _buffer():
    return DiagnosticCallBuffer(7, "synthetic-conversation", "synthetic-run", "lease")


def test_quote_mismatch_records_only_evaluated_pair_and_original_answer():
    evidence = (
        {"scope": "read_market_snapshot", "status": "completed", "data": {
            "symbol": "ETH", "quote_currency": "EUR", "price": 3000,
            "source_observed_at_utc": "2026-11-15T09:02:06+00:00",
        }},
        {"scope": "read_market_snapshot", "status": "completed", "data": {
            "symbol": "ETH", "quote_currency": "USDT", "price": 3500,
            "source_observed_at_utc": "2026-11-15T08:59:00+00:00",
        }},
    )
    answer = ("De ETH/EUR-setup en ETH/USDT-bot zijn apart en het actuele "
              "ETH/EUR-koersbronmoment is 15 november 2026 om 09:59 CET.")
    assert not current_source_moments_supported(answer, evidence)
    buffer = _buffer()
    with capture_calls(buffer):
        assert not current_source_moments_supported(answer, evidence)
    assert buffer.incomplete is None
    assert buffer.call_count == 0
    event = buffer.decision_events[-1]
    assert event["stage"] == "source_check"
    assert event["rule"] == "current_quote_source_prose_mismatch"
    assert event["temporal_comparison_performed"] is True
    assert event["answer_sha256"] == hashlib.sha256(answer.encode()).hexdigest()
    assert len(event["sources"]) == 1
    assert event["sources"][0]["compared_value"] == "2026-11-15T09:02:06+00:00"
    assert event["sources"][0]["raw_value"] is None
    assert event["sources"][0]["source_zone_verified"] is None


def test_observation_detail_failure_never_changes_existing_comparator(monkeypatch):
    from backend.services import finn_v2_source_moment_claims as claims

    evidence = ({"scope": "read_market_snapshot", "status": "completed", "data": {
        "symbol": "ETH", "quote_currency": "EUR", "price": 3000,
        "source_observed_at_utc": "2026-11-15T09:02:06+00:00",
    }},)
    answer = "Het actuele ETH/EUR-koersbronmoment is 15 november 2026 om 09:59 CET."
    expected = claims.current_source_moments_supported(answer, evidence)

    def broken_detail(**_kwargs):
        raise RuntimeError("synthetic observation formatter failure")

    monkeypatch.setattr(claims, "_observed_clock_source", broken_detail)
    assert claims.current_source_moments_supported(answer, evidence) is expected
    buffer = _buffer()
    with capture_calls(buffer):
        assert claims.current_source_moments_supported(answer, evidence) is expected
    assert buffer.incomplete == "capture_incomplete"
    assert buffer.call_count == 0


def test_observation_does_not_repeat_clock_comparison(monkeypatch):
    from backend.services import finn_v2_source_moment_claims as claims

    evidence = ({"scope": "read_market_snapshot", "status": "completed", "data": {
        "symbol": "ETH", "quote_currency": "EUR", "price": 3000,
        "source_observed_at_utc": "2026-11-15T09:02:06+00:00",
    }},)
    answer = "Het actuele ETH/EUR-koersbronmoment is 15 november 2026 om 09:59 CET."
    original = claims._same_moment
    counts = []

    def counted(*args, **kwargs):
        counts[-1] += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(claims, "_same_moment", counted)
    counts.append(0)
    assert not claims.current_source_moments_supported(answer, evidence)
    counts.append(0)
    with capture_calls(_buffer()):
        assert not claims.current_source_moments_supported(answer, evidence)
    assert counts == [1, 1]
    assert counts[0] == counts[1]


def test_original_paper_policy_predicate_exception_propagates_once(monkeypatch):
    from backend.services import finn_v2_coach_evidence_plan as plan
    from backend.services.finn_v2_run_service import _minimal_read_answer
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read

    fixture = json.loads((Path(__file__).parent / "fixtures" /
                          "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in fixture["cases"]
                if row["id"] == "historical_link_paper_ledger_clock")
    question = "Wat betekent mijn BTC-setup en Paper-bot nu? Lees alleen."
    calls = []

    def original_predicate(*_args, **_kwargs):
        calls.append("called")
        raise LookupError("synthetic original predicate exception")

    monkeypatch.setattr(plan, "ordinary_coach_recovery_subject", original_predicate)
    for mode in ("off", "on"):
        prepared = prepared_read(question, "Zichtbaar antwoord.", case["tool_trace"])
        prepared.response.turn_contract = {"coach_evidence_plan": {"topics": ["setup", "bot"]}}
        before = len(calls)
        with pytest.raises(LookupError, match="synthetic original predicate exception"):
            if mode == "on":
                with capture_calls(_buffer()):
                    _minimal_read_answer(message=question, prepared=prepared,
                        owner_user_id=7, conversation_id="synthetic-conversation")
            else:
                _minimal_read_answer(message=question, prepared=prepared,
                    owner_user_id=7, conversation_id="synthetic-conversation")
        assert len(calls) == before + 1


def test_prior_score_mismatch_records_existing_snapshot_operand():
    from backend.tests.test_cfo_score_temporality import score_evidence

    evidence = score_evidence()
    answer = ("Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. "
              "Oudste indicatorbron: 18 december 2026 om 19:00 CET.")
    assert not score_snapshot_claims_supported(answer, evidence)
    buffer = _buffer()
    with capture_calls(buffer):
        assert not score_snapshot_claims_supported(
            answer, evidence, observation_stage="verifier_prior_score")
    event = buffer.decision_events[-1]
    assert event["stage"] == "verifier_prior_score"
    assert event["rule"] == "score_oldest_source_clock_mismatch"
    assert event["temporal_comparison_performed"] is True
    assert event["sources"] == [{
        "scope": "read_asset_scores",
        "field": "score_temporality.oldest_indicator_source_observed_at",
        "raw_value": "2026-12-17T00:00:00+00:00",
        "compared_value": "2026-12-17T00:00:00+00:00",
        "compared_zone": "UTC_comparator_convention",
        "source_zone_verified": None, "source_zone": None,
        "source_precision": "unknown", "provenance": "score_temporality",
        "evidence_ordinal": 0,
    }]


def test_bot_decision_clock_mismatch_and_unbound_paper_clock_are_distinct():
    decisions = ({"scope": "read_review_history", "status": "completed", "data": {
        "latest_bot_decisions": [{"bot_id": 129, "symbol": "BTC",
                                  "decision_at": "2026-11-16T08:45:18+00:00"}],
    }},)
    answer = "De huidige BTC-botbeslissing was op 16 november 2026 om 04:15:18 CET."
    buffer = _buffer()
    with capture_calls(buffer):
        assert not current_source_moments_supported(
            answer, decisions, question="Wat was de huidige botbeslissing?")
    event = buffer.decision_events[0]
    assert event["rule"] == "bot_decision_dated_clock_mismatch"
    assert event["temporal_comparison_performed"] is True
    assert event["sources"][0]["compared_value"] == "2026-11-16T08:45:18+00:00"
    assert buffer.decision_events[1]["rule"] == "bot_decision_clock_mismatch"
    assert buffer.decision_events[1]["temporal_comparison_performed"] is None

    fixture = json.loads((Path(__file__).parent / "fixtures" /
                          "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in fixture["cases"]
                if row["id"] == "historical_link_paper_ledger_clock")
    rows = tuple(row for call in case["tool_trace"]
                 for row in (call.get("result") or {}).get("results") or [])
    free_clock = "De Paperboekhouding registreert een aankoop om 2026-11-27T10:09:17+00:00."
    buffer = _buffer()
    with capture_calls(buffer):
        assert not current_source_moments_supported(
            free_clock, rows,
            question="Wanneer werd de transactie van bot 10303 uitgevoerd? Lees alleen.")
    assert buffer.decision_events[0]["rule"] == "paper_fill_clause_rejected"
    assert buffer.decision_events[0]["temporal_comparison_performed"] is False
    assert buffer.decision_events[0]["sources"] == []


def test_portfolio_read_clock_mismatch_carries_evaluated_read_candidate():
    evidence = ({"scope": "read_portfolio", "status": "completed", "data": {
        "read_at": "2026-11-16T09:00:40+00:00",
    }},)
    answer = "De Paper-portefeuille is gelezen op 16 november 2026 om 20:00:40 CET."
    buffer = _buffer()
    with capture_calls(buffer):
        assert not current_source_moments_supported(answer, evidence)
    event = next(event for event in buffer.decision_events
                 if event["rule"] == "portfolio_read_clock_mismatch")
    assert event["temporal_comparison_performed"] is True
    assert event["sources"][0]["field"] == "read_at"
    assert event["sources"][0]["compared_value"] == "2026-11-16T09:00:40+00:00"
    assert event["claim"]["parsed_value"] == "2026-11-16T19:00:40+00:00"
    assert event["evaluated_predicates"][1] == {
        "name": "zoned_clocks_supported", "result": False}
    assert event["comparisons"] == [{
        "kind": "local_clock", "claim": "20:00:40 CET",
        "observed_local_input": "2026-11-16T10:00:40+01:00",
        "precision": "second", "matched": False,
    }]


@pytest.mark.parametrize(("claim", "rhs", "precision"), (
    ("15 november 2026 om 10:03 CET", "2026-11-15T09:02:00+00:00", "minute"),
    ("15 november 2026 om 10:02:07 CET", "2026-11-15T09:02:06+00:00", "second"),
))
def test_original_comparator_exposes_used_precision_rhs_not_microsecond_input(
        claim, rhs, precision):
    evidence = ({"scope": "read_market_snapshot", "status": "completed", "data": {
        "symbol": "ETH", "quote_currency": "EUR", "price": 3000,
        "source_observed_at_utc": "2026-11-15T09:02:06.697558+00:00",
    }},)
    answer = "Het actuele ETH/EUR-koersbronmoment is " + claim + "."
    buffer = _buffer()
    with capture_calls(buffer):
        assert not current_source_moments_supported(answer, evidence)
    event = next(event for event in buffer.decision_events
                 if event["rule"] == "current_quote_source_prose_mismatch")
    assert event["sources"][0]["compared_value"] == "2026-11-15T09:02:06.697558+00:00"
    assert event["comparisons"] == [{
        "claim_utc": "2026-11-15T09:03:00+00:00" if precision == "minute"
                     else "2026-11-15T09:02:07+00:00",
        "equality_rhs_utc": rhs, "precision": precision, "matched": False,
    }]


def test_score_verification_reject_records_checked_at_clock_pair():
    from backend.tests.test_cfo_coach_fact_boundaries import evidence

    answer = "De SOL/EUR-score is opnieuw gecontroleerd op 18 december 2026 om 13:22:23 UTC."
    buffer = _buffer()
    with capture_calls(buffer):
        assert not current_source_moments_supported(
            answer, evidence(), question="Hoe staat mijn SOL/EUR-plan?")
    event = next(event for event in buffer.decision_events
                 if event["rule"] == "score_verification_clock_mismatch")
    assert event["temporal_comparison_performed"] is True
    assert event["sources"][0]["field"] == "checked_at"
    assert event["comparisons"][0]["matched"] is False
    assert event["comparisons"][0]["precision"] == "second"


def test_report_generation_reject_records_report_clock_pair():
    evidence = ({"scope": "read_latest_report", "status": "completed", "data": {
        "report_date": "2026-11-14", "generated_at": "2026-11-14T04:33:08+00:00",
    }},)
    answer = ("Het dagrapport werd gegenereerd om 04:33:08 UTC "
              "(04:33:08 in Europe/Amsterdam, CET).")
    buffer = _buffer()
    with capture_calls(buffer):
        assert not current_source_moments_supported(answer, evidence)
    event = next(event for event in buffer.decision_events
                 if event["rule"] == "report_generation_clock_mismatch")
    assert event["temporal_comparison_performed"] is True
    assert event["sources"][0]["field"] == "generated_at"
    assert event["comparisons"] == [{"kind": "local_clock",
        "claim": "04:33:08 in Europe/Amsterdam, CET",
        "observed_local_input": "2026-11-14T05:33:08+01:00",
        "precision": "second", "matched": False}]


def test_typed_paper_fill_compares_event_clock_without_certifying_legacy_zone():
    fill = {"execution_id": 81, "bot_id": 304, "filled_amount_eur": 10,
            "decision_id": None, "pair": None,
            "executed_at": "2026-11-27T09:09:17+00:00",
            "execution_source_time_raw": "2026-11-27T09:09:17",
            "execution_time_zone_verified": False,
            "execution_time_zone_basis": "legacy_naive_utc_convention",
            "execution_time_basis": "paper_order_ledger_last_execute"}
    rows = ({"scope": "read_review_history", "status": "completed",
             "data": {"paper_fills": [fill]}},)
    answer = ("In deze lezing staat een afzonderlijke Paper-uitvoeringsboeking "
              "van bot 304 voor €10,00 op 2026-12-20 11:43:15 CET, "
              "zonder vastgelegde besliskoppeling en zonder vastgelegd orderpaar.")
    buffer = _buffer()
    with capture_calls(buffer):
        assert not current_source_moments_supported(answer, rows,
            question="Wat gebeurde er met bot 304?", typed_recovery=True,
            user_time_zone="Europe/Amsterdam")
    compared = [event for event in buffer.decision_events
                if event["rule"] == "paper_fill_event_or_record_clock"]
    assert len(compared) == 1
    assert compared[0]["stage"] == "typed_recovery"
    assert compared[0]["temporal_comparison_performed"] is True
    assert compared[0]["sources"][0]["raw_value"] == "2026-11-27T09:09:17"
    assert compared[0]["sources"][0]["compared_value"] == "2026-11-27T09:09:17+00:00"
    assert compared[0]["sources"][0]["source_zone_verified"] is False


@pytest.mark.parametrize("capture_mode", ("off", "on", "failure", "overflow"))
def test_paper_history_policy_has_no_invented_clock_pair(capture_mode, monkeypatch):
    from backend.services import finn_live_diagnostic_sdk as sdk
    from backend.services.finn_v2_run_service import _minimal_read_answer
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read

    fixture = json.loads((Path(__file__).parent / "fixtures" /
                          "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in fixture["cases"]
                if row["id"] == "historical_link_paper_ledger_clock")
    question = "Wanneer werd de transactie van bot 999 uitgevoerd? Lees alleen."
    prepared = prepared_read(question, "Dat gebeurde rond het middaguur.", case["tool_trace"])
    expected = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="synthetic-conversation",
        user_time_zone="Europe/Amsterdam")
    buffer = _buffer()
    if capture_mode == "failure":
        monkeypatch.setattr(buffer, "decision", lambda event: (_ for _ in ()).throw(
            ValueError("synthetic capture failure")))
    elif capture_mode == "overflow":
        monkeypatch.setattr(sdk, "MAX_DECISIONS", 0)
    if capture_mode == "off":
        actual = _minimal_read_answer(message=question, prepared=prepared,
            owner_user_id=7, conversation_id="synthetic-conversation",
            user_time_zone="Europe/Amsterdam")
    else:
        with capture_calls(buffer):
            actual = _minimal_read_answer(message=question, prepared=prepared,
                owner_user_id=7, conversation_id="synthetic-conversation",
                user_time_zone="Europe/Amsterdam")
    assert (actual.status, actual.reason, actual.text) == (
        expected.status, expected.reason, expected.text)
    assert buffer.call_count == 0
    if capture_mode == "on":
        policy = [event for event in buffer.decision_events
                  if event["stage"] == "paper_history_policy"]
        assert len(policy) == 1
        assert policy[0]["rule"] == "policy_gate_no_temporal_comparison"
        assert policy[0]["temporal_comparison_performed"] is False
        assert policy[0]["sources"] == [] and policy[0]["claim"] is None
        predicates = {item["name"]: item["result"]
                      for item in policy[0]["evaluated_predicates"]}
        assert predicates["base.single_asset"] is False
        assert predicates["base.coach_present"] == "not_evaluated"
        assert predicates["base.projection_present"] is False
        assert predicates["page.coach_present"] is False
        assert policy[0]["output_answer_sha256"] == hashlib.sha256(actual.text.encode()).hexdigest()
        assert buffer.incomplete is None
    elif capture_mode in {"failure", "overflow"}:
        assert buffer.incomplete == "capture_incomplete"
        assert not buffer.decision_events
    else:
        assert not buffer.decision_events


def test_real_paper_policy_partial_return_keeps_original_answer_and_private_chain():
    from backend.services.finn_live_diagnostic_sdk import (
        decision_checkpoint, paper_policy_order_since,
    )
    from backend.services.finn_v2_run_service import _minimal_read_answer
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read

    fixture = json.loads((Path(__file__).parent / "fixtures" /
                          "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in fixture["cases"]
                if row["id"] == "historical_link_paper_ledger_clock")
    prepared = prepared_read(case["question"], "Dat gebeurde rond het middaguur.",
                             case["tool_trace"])
    kwargs = {"message": case["question"], "prepared": prepared, "owner_user_id": 7,
              "conversation_id": "synthetic-conversation",
              "user_time_zone": "Europe/Amsterdam"}
    original = _minimal_read_answer(**kwargs)
    buffer = _buffer()
    with capture_calls(buffer):
        checkpoint = decision_checkpoint()
        measured = _minimal_read_answer(**kwargs)
        selected_order = paper_policy_order_since(checkpoint,
                                                  output_answer=measured.text)
    assert (measured.status, measured.reason, measured.text) == (
        original.status, original.reason, original.text)
    assert measured.rejection_details["partial_current_facts"] is True
    policy = next(event for event in buffer.decision_events
                  if event["stage"] == "paper_history_policy")
    partial = next(event for event in buffer.decision_events
                   if event["stage"] == "paper_history_partial")
    assert policy["output_answer_sha256"] != hashlib.sha256(measured.text.encode()).hexdigest()
    assert partial["source_decision_order"] == policy["decision_order"]
    assert partial["answer_sha256"] == policy["output_answer_sha256"]
    assert partial["output_answer_sha256"] == hashlib.sha256(measured.text.encode()).hexdigest()
    assert selected_order == partial["decision_order"]
    assert buffer.incomplete is None


@pytest.mark.parametrize("batch_store_ok", (True, False))
def test_decision_batch_uses_existing_owner_bound_private_flush(batch_store_ok, monkeypatch):
    from backend.services import finn_live_diagnostic_store as store
    from backend.services import finn_v2_run_service as run_service
    from backend.services import finn_live_diagnostic_worker as worker
    from backend.infrastructure import database

    buffer = _buffer()
    buffer.events.append({"kind": "sdk_request", "call_index": 1})
    buffer.call_count = 1
    buffer.decision({"kind": "source_moment_decision", "stage": "paper_history_policy",
                     "rule": "policy_gate_no_temporal_comparison",
                     "outcome": "policy_gate", "temporal_comparison_performed": False})
    seen = []

    async def append(event, **kwargs):
        assert kwargs == {"owner_id": 7, "conversation_id": "synthetic-conversation",
                          "run_id": "synthetic-run", "lease_id": "lease"}
        seen.append(event)
        return batch_store_ok if event["kind"] == "source_moment_decisions" else True

    async def finalize(**kwargs):
        assert kwargs["complete"] is batch_store_ok

    class Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

    class Repo:
        async def get_by_id_for_user(self, **_kwargs):
            return SimpleNamespace(status="completed", interaction_mode="read",
                                   response_json={}, conversation_id="synthetic-conversation")

        async def get_for_run(self, **_kwargs):
            return SimpleNamespace(user_id=7, conversation_id="synthetic-conversation",
                                   state_json={}, terminal_projection_json={
                                       "response": {"content": "synthetic answer", "uncertainty": []}})

    class Service:
        def __init__(self, _session):
            self.runs = Repo()
            self.runtime_contracts = Repo()

    monkeypatch.setattr(store, "append_event", append)
    monkeypatch.setattr(store, "finalize_run", finalize)
    monkeypatch.setattr(database, "async_session_factory", Session)
    monkeypatch.setattr(run_service, "FinnV2RunService", Service)
    asyncio.run(worker.flush_buffer(buffer, lifecycle_done=True))
    assert [event["kind"] for event in seen][:2] == [
        "sdk_request", "source_moment_decisions"]
    assert seen[1]["observations"] == tuple(buffer.decision_events)
    assert seen[-1]["kind"] == "capture_summary"
    assert seen[-1]["sdk_call_count"] == 1
    if batch_store_ok:
        assert [event["kind"] for event in seen] == [
            "sdk_request", "source_moment_decisions", "server_result", "capture_summary"]
        assert seen[-1]["status"] == "complete"
        assert seen[-1]["recorded_decision_events"] == 1
    else:
        assert [event["kind"] for event in seen] == [
            "sdk_request", "source_moment_decisions", "server_result", "capture_summary"]
        assert seen[2]["terminal"]["run_status"] == "completed"
        assert seen[-1]["status"] == "incomplete"
        assert seen[-1]["reason"] == "capture_store_incomplete"


def test_source_moment_terminal_requires_existing_output_link_and_actual_decision():
    from backend.services.finn_live_diagnostic_worker import _source_moment_output_observed

    output = "Welke uitvoeringsdatum wil je laten controleren?"
    digest = hashlib.sha256(output.encode()).hexdigest()
    projection = {"terminal": {"projection": {"response": {
        "content": output, "uncertainty": ["source_moment_conflicts_with_source"]}}}}
    assert not _source_moment_output_observed(projection, [])
    policy = {"decision_order": 1,
              "stage": "paper_history_policy", "rule": "policy_gate_no_temporal_comparison",
              "outcome": "policy_gate", "output_answer_sha256": digest,
              "temporal_comparison_performed": False}
    selection = {"decision_order": 2, "stage": "terminal_selection",
                 "rule": "selected_paper_history_policy", "outcome": "policy_gate",
                 "output_answer_sha256": digest, "source_decision_order": 1}
    assert not _source_moment_output_observed(projection, [policy])
    assert _source_moment_output_observed(projection, [policy, selection])
    assert not _source_moment_output_observed(projection, [
        {**policy, "output_answer_sha256": "0" * 64}, selection])
    missing_uncertainty = {"terminal": {"projection": {
        "terminal_reason": "source_moment_conflicts_with_source",
        "response": {"content": output, "uncertainty": []}}}}
    assert not _source_moment_output_observed(missing_uncertainty, [policy, selection])
    inconsistent = {"terminal": {"projection": {
        "terminal_reason": "different_reason",
        "response": {"content": output,
                     "uncertainty": ["source_moment_conflicts_with_source"]}}}}
    assert not _source_moment_output_observed(inconsistent, [policy, selection])
    earlier = {**policy, "evaluated_predicates": [{"name": "base.single_asset", "result": False}]}
    later = {**policy, "decision_order": 2,
             "evaluated_predicates": [{"name": "base.single_asset", "result": True}]}
    assert not _source_moment_output_observed(projection, [earlier, later])
    assert _source_moment_output_observed(projection, [
        earlier, later, {**selection, "decision_order": 3, "source_decision_order": 2}])
    original_digest = hashlib.sha256(b"original fixed policy question").hexdigest()
    transformed_policy = {**policy, "output_answer_sha256": original_digest}
    partial = {"decision_order": 2, "stage": "paper_history_partial",
               "rule": "partial_current_facts", "outcome": "policy_gate",
               "answer_sha256": original_digest, "output_answer_sha256": digest,
               "source_decision_order": 1}
    selected_partial = {**selection, "decision_order": 3,
                        "source_decision_order": 2}
    assert not _source_moment_output_observed(projection, [transformed_policy, partial])
    assert _source_moment_output_observed(projection, [
        transformed_policy, partial, selected_partial])
    assert not _source_moment_output_observed(projection, [
        transformed_policy, {**partial, "answer_sha256": "0" * 64}, selected_partial])
    assert not _source_moment_output_observed(projection, [
        transformed_policy, partial, {**selected_partial, "source_decision_order": 1}])

    candidate = hashlib.sha256(b"rejected candidate").hexdigest()
    compared = {"decision_order": 1, "stage": "verifier_current",
                "rule": "current_quote_source_prose_mismatch", "outcome": "reject",
                "answer_sha256": candidate, "temporal_comparison_performed": True,
                "comparisons": [{"precision": "second", "matched": False,
                                 "equality_rhs_utc": "2026-11-15T09:02:06+00:00"}]}
    returned = {"decision_order": 2, "stage": "verifier_current",
                "rule": "current_quote_source_prose_mismatch", "outcome": "reject",
                "answer_sha256": candidate, "output_answer_sha256": digest,
                "source_decision_order": 1,
                "evaluated_predicates": [{"name": "verifier_return_unavailable", "result": True}],
                "temporal_comparison_performed": None}
    verifier_selection = {"decision_order": 3, "stage": "terminal_selection",
                          "rule": "selected_verifier_return", "outcome": "policy_gate",
                          "output_answer_sha256": digest, "source_decision_order": 2}
    assert not _source_moment_output_observed(projection, [compared, returned])
    assert _source_moment_output_observed(projection, [
        compared, returned, verifier_selection])
    assert not _source_moment_output_observed(projection, [returned])
    assert not _source_moment_output_observed(projection, [
        {**compared, "temporal_comparison_performed": None}, returned,
        verifier_selection])
    assert not _source_moment_output_observed(projection, [
        {**compared, "comparisons": []}, returned, verifier_selection])
    # A previous identical answer and stage may have used different evidence.
    # Only the decision inside this verifier invocation may certify its return.
    assert not _source_moment_output_observed(projection, [
        compared, {**returned, "decision_order": 3, "source_decision_order": None},
        {**verifier_selection, "decision_order": 4, "source_decision_order": 3}])
    # The old linked fallback is insufficient if a later same-text return was
    # actually selected but has no concrete comparison of its own.
    unlinked_later = {**returned, "decision_order": 4, "source_decision_order": None}
    assert not _source_moment_output_observed(projection, [
        compared, returned, unlinked_later])
    assert not _source_moment_output_observed(projection, [
        compared, returned, unlinked_later,
        {**verifier_selection, "decision_order": 5, "source_decision_order": 4}])


def test_verifier_checkpoint_never_reuses_previous_identical_answer_decision():
    from backend.services.finn_live_diagnostic_sdk import (
        decision_checkpoint, concrete_decision_order_since,
        verifier_return_order_since, observe_source_moment,
    )

    buffer = _buffer()
    answer = "De bronklok is 15 november 2026 om 10:03 CET."
    with capture_calls(buffer):
        first = decision_checkpoint()
        observe_source_moment(stage="verifier_current", rule="source_clock_mismatch",
            outcome="reject", answer=answer, temporal_comparison_performed=True,
            comparisons=({"equality_rhs_utc": "2026-11-15T09:02:00+00:00",
                          "precision": "minute", "matched": False},))
        assert concrete_decision_order_since(first, stage="verifier_current",
                                             answer=answer) == 1
        fallback = "Welke bron wil je opnieuw laten controleren?"
        observe_source_moment(stage="verifier_current", rule="source_clock_mismatch",
            outcome="reject", answer=answer, output_answer=fallback,
            temporal_comparison_performed=None, source_decision_order=1,
            evaluated_predicates=({"name": "verifier_return_unavailable", "result": True},))
        assert verifier_return_order_since(first, output_answer=fallback) == 2
        second = decision_checkpoint()
        observe_source_moment(stage="verifier_current", rule="unobserved_rule",
            outcome="reject", answer=answer, temporal_comparison_performed=None)
        assert concrete_decision_order_since(second, stage="verifier_current",
                                             answer=answer) is None
        observe_source_moment(stage="verifier_current", rule="unobserved_rule",
            outcome="reject", answer=answer, output_answer=fallback,
            temporal_comparison_performed=None,
            evaluated_predicates=({"name": "verifier_return_unavailable", "result": True},))
        assert verifier_return_order_since(second, output_answer=fallback) == 4


def test_paper_policy_checkpoint_selects_only_latest_invocation():
    from backend.services.finn_live_diagnostic_sdk import (
        decision_checkpoint, paper_policy_order_since, observe_source_moment,
    )

    buffer = _buffer()
    text = "Welke uitvoeringsdatum wil je laten controleren?"
    with capture_calls(buffer):
        first = decision_checkpoint()
        observe_source_moment(stage="paper_history_policy",
            rule="policy_gate_no_temporal_comparison", outcome="policy_gate",
            answer="eerste kandidaat", output_answer=text,
            temporal_comparison_performed=False)
        assert paper_policy_order_since(first, output_answer=text) == 1
        second = decision_checkpoint()
        assert paper_policy_order_since(second, output_answer=text) is None
        observe_source_moment(stage="paper_history_policy",
            rule="policy_gate_no_temporal_comparison", outcome="policy_gate",
            answer="tweede kandidaat", output_answer=text,
            temporal_comparison_performed=False)
        assert paper_policy_order_since(second, output_answer=text) == 2
        transformed = "Gedeeltelijke bronfeiten; welke uitvoering bedoel je?"
        observe_source_moment(stage="paper_history_partial", rule="partial_current_facts",
            outcome="policy_gate", answer=text, output_answer=transformed,
            temporal_comparison_performed=False, source_decision_order=2)
        assert paper_policy_order_since(second, output_answer=transformed) == 3


@pytest.mark.parametrize("capture_mode", ("off", "on", "failure", "overflow"))
def test_decision_capture_never_changes_sdk_forwarding(capture_mode, monkeypatch):
    from backend.services import finn_live_diagnostic_sdk as sdk

    reply = SimpleNamespace(id="synthetic-response", status="completed",
                            output_text="visible answer", output=[], incomplete_details=None)
    calls = []

    class Responses:
        async def create(self, **kwargs):
            calls.append(kwargs)
            return reply

    client = sdk.instrument_client(SimpleNamespace(responses=Responses()), asynchronous=True)
    buffer = _buffer()
    if capture_mode == "failure":
        monkeypatch.setattr(buffer, "decision", lambda event: (_ for _ in ()).throw(
            ValueError("synthetic capture failure")))
    elif capture_mode == "overflow":
        monkeypatch.setattr(sdk, "MAX_DECISIONS", 0)

    async def execute():
        sdk.observe_source_moment(stage="paper_history_policy",
            rule="policy_gate_no_temporal_comparison", outcome="policy_gate",
            answer="candidate", temporal_comparison_performed=False)
        return await client.responses.create(model="synthetic", input="same visible request")

    if capture_mode == "off":
        actual = asyncio.run(execute())
    else:
        with capture_calls(buffer):
            actual = asyncio.run(execute())
    assert actual is reply
    assert calls == [{"model": "synthetic", "input": "same visible request"}]
    assert buffer.call_count == (0 if capture_mode == "off" else 1)
    if capture_mode in {"failure", "overflow"}:
        assert buffer.incomplete == "capture_incomplete"
