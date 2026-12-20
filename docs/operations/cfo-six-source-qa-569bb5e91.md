# Independent source QA: 569bb5e91

## Verdict

**NO_BLOCKER_SOURCE / SCOPED_CLEARED.** No concrete remaining blocker found in this source delta and the locally exercised six-context boundaries. Not a full backend, provider84, canonical worker, release or live verdict.

Exact clean source: `569bb5e91bd8629fdc284477f39985cd791d9501`, `/Users/gvangalen/.codex/worktrees/cfo-known-context-owner-plan/fomoofficer`. HEAD and clean status independently confirmed before/after checks. Complete source/test increment from `d1227a8f432b56ec7e83f2f87966af881a5bef1d` reviewed. No source/test edits by QA.

Provenance correction: the terminal d122 report was **NOT_ACCEPTED_SOURCE**, with one independently confirmed weekday-plan P2; only the naming/reference portion was cleared. Its final report/checksum and previous failures remain unchanged. This review closes the measured weekday defect on the new SHA; it does not retroactively clear d122.

## Delta assessment

`_workspace_bot_plan_selector` now reuses the already-required owner setup collection. For a weekday-only request without an explicit open-bot reference, it requires one requested day, collection size below the actual200-row SQL cap, valid1..7 integer days on weekly rows, and exactly one matching positive integer setup ID equal to the selected strategy's parent. Duplicate/missing/other-parent matches defer to ordinary resolution. Explicit bot references retain their existing owner lineage and schedule checks.

The repository contract was inspected: `backend/infrastructure/repositories/setup_repository.py:136` applies `LIMIT200`, and `get_user_setups:142` aliases that query. Therefore refusing a result at200 is necessary; a shorter result from this existing unfiltered owner query is not silently treated as a capped window. No additional read tool, action, selector permission or business mutation introduced. The existing owner collection call is reused, not duplicated.

The whole-message affirmative reference grammar is unchanged from d122; every clause must retain its bounded supported meaning before page authority is accepted. The selected-bot, source, pair, partial, valuation and answer verifiers remain mandatory. Seven new weekday-boundary parameters were added; original assertions, including Friday->33 and Monday->None, remain unchanged.

## Independent weekday reproduction

Exact question: `Hoe past mijn vrijdagplan bij de scores en mijn portfolio? Lees alleen.`

Separate synthetic owner fixture: owner7, page `/bot`/BTC/bot129, actual owner resolver chain bot129 -> strategy21 -> setup19 `Alpha`. The Friday day code was obtained from `_WEEKDAY_REFERENCES`. Another owned setup29 `Beta` is varied below. Real selector executed unchanged; only backing repositories/session are in-memory AsyncMocks. No read executor, provider or DB dispatch.

| Independent case | Actual selector | Expected |
| --- | --- | --- |
| Only setup19 weekly Friday | bot129 | bot129 |
| setup19 and setup29 both weekly Friday (exact old defect) | None | None |
| setup19 Friday, setup29 Monday | bot129 | bot129 |
| One matching plan plus199 other rows, total200 | None | None |
| One matching plan plus198 other rows, total199 | bot129 | bot129 |
| Empty owner collection | None | None |
| Another weekly row with missing day | None | None |
| Only the other matching parent29 present | None | None |
| Repeated matching setup19 row | None | None |
| Matching row uses boolean identity | None | None |

Additional independent control: with two Friday plans, append `Mijn BTC-bot zegt dat benchmarkgegevens ontbreken.` The explicit owned page-bot scope still returns bot129 through its existing lineage, rather than incorrectly imposing global weekday uniqueness on an explicitly bot-bound request.

## Retained boundaries

Independently re-executed complete FrontDoor-to-minimal cases for later unquoted/quoted unknown names, supported open bot, missing selected read and partial selected read. Unknown names return `clarification_required / turn_contract_mismatch`, no selected supplement, and the directed question about the supplied name/description rather than page129. The supported unbound bot remains separately labelled with its own hold; EUR score41.7 is not declared its trading pair. Missing/partial reads retain known EUR facts, do not invent the selected decision, keep partial metadata and the once-per-turn read constraint. Original no-action assertions pass.

Repeated unavailable/partial/stale bot valuation while account availability remains true: each refuses verified EUR8 position value, preserves registered EUR10 separately and remains clarification-required. No original-purchase or historical-order link inferred.

Matrix deep-comparison with deployed baseline `2157f7841401af9aa50a8ddd0498a46260ebf75c`: first39 journeys and every non-journey policy/rubric field are equal. Current45-journey/84-turn scope retained. No original case, threshold or assertion removal found in this increment.

## Tests and checksums

Independent eight-module run: **1,503 passed,326 warnings,80.54s,exit0**, no skips/failures. Existing modules under `backend/fomoofficer-backend/backend/tests/`: `test_cfo_live_partial_context_regressions.py`, `test_cfo_partial_context_boundaries.py`, `test_cfo_account_and_score_read_scope.py`, `test_finn_plan_design_context.py`, `test_finn_v2_source_moment_partial.py`, `test_finn_guided_read_recovery.py`, `test_finn_v2_responses_tool_runtime.py`, `test_finn_cfo_read_context.py`.

Command: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` with those eight paths.

- Log `/tmp/cfo-six-source-qa-569bb-focused.log`: SHA256 `2efe217d0a5cf24f01107f54df99754a7bb180c4968e19a21e72d5fd141a6697`.
- Boundary test file: SHA256 `6e3722aa9340495418f00afcd8217a64b4660108e603d466482a0daa0eeda905`.
- Six-context regression file: SHA256 `82c859fb0c68b5bbeb03b2bdcf9a850c8be6e5d1036a90f424d3a7cd3eb5b3bd`.

## Limits

Local source/controller evidence only. No ordinary/protected business mutations, production access, real provider calls, browser/auth/transport operation, persisted-conversation or cursor attestation. Earlier baseline-red counts cover their pinned test revision, not every later-added parameter. Previous failed reports remain intact; B34 remains UNVERIFIED.

Residual risk: the deliberately finite language grammar can send unfamiliar valid formulations through ordinary resolution, whose actual usefulness and completed source/persistence behavior need fresh complete runtime evidence. Full backend, complete canonical worker and all provider84 content on the final exact source remain required, followed separately by CI/deployment identity and an explicitly activated independent live goal. This scoped clearance waives none of those gates.
