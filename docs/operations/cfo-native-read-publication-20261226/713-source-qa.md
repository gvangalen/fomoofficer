# Independent QA: 713c8b412d8bd2c6c1cfd33897bf859c44f5bcdc

Scope: read-only source and test review. No provider, browser, protected fixture or production calls. Worktree clean at exact pin. Independent tests: `test_finn_model_owned_read_boundary.py` 60 passed; the two legacy modules reproduced 1094 passed / 215 failed. The interrupted full backend result is not a gate.

## Source disposition: BLOCKED for full native route

1. The native tool list in `finn_v2_responses_loop.py` retains only `catalog.read_tools`, and `_run_native_read.execute` refuses `evaluation_operation_id`. The still-present READ tool descriptions in `finn_v2_responses_tool_catalog.py` instruct Main to call `evaluate_plan` for suitability (around lines 230, 290). A genuine deterministic EVAL calculation therefore has no available tool, though the user retained hard calculations. Conversational evaluation wording alone does not require EVAL; the actual deterministic capability must be coherent without a phrase router. This applies to 26 failing nodes whose names contain evaluation/evaluator/evaluate_plan, with overlap with old forced-source assertions.
2. `_native_read_public_text` rejects final text based solely on a first-paragraph prefix such as `Analysis:`. The final SDK message is already separated from reasoning. This is a content-based publication veto that can reject ordinary visible prose and conflicts with the user's unchanged Main publication contract, unless an independently proved privacy boundary is supplied. It neither rewrites nor certifies the answer, but it does suppress it.
3. `get_decision_history` still describes `decision_at_amsterdam` as a clock to state even where the producer marks zone unverified. This is a known source-guidance quality risk (previous own Q1), not a demonstrated wrong-owner DTO at this pin. The native route's unverified label does not make a false CET claim correct.

## Boundaries supported by source and focused checks

- Early route checks server-side READ/evaluate polarity, explicit mutation, pending operation, open proposal/revision and guided state. Native SDK tools are catalog READ only. Terminal rechecks owner run/conversation, no pending proposal, trace and text hash; public `verifier_status=not_run`, `answer_boundary=model_owned_read_unverified`.
- Source binder preserves null owner-wide inventory/portfolio selectors; collection/member selectors remain model choices. It binds exact current single asset/pair and explicit environment on supported tools. Portfolio rows gain `aggregate_scope=asset_filtered|owner_environment`, preventing an asset-filtered total from masquerading as an account total when interpreted correctly.
- Prior subject use requires owner/run/conversation stamps and a fresh owner read. Tests cover stale/foreign stamps, though the unit fake does not prove a real persisted reopen. The genuine runtime must preserve same-owner continuation and never accept prior prose/ID as current facts.
- `shadow_read_quality` is a private bounded signal; the old 99-vs-55 witness remains published unchanged and red for QA. Transport acceptance never implies factual correctness.

## Legacy failure migration inventory

Exact two-module log SHA256 29b8a855f6bbe0d95d416f2a2cef5537870c7eec7f267ce3255a9b9311251d58. Independent rerun yielded the same 1094/215. Counts below are overlapping families, not a partition:

- 32 failures first assert `tool_choice='auto'` versus one forced tool; one more expects `required_read_tool_name`. Those are old source-selection controls. Examples: closed-trade dossier 9, broad setup comparison 12, new read subject 8. Keep tests as explicitly legacy mode only if that path remains reachable. Add native tests for real selected tool, result scope and answer quality; never count legacy-only success as native acceptance.
- 26 evaluation/evaluator/evaluate_plan-named failures include genuine deterministic calculation-capability coverage. Do not blanket migrate them to a prose-only path. Source/action calculation and exact owner/pair/mode requirements persist.
- 18 mixed bot/position cases, 9 bot-decision advice cases and 4 combined Paper cash cases mostly require previous server-bundled reads. A model omitting a needed read is QA Step 2. A returned DTO violating a validated owner/pair/mode selector, or an asset-filtered cash sum labeled owner-wide, is a hard source failure. Existing four cash cases demonstrate 9599.97 filtered vs 10005.45 account-wide; the new `aggregate_scope` needs native result assertions.
- Prior-reference and continuation failures around tool-runtime lines 2454, 2500, 14800, 20214, 20499 and foundation line 213 need fresh same-owner stamped positive plus stale/foreign and reopened negatives. The old mocks often omit new stamps and cannot prove a leak or justify dropping continuity.
- Old action negatives `test_read_only_inventory_rejects_unexpected_proposal_call` and `test_model_led_read_question_cannot_start_a_select_asset_proposal` now fail because fake SDK returns an unoffered proposal and native admission stops, rather than performing the old retry. Preserve the no-write invariant with a native negative and test terminal behavior; do not require the former retry format. `test_read_only_coach_questions_cannot_be_reaudited_as_mutations` uses an uninitialized `object.__new__` front without `reads` and currently fails before real owner access.
- Many remaining failures are fake provider response exhaustion, changed source breadth or old canned prose. They are not automatically harmless. Review each old assertion before migration; keep factual falsehood witnesses red in independent content scoring.

The interrupted full backend at 3864 passed / 160 failed / 40 skipped additionally exposes other migration modules: `test_finn_personal_coaching_context.py` 52, `test_cfo_plan_source_reason.py` 22, `test_cfo_unique_held_inventory.py` 20, `test_finn_personal_asset_outlook.py` 13, `test_cfo_position_plan_parent.py` 11. It is not a completed full-suite gate.

## Provider diagnostic

Do not treat 713 as source-clear or acceptance. A frozen own synthetic three-turn provider probe can be diagnostic after the EVAL capability and final-text veto contract are resolved and Security has cleared pre-execution. Score all three answers separately; retain every old content negative and the 215/160 test failures as evidence until mapped.
