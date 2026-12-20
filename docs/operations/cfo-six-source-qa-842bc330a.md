# Incremental source QA: 842bc330a

Verdict: NOT_ACCEPTED_SOURCE. One P2: forced source-only rejection can return an empty visible answer when typed recovery is inapplicable or has no matching subject facts.

Exact clean pin: 842bc330ae76550f1922f027fafb8618b3e8682b. Worktree: /Users/gvangalen/.codex/worktrees/cfo-known-context-fill-clock-zones/fomoofficer. HEAD/clean status verified before and after read-only validation. Incremental comparison: d69953ff15543c399618a66f52da0428301f9699..842bc330a. No product/test files changed by QA.

## P2: blank answer after the new forced source-only transition

Locations: backend/fomoofficer-backend/backend/services/finn_v2_run_service.py:2290, :2338 and :2367. The new transition replaces a completed result with FinnResponsesVerifiedAnswer('unavailable', '', 'source_moment_conflicts_with_source', current). The existing recovery then returns that object unchanged for non-NL locale, or when known_read_facts yields no matching supported facts. finalize does not supply a nonempty safe response for unavailable results.

This is not a request to restore unsupported model execution prose. The safe failure mode must provide a nonempty qualified clarification/unavailable explanation, preserving independently proven facts where supported, without choosing a different subject.

### Whole-controller witnesses

All witnesses use the existing public synthetic case historical_link_paper_ledger_clock in tests/fixtures/cfo_wrong_zone_public_answers.json and retain its complete tool_trace. That trace has bot 10303/fill 176 with ledger executed_at=2026-11-27T09:09:17+00:00 and separate record time 2026-12-20T16:12:58.345711+00:00. No DB, provider, dispatch or persistence is involved.

Construct prepared_read(question, raw_answer, case['tool_trace']) from test_cfo_runtime_parent_regressions, assign prepared.locale as shown, then call _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7, conversation_id='qa-pure-842', user_time_zone='Europe/Amsterdam').

| Locale | Question | Proposed model answer | Actual final status/reason/text |
| --- | --- | --- | --- |
| en | When was the transaction of bot 10303 executed? Read only. | The transaction occurred at noon. | unavailable / source_moment_conflicts_with_source / empty string |
| de | Wann wurde die Transaktion von Bot 10303 ausgeführt? Nur lesen. | Die Transaktion fand mittags statt. | unavailable / source_moment_conflicts_with_source / empty string |
| nl | Wanneer werd de transactie van bot 999 uitgevoerd? Lees alleen. | Dat gebeurde rond het middaguur. | unavailable / source_moment_conflicts_with_source / empty string |

The Dutch bot999 witness intentionally has no matching fill for the requested bot: bot10303 facts must not be borrowed. _checked_minimal_read_answer returns completed with the raw text; the new outer transition removes it, but the missing-facts path supplies nothing. This demonstrates the blank-answer defect independently of multilingual support assumptions.

The exact EN/DE calls on clean d699 return completed/raw noon text. Those were unsafe, so their previous acceptance is not a positive control; the comparison merely attributes the new empty-result path to this change. A Dutch same-bot question returns a nonempty typed clarification, as intended.

Acceptance criteria: when the new boundary forces rejection, every exit must retain a nonempty safe user-facing explanation/question, including unsupported locale and no matching own-source facts. Do not waive action, identity, timezone or turn-contract checks to obtain text; do not authorize a sibling/foreign bot's fill.

## Passing Independent Validation

240 passed, 102 warnings, 17.45 seconds, exit 0. Validation venv /tmp/cfo-integrated-validation-venv/bin/python; PYTHONDONTWRITEBYTECODE=1; PYTHONPATH=backend/fomoofficer-backend; pytest -q -p no:cacheprovider --disable-warnings on six complete modules:

- test_cfo_parent_identity_and_fill_clocks.py
- test_cfo_public_wrong_zone_answers.py
- test_finn_v2_source_moment_claims.py
- test_finn_v2_source_moment_partial.py
- test_finn_v2_historical_week_runtime.py
- test_cfo_partial_context_boundaries.py

Nine additional whole-controller same-bot probes all safely replace free prose: ISO Z, ISO +00:00 with T and space, GMT, bare Z, +0000, plain HH:MM:SS, natural-language midday, and a time equal to the record clock. Each becomes clarification_required with correct 2026-11-27 10:09:17 CET event, planned proposal status, value EUR8, registered cost EUR10 and explicit absence of a stored decision link. The proposed raw sentence is not retained. The record timestamp remains separately labelled; original timezone convention is qualified, not attested as an exchange clock.

Four placeholder controls: both exact placeholder strings under a same-bot event question and a factual-score question retain reason source_answer_unavailable and nonempty output. They are not relabelled completed by this change. Two event controls recover the typed correct event; two score controls remain nonempty unavailable without adding unrelated event facts.

## Source Assessment And Limits

The format-independent outer transition closes the demonstrated d699 delivery bypass for the tested Dutch same-bot reads; _CLOCK_SHAPE is only a fail-closed trigger, not a source attestation. The trigger is limited to no proposal_analysis, free_text answer_kind, read/evaluate, no execution intent and no mutation-bearing clause, with a completed read_review_history.paper_fills observation. The source-only body comes from existing known_read_facts and supported checks, not edited model prose. Existing cost/score/source/entity/profile/price/amount/currency checks, turn-contract gap recording, final graph checks and persistent clarification text handling remain in the path. This review did not execute an action or a protected workflow to test those structural boundaries.

The new source-only contract is conservative: even a truthful completed free answer with relevant fills is redirected to partial-source handling. This is not universal historical-answer completeness or full conversation acceptance. It must not be counted as release clearance while the blank-result P2 remains.

No broad backend, worker, real-provider, production, protected, CI or deployment gates run by QA here. The author 940-test result is not substituted for this independent slice. The create_setup continuation P2 is outside this clock pin and remains separately gated. Original d40 ALL84 raw grades and independent NOT_ACCEPTED_LOCAL 83/84, a237/d699 source failures, original action gate failure, matrix and rubric remain unchanged.
