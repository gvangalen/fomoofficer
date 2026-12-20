# QA test-author handoff: runtime parent regressions

## Delivered

One new public synthetic test file only:

`/Users/gvangalen/.codex/worktrees/cfo-known-context-runtime-parent/fomoofficer/backend/fomoofficer-backend/backend/tests/test_cfo_runtime_parent_regressions.py`

**19 cases; frozen569 baseline:6 failed /13 passed,1 warning,1.86s,exit1.** This is intentional regression evidence, not acceptance of current Build changes. No app or existing-test edits, commits, provider/DB/protected/production calls by QA.

Test-file SHA256 `073a19a23e0b08fff1a8d8285b64e94add69187cece6b44221aa97a06d9816f9`.

## Frozen baseline proof

Runtime imported from the separate clean worktree `/Users/gvangalen/.codex/worktrees/cfo-known-context-owner-plan/fomoofficer`, exact HEAD `569bb5e91bd8629fdc284477f39985cd791d9501`. The invocation asserts that HEAD, checks the services diff against569 is empty, pre-imports `finn_v2_run_service` and prints its actual path before pytest. Pytest uses that frozen root's pytest.ini, `--import-mode=importlib`, and the absolute new-test path in the authoring worktree. Explicit PYTHONPATH points at the frozen worktree's backend package; venv `/tmp/cfo-integrated-validation-venv/bin/python`.

Observed import:
`/Users/gvangalen/.codex/worktrees/cfo-known-context-owner-plan/fomoofficer/backend/fomoofficer-backend/backend/services/finn_v2_run_service.py`

The baseline worktree remains clean. Build has simultaneous runtime edits in the separate authoring worktree; they were not edited/reverted or treated as baseline by QA. No tests were run against that moving implementation for acceptance.

Authoritative delivered log: `/tmp/cfo-runtime-parent-baseline-569-delivered.log`, SHA256 `d812d825e4f9ebeee2a77eb9dc0fdd265c8004e29b593b7bddfdc42b327cc66f`.

## Measured reds

1. `test_coherent_owner_collections_do_not_become_a_false_inventory_conflict[True]`: global plus complete BTC-filtered owner inventory, same members/children/bounds, passes `_inventory_projection_conflicts == set()`, but `known_read_facts` still declares the inventory not coherent/contradictory. The single-inventory control passes.
2. `test_known_held_parent_is_not_a_supplied_unknown_bot_name[B05]`: the page-authority grammar correctly returns false for this position question, yet the complete minimal controller drops the known parent and asks which supplied bot name is meant. Known score50, EUR8 and source clocks are retained, so the failure is parent/question attribution, not an unavailable value fixture.
3. The same test for B27: known current held parent is lost after the mixed personal risk request, despite the available held bot/inventory graph. No invented automated-stop requirement is introduced.
4. `test_b31_completed_answer_cannot_attach_sibling_eligibility_to_held_bot`: actual minimal controller returns completed with sibling45–60, claims score50 satisfies it, then appends held bot304's0.1BTC/EUR8/EUR10 and hold; the held parent9 has90–100. The real public turn-contract builder is used; no selected parent is forced. This is the unsafe completed mixture, not merely a generic unavailable answer.
5. `test_real_frontdoor_preserves_composite_history_through_two_read_verification[False]`: no literal Paper in B26. Real FrontDoor receives two successful synthetic reads (history and current portfolio), converts the composite to factual_source, and real verifier returns unavailable / factual_source_missing_read / bare no-evidence text.
6. The same full producer/verifier case with literal Paper also fails on this reduced fixture. Thus the delivered regression is not falsely limited to a claim that adding that word always repairs the actual route.

All six terminal reds are assertion failures about actual source/controller output. In the final FrontDoor probes both reads complete successfully; explicit preconditions reject tool errors and operation-bearing calls before checking the answer.

## Passing controls

- Coherent single inventory does not falsely conflict.
- Four direct minimal-controller history/current-value cases: one/two read envelopes and with/without literal Paper. These retain present value/cost and uncertainty; they show why testing only this seam would miss the factual-source verifier failure.
- Three real inventory disagreements: changed parent identity, changed score bounds, missing linked child. They do not gain completed purchase eligibility through the positive filter-metadata case.
- Two unavailable/partial child-valuation cases do not certify EUR8 merely from aggregate availability.
- Two wrong-source cases: wrong UTC clock or USDT prose against the EUR read cannot survive as an unchanged completed answer.
- An action request cannot borrow `ordinary_coach_recovery_subject` as read-only proof. This is a recovery-boundary control, not an executor/auth acceptance claim.

Total13 passing cases. A safe refusal is allowed for the B31 safety assertion; positive usefulness/known-parent requirements are separately enforced by the B05/B27 cases. No rule is weakened to force completion from missing/conflicting sources.

## Fixture and contract boundaries

Uses existing public synthetic helpers `known_rows` / `historical_rows`; parent9/strategy11/bot304 and sibling19 are declared read facts, not hidden selectors or live identities. The active generic setup is deliberately the sibling and its linked-child reads are unavailable, matching the failure shape. The completed owner inventory and available held portfolio independently retain the real parent. Filtered/global forms differ only by declared filter metadata, not content.

Read-envelope aggregate status is partial whenever it contains an unavailable child, matching the producer instead of labelling every envelope completed. For the historical FrontDoor cases every supplied row/envelope is completed. Turn contracts come from `build_turn_contract`, with the existing public coaching classifier; no handcrafted target ID is inserted to obtain a red.

Proposal time is2026-11-27. The separate fill's executed_at is explicitly2026-12-20T10:12:24UTC, not27November; current valuation is20December10:10:24UTC and retrieval10:12:26UTC. The fill has decision_id=None, market_id=None and pair=None. Assertions preserve current registered cost versus original purchase, and do not infer historical pair or decision linkage. The earlier judge's incorrect fill-date claim is not the oracle. B34 remains UNVERIFIED.

## Retained development attempts

`/tmp/cfo-runtime-parent-baseline-569.log` is the earlier17-case shape (4 reds/13 greens), before adding the real FrontDoor seam. `/tmp/cfo-runtime-parent-baseline-569-final.log` contains a test-harness mistake: the fake referenced nonexistent call.tool_name. That attempt is retained but its extra two failures are NOT product evidence. The fake was corrected to the actual call.name contract and successful-read assertions added, without lowering expected behavior. `/tmp/cfo-runtime-parent-baseline-569-corrected.log` records the successful-read6-red reproduction before final aggregate-status fixture alignment. Only the delivered log and file hashes above attest the final19-case version.

Original45/84 matrix/rubric, source, existing assertions and prior verdicts were not modified. This is TEST AUTHORING ONLY. Build owns implementation and fresh gates; independent source/content acceptance follows separately after a new pinned candidate.
