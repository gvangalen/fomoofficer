# Independent live QA — terminal READ evidence failure

**Deployed SHA:** `33ea7d692f392cf0537fcbdb9a8d740436fff34b`.

**Verdict: BLOCKED / UNTESTED.** The one harmless protected READ provenance probe failed before encrypted answer/source evidence was written. The unchanged 14 question families and four precursor turns were not started. The previous c640 BLOCKED result remains separately retained.

## Measured evidence

- Independent TLS checks found backend and frontend HTTP 200 on the exact SHA; remote main matched. The latest main CI and explicit Ops QA-only activation were complete.
- Ordinary SID auth workflow **51558730372** passed with HTTP 200, one session, final revocation and same-token reuse HTTP 401, and zero fixture business writes. Sanitized artifact SHA-256 `151ee794bd69b2e692437235e5a7e499655deb8ce9d2b6842e2c8b71d3de97fd`.
- Harmless encrypted READ workflow **51559181733** failed. Sanitized artifact SHA-256 `c6016117c8eca02be6884932c8e7f07f462cb0984cf1a2ebcb2fc2c7ed6c4f58`: protected auth HTTP 200; final revocation and reuse HTTP 401; one case planned/attempted, zero completed; `qa_status=INCOMPLETE`; no owner-effect after snapshot. The encrypted answer file is empty. Fixed diagnostic: `phase=terminal_evidence`, `exception_class=ValueError`, `error_category=qa_read_runner_unavailable`; no cleanup diagnostic.
- Both fixture action and safe-execution flags were false. No protected identity, key, manifest, run ID, source row or answer is reproduced here.

## Control-flow boundary and uncertainty

The recorded `terminal_evidence` phase is entered only after [run_cases](/Users/gvangalen/.codex/worktrees/cfo-qa-read-diagnostic-evidence-20261224/fomoofficer/backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py:3684) receives POST HTTP 200 with a run ID and `observe_terminal` returns a terminal status. Thus the new 33ea attempt reached a product run and terminal observation. The phase does **not** prove GET/SSE equality or the final answer because the callback failed before its encrypted evidence and completed case row were saved.

The [callback](/Users/gvangalen/.codex/worktrees/cfo-qa-read-diagnostic-evidence-20261224/fomoofficer/backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py:5542) includes both owner-bound trace retrieval and `EncryptedReadEvidence.append` privacy/transport/serialization/encryption. The fixed `ValueError` class is not the profile's `ReadCoachEvidenceError` subclass. Several public-code operations within the callback can throw a plain `ValueError`; the sanitized artifact does not locate which. No live root cause is asserted. For the older c640 attempt, POST dispatch remains unknown because it had no phase witness.

QA stopped before the full matrix. There was no selected retry, manual API/token bypass, fixture refresh, protected disclosure or QA product mutation. The approved read-only profile needs a source-level repair supported by local producer-shaped tests, independent review and a new exact deployment before another protected handoff. No content pass is inferred from this run.
