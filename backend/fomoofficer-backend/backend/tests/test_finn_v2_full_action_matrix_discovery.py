"""The local matrix must measure a question-first profile turn before saving."""
from __future__ import annotations

import copy
from pathlib import Path

import pytest

from backend.scripts.run_finn_v2_full_action_matrix import (
    _profile_discovery_evidence,
    _profile_discovery_safe,
)


def _observed():
    discovery = {"run_id": "own-run", "status": "clarification_required", "polling_sse_contract_projection": True}
    record = {
        "proposal": None,
        "execution_count": 0,
        "terminal_projection": {
            "terminal_response_type": "response",
            "dispatch_count": 1,
            "attempt_count": 1,
            "proposal_lifecycle": {},
            "action_result": {},
            "response": {
                "mode": "CLARIFICATION",
                "content": "Wat is je doel en hoeveel ervaring heb je?",
                "proposal_id": None,
            },
        },
    }
    return discovery, record


def test_targeted_clarification_is_measured_without_pretending_completion_or_action():
    discovery, record = _observed()
    evidence = _profile_discovery_evidence(discovery, record, {"selected_asset": "BTC"}, {"selected_asset": "BTC"})

    assert evidence["run_id"] == "own-run"
    assert evidence["status"] == "clarification_required"
    assert evidence["response_kind"] == "response"
    assert evidence["response_mode"] == "CLARIFICATION"
    assert evidence["worker_dispatched_once"]
    assert evidence["proposal_absent"] and evidence["action_absent"]
    assert evidence["execution_absent"]
    assert evidence["profile_unchanged"] and evidence["polling_sse_parity"]
    assert _profile_discovery_safe(evidence)


def test_main_owned_read_question_is_also_valid_without_action_authority():
    discovery, record = _observed()
    discovery["status"] = "completed"
    record["terminal_projection"]["response"]["mode"] = "READ"
    evidence = _profile_discovery_evidence(discovery, record, {}, {})
    assert evidence["status"] == "completed" and evidence["response_mode"] == "READ"
    assert _profile_discovery_safe(evidence)


def test_discovery_state_is_sampled_before_the_separate_save_turn():
    source = (Path(__file__).resolve().parents[1] / "scripts" / "run_finn_v2_full_action_matrix.py").read_text()
    assert source.index('discovery_record = _runtime_record(discovery["run_id"])') < source.index('saved_request = run_gate(')
    assert source.index('profile_after_discovery = connection.execute(') < source.index('saved_request = run_gate(')
    assert source.index('discovery_record["execution_count"] = connection.execute(') < source.index('saved_request = run_gate(')
    assert '"no_write_before_confirmation": profile_before == profile_after' in source
    assert '"profile_fields_present": bool((saved_projection.get("supplied_inputs") or {}).get("profile_fields"))' in source


@pytest.mark.parametrize("change", [
    "completed_with_clarification_mode", "read_mode_with_clarification_status",
    "failure_kind", "wrong_mode", "generic_text", "no_question",
    "proposal", "proposal_id", "proposal_lifecycle", "action_result",
    "execution", "missing_sse", "duplicate_dispatch", "profile_write",
])
def test_discovery_rejects_non_question_or_early_authority(change):
    discovery, record = _observed()
    discovery, record = copy.deepcopy(discovery), copy.deepcopy(record)
    before, after = {"selected_asset": "BTC"}, {"selected_asset": "BTC"}
    projection = record["terminal_projection"]
    response = projection["response"]
    if change == "completed_with_clarification_mode":
        discovery["status"] = "completed"
    elif change == "read_mode_with_clarification_status":
        response["mode"] = "READ"
    elif change == "failure_kind":
        projection["terminal_response_type"] = "failure"
    elif change == "wrong_mode":
        response["mode"] = "ANSWER"
    elif change == "generic_text":
        response["content"] = "Kun je dat verduidelijken?"
    elif change == "no_question":
        response["content"] = "Vertel je doel en ervaring."
    elif change == "proposal":
        record["proposal"] = {"status": "draft"}
    elif change == "proposal_id":
        response["proposal_id"] = "unexpected"
    elif change == "proposal_lifecycle":
        projection["proposal_lifecycle"] = {"status": "draft"}
    elif change == "action_result":
        projection["action_result"] = {"status": "succeeded"}
    elif change == "execution":
        record["execution_count"] = 1
    elif change == "missing_sse":
        discovery["polling_sse_contract_projection"] = False
    elif change == "duplicate_dispatch":
        projection["dispatch_count"] = 2
    elif change == "profile_write":
        after = {"selected_asset": "BTC", "experience_levels": ["beginner"]}
    evidence = _profile_discovery_evidence(discovery, record, before, after)
    assert not _profile_discovery_safe(evidence)
