# Independent exact source QA: 7b9895777

Terminal verdict: **NOT_ACCEPTED_SOURCE**. Independent remaining P2: the same decision's supported timestamp representations/producer precision can be misclassified as source contradiction, replacing valid current coaching with a generic relationship question. A separate exclusion-scoping P2 was disclosed by Security/Build and remains unwaived on this pin.

Exact clean pin `7b98957776277322691bbf68cbea70280b242d1a`, `/Users/gvangalen/.codex/worktrees/cfo-known-context-coherent-observations/fomoofficer`, inspected after intermediate2a35bc106. The2a..7b runtime increment changes repeated direct-node scoping only; same-ID decision comparison is unchanged. No later author/Architecture correction is included in this verdict.

## P2: same-ID decision consistency compares raw serialization, not source time

`backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1649-1658` stores every supplied decision field including decision_at as `(type(value), value)`. Equal instants encoded differently, or the same underlying source timestamp represented at the two existing producer precisions, become saved_decision_state.

This is not only arbitrary input formatting:

- `finn_v2_tool_adapters/display_source_moment.py:7` explicitly presents DB source moments as UTC **without subseconds**. Its datetime branch normalizes timezone and replaces microsecond with0.
- `finn_v2_tool_adapters/bot_tool_adapter.py:88` uses that helper for latest_decision.decision_at.
- `finn_v2_tool_adapters/review_tool_adapter.py` supplies history decision_at using `_utc_instant(...).isoformat()` (including paths around519/585), retaining source subseconds.

Thus the new comparator can accuse these two supported views of contradicting one another even when both were projected from ONE DB timestamp and the bot/decision IDs agree. A timestamp field with intentionally lower precision cannot prove a subsecond disagreement it does not expose.

### Independent exact-pin full-controller repro

Existing public synthetic fixture: `backend/fomoofficer-backend/backend/tests/fixtures/cfo_generic_owner_covering_read_context.json`; same coherent parent17241/strategy12602/Paperbot8283/AAPL/USD, decision2627/hold, current50/band90-100. All owner, parent, pair, market, action, saved reason, inventory, position and contract fields remain unchanged.

1. Define one raw source `datetime(2026,12,20,12,1,32,123456,tzinfo=timezone.utc)`.
2. Derive status value with actual `display_source_moment(raw).isoformat()` -> `2026-12-20T12:01:32+00:00`.
3. Derive history value with actual `ReviewToolAdapter._utc_instant(raw).isoformat()` -> `2026-12-20T12:01:32.123456+00:00`.
4. Deep-copy trace. For EVERY read_bot_status.latest_decision use the first value, and for EVERY read_review_history.latest_bot_decisions entry use the second. Keep SAME bot8283 and decision2627, no newly invented event or source authority.
5. Prepared nl/proposal_analysisNone/previous_responseNone/uses_previous_responseFalse; original fixture question/contract and draft `Ik kan dit nog niet onderbouwen met betrouwbare gegevens.` Invoke actual `_minimal_read_answer` owner7/conversationqa-7b-precision/EuropeAmsterdam, no inner-verifier stub.

Actual current_owner_source_conflicts={saved_decision_state}, answerclarification_required/reasoncurrent_owner_sources_conflict. It starts `De gelezen plan- en botgegevens spreken elkaar tegen.`, retains independent setup/score/value facts, then says the relationship is not proved and asks to recheck the plan-bot coupling. The coherent original control completes current coaching. There is no actual contradiction in the derived producer observations; the useful hold/reason/current-parent explanation is lost due to representation alone.

| Source-time variant, same bot/decision | Conflict detector | Full controller |
| --- | --- | --- |
| Original identical seconds |empty|completed/reasonNone |
| Same raw timestamp through actual status/history helpers |saved_decision_state|conflict clarification |
| History12:01:32Z versus status12:01:32+00:00 |saved_decision_state|conflict clarification |
| History13:01:32+01:00 versus status12:01:32+00:00, intermediate repeat |saved_decision_state|conflict clarification |
| Genuine history13:01:32+00:00 versus status12:01:32+00:00 |saved_decision_state|conflict clarification, correctly rejected |

