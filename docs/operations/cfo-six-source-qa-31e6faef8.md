# Independent exact source QA: 31e6faef8

Terminal verdict: **NOT_ACCEPTED_SOURCE**. The positive/exclusion-aware current-graph change has no independently established new blocker in this increment, but the previously measured producer-clock false conflict remains on the exact new source.

Exact clean pin `31e6faef8c6e685f2a3aee7ab05fa6a0dc6518a3`, `/Users/gvangalen/.codex/worktrees/cfo-known-context-positive-source/fomoofficer`, increment from7b9895777. No source/test/assertion/rubric edits by QA; all earlier NOT reports remain unchanged.

## P2 retained: same decision, compatible producer precision, false conflict

`finn_v2_guided_read_scope.py` same-ID decision comparison around1649-1658 is unchanged by this pin. It compares `(type(value), value)` for decision_at and therefore classifies supported differing time representation/precision as saved_decision_state. The three positive-scope changes cannot clear this separate source-temporality defect.

Independent exact-pin pure-producer/whole-controller reproduction:

1. Load existing public `cfo_generic_owner_covering_read_context.json`; keep original question/contract, owner7, parent17241/strategy12602/Paperbot8283/decision2627/AAPL/USD,50/band90-100 and all fields unchanged except the two derived decision timestamp views.
2. One raw timestamp: `datetime(2026,12,20,12,1,32,123456,tzinfo=timezone.utc)`.
3. Use actual status producer helper `display_source_moment(raw)` and actual read-executor serializer `to_json_safe({'decision_at': ...})`: result `2026-12-20T12:01:32+00:00`. The status helper deliberately drops subseconds.
4. Use actual history helper `ReviewToolAdapter._utc_instant(raw).isoformat()` through the SAME serializer: result `2026-12-20T12:01:32.123456+00:00`.
5. Deep-copy fixture trace. Set every read_bot_status.latest_decision.decision_at to the status view and every read_review_history.latest_bot_decisions entry's decision_at to the history view. Same bot/decision ID, action/reason, owner, market, setup, inventory, value and clocks otherwise retained.
6. Prepared nl/proposal_analysisNone/previous_responseNone/uses_previous_responseFalse, draft `Ik kan dit nog niet onderbouwen met betrouwbare gegevens.` Real `_minimal_read_answer`, owner7/conversationqa-31-source-precision/EuropeAmsterdam, no inner-verifier stub.

Actual: current_owner_source_conflicts={saved_decision_state}; controller **clarification_required / current_owner_sources_conflict**. It falsely says read plan/bot facts contradict, drops the already supported joined current coaching and asks to recheck the relationship. Original coherent seconds fixture: no conflict, completed/reasonNone.

This is not a request to accept a wrong hour/date, discard legacy timezone qualifiers, equate different decisions or ignore changed action/reason. Both view values are produced from ONE original source timestamp by the two current producer functions. The existing source-clock verifier accepts the matching stated-second clock. The7b exact-pin controls also demonstrate Z/+00:00 and offset equivalence false positives, while a genuine one-hour difference is correctly rejected. Full repro/observed output is retained at `/tmp/cfo-six-source-qa-7b9895777.md`; the primary actual-producer witness and serializer were independently repeated here.

The status adapter uses display_source_moment for decision_at (`finn_v2_tool_adapters/bot_tool_adapter.py:88`); the review adapter emits _utc_instant(...).isoformat(), preserving subseconds. The read executor uses to_json_safe for actual evidence, and that serializer does not restore lost precision. No real DB query, provider call or production occurrence is claimed. This is a legitimate producer-seam functional defect under the ordinary public fixture question, not an unrestricted new natural-language feature request.

## Positive-scope increment assessed separately

The reviewed delta replaces all catalog mentions with existing positive_catalog_symbol_mentions in `_current_question_source_rows`, conflict_safe_read_evidence and direct-node/absence relevance. It retains existing pair-negation grammar rather than adding an independent per-asset selector. The new original-style public controller test excludes BTC/EUR while two unrelated BTC setup999 rows disagree on dca_day; it asserts no current_owner_sources_conflict and no excluded BTC fact leakage. That test passed in the full module below.

This closes the separately disclosed7b excluded-asset scoping variant in the tested bounded scope. It does not provide a universal question parser or imply completed coaching for arbitrary mixed source traces. The earlier synthetic unchanged AAPL plus unrelated duplicate SOL setup observation remains an explicitly bounded UX limit: no introduced false-conflict/no SOL leak, but existing ordinary source-choice clarification. Such a future actual provider case is still graded normally; no rubric waiver or completed-coaching claim is made for it.

## Independent regression coverage

Exact venv `/tmp/cfo-integrated-validation-venv/bin/python`, PYTHONPATH=backend/fomoofficer-backend, seven COMPLETE modules: owner_inventory_coverage, public_wrong_zone_answers, parent_identity_and_fill_clocks, runtime_parent_regressions, live_partial_context_regressions, account_required_reads, account_held_plan_context.

Result: **337 passed,103 warnings,27.80s,exit0**, no skips/fails. This includes all previously reported single/combined foreign identities, complete/incomplete/count-invalid inventory authority, repeated same-ID configuration and initial-omission controls, nested bot/strategy absence/state/name/mode/quote controls, generic actor ambiguity and positive reordered/equal/nullable/unknown-name controls. The new semantic timestamp precision witness is an additional independent probe not present in that passing suite.

The96-test historical/clock slice was measured on the immediately preceding7b with unchanged relevant code; it is not relabelled as a new31 run or added to337. Full backend/worker runtime gates remain Build's independent measurements, not inferred from this source slice. Original authored19-test file remains unchanged, SHA256 `073a19a23e0b08fff1a8d8285b64e94add69187cece6b44221aa97a06d9816f9`.

## Limits

No additional concrete measured blocker was established in this narrow positive-scope increment beyond the retained timestamp P2. No new31 real-provider/focused/full84, stored cursor/focus, CI/deploy/public identity or official live verdict is issued. Sourceclearance is still withheld; all prior failed verdicts and scoped focused12 acceptances remain separate.

Application/test HEAD and clean worktree verified. No shared/runtime/production DB access or business-fixture writes, provider/protected calls, new agents, business actions, deployment, source/test/assertion/rubric/artifact modifications by QA. Only existing isolated local regression tests, public in-memory synthetic copies, pure producer/serializer functions and /tmp reporting were used. Later time-normalization or source-author corrections need their own immutable review and fresh agreed runtime evidence.