The source-clock verifier independently accepts `Het opgeslagen hold-besluit is van 2026-12-20 13:01:32 CET.` against the same producer-precision and equivalent-offset sources at stated-second precision. This is not a request to weaken the real hour/date/pair/owner checks or ignore changed action/reason under one ID. Compare temporal evidence according to its supported instant/precision, preserving real same-event contradiction checks. No production occurrence, DB query or provider acceptance is inferred from this pure-producer/whole-controller repro.

## Separate known exclusion-scoping P2

During final review Build disclosed Security's case: original AAPL fixture plus two unrelated BTC setup999 rows differingdca_day have no AAPL conflict; adding explicit `Niet BTC/EUR, lees alleen.` makes the graph treat the excluded base as requested and return direct_node_repeated/direct_setup_absent. The shared graph still uses all catalog mentions at relevant scope boundaries. This disclosure is retained as a known unwaived blocker, **not counted as a duplicate independent QA execution**. A later positive/exclusion-aware scoping repair was announced in another tree and is not accepted here.

The independent timestamp P2 above is distinct and remains with or without the excluded-asset text.

## Earlier graph families and scoped UX limit

The new336-test original/module slice includes and passes the retained controls for combined foreign setup/strategy999/999, complete/incomplete/count-invalid inventory authority, repeated same-ID configuration, initial omission followed by different known values, supplied empty/replaced/changed nested children, direct state/decision differences, reordered/equal positive observations, legacy nullable market and unknown-name clarifications. No old assertion was edited or weakened by QA. Distinct decision IDs are not collapsed into a single conflicting event.

The introduced unrelated-SOL repeat case was independently rerun on7b: AAPL publicfixture unchanged; append two read_active_setup rows with symbolSOL/pairSOL/EUR/market229/setup999/nameUnrelated SOL setup/dca_day1 and2. Actual conflict setempty; full controllerclarification_required/coach_source_incomplete, no SOL text leak. It retains AAPL setup and current50/source facts, then the existing generic source-choice question. This verifies the narrowly introduced false-conflict fix, **not** completed generic coaching for arbitrary mixed extra sources. The remaining synthetic selector UX limit is explicitly recorded, not silently counted as general conversation acceptance. If a later agreed real-provider case exhibits an unnecessary question with sufficient current proof, it still requires its own normal rubric adjudication.

## Independent validation

Exact venv `/tmp/cfo-integrated-validation-venv/bin/python`, PYTHONPATH=backend/fomoofficer-backend:

- Seven COMPLETE modules: **336 passed,103 warnings,28.26s,exit0**, no skips/fails: owner_inventory_coverage, public_wrong_zone_answers, parent_identity_and_fill_clocks, runtime_parent_regressions, live_partial_context_regressions, account_required_reads, account_held_plan_context.
- Historical-week/public-wrong-zone/parent-fill slice: **96 passed,103 warnings,11.30s,exit0**. Overlaps the first slice; not432 unique tests.
- Additional direct in-memory source/controller producer-precision/equivalent-encoding/genuine-hour controls and unrelated-SOL scoping probe above.
- Intermediate2a run335passed is recorded separately in `/tmp/cfo-six-source-qa-2a35bc106.md`, not added to final counts or transferred as7b runtime evidence.
- Original authored19-test checksum remains `073a19a23e0b08fff1a8d8285b64e94add69187cece6b44221aa97a06d9816f9`.

No additional concrete measured blocker was established in this review beyond the temporal false-conflict and separately disclosed excluded-asset scoping issue. No universal questions/serialization support claim. Full new backend/worker and the required full84 real-provider review remain independent gates; positive local slices do not clear these findings.

## Preservation and limits

Application/test HEAD and clean worktree verified at review boundaries. No product/test/assertion/rubric/artifact changes, ordinary fixture writes, provider/DB/protected/production calls, new agents, business actions or deployment by QA. Only existing public synthetic copies, pure producer functions, local tests and /tmp reports.

All preceding NOT reports remain unchanged. Previously accepted focused12 reports remain bounded to their measured ordinary answers. No7b full84/content, cursor/persisted-focus, release, CI/deploy/public identity or official live verdict is issued. Later author fixes must receive exact-pin review and fresh agreed runtime evidence; they cannot retroactively pass this pin.
