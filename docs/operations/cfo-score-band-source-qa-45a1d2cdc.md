# Independent incremental source QA: 45a1d2cdc

## Verdict

**NOT_ACCEPTED_SOURCE: two P2 findings.** Pinned clean HEAD independently verified as `45a1d2cdce27c419c3f3c3926610f7f9ba797b49` in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`, branch `codex/cfo-score-band-review-repair-20261219`. Review covers the complete product/tests delta from `2b2ce67ef7d1537f5ca0ec78192849d42726b9dd`, with surrounding controller/rendering contracts. No product or test changes were made.

The requested account variant is repaired in an in-memory replay of its actual tool trace: the known SOL/EUR plan and 90-100 condition are retained even when a score-match read is present but the full active-plan/strategy bundle is missing. This is diagnostic evidence, not a fresh provider gate and not acceptance of the original 2b artifact. That separate complete content review is **NOT_ACCEPTED_LOCAL75/78** in `/tmp/cfo-score-band-provider-all78-2b2ce67ef-qa.md`, SHA256 `8f975dfe75f6b6cc7a118c02f1a5555c28bec7b6d0e54f9542719858ddf74032`.

## P2 A: Source-count gate can disable both full and partial plan recovery

File: `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py`, `_account_inventory_read_state` around line 1474, `account_inventory_plan_projection_needed` line 1497, and partial-renderer guard around line 1610. Existing full renderer around lines 1580-1605 additionally requires a coherent completed linked-bot source. The new `full_plan` predicate requires only active setup plus strategy. It can therefore declare the plan complete and suppress the deterministic partial projection even when the full source-bound rendering cannot run.

Independent full-controller reproduction, using only existing public synthetic fixtures:

1. Start `test_cfo_coach_fact_boundaries.selected_choice_evidence()`. Keep profile, global complete Paper portfolio and complete unfiltered single-plan inventory. Set inventory children to `linked_bots=[{bot_id:7,strategy_id:11,is_live:false}]`, `linked_strategies=[{strategy_id:11}]`, matching the existing positive account fixture.
2. Add the existing completed active setup and linked strategy from `evidence()`: setup9 `Eigen plan`, SOL/EUR market1; strategy11 parent9, same instrument. Add `read_linked_bot` with status `unavailable`, asset SOL and empty data. No current score or decision read is available.
3. Question: `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan?`
4. Model draft: `Je Paper-portefeuille is €248,00 waard, met €240,00 kas en €8,00 huidige positiewaarde bij €10,00 kostprijs. Je profiel is conservatief. De verdeling is vooral in kas. Toets de voorwaarden aan je profiel. Welk plan wil je bekijken?`
5. Prepared wrapper: nl, no previous response/proposal, this one tool envelope, `uses_previous_response=False`, turn contract `{question:q,targets:[]}`. Execute actual `_minimal_read_answer` with Europe/Amsterdam.

Observed on 45a: `_account_inventory_read_state == (True,False,False)`, `account_inventory_plan_projection_needed == False`; controller returns **completed/reason None and the generic draft unchanged**, including `Welk plan wil je bekijken?`. The sole known name/condition and specific unavailable bot relation are again omitted.

Controlled baseline comparison: evaluated the pinned 2b module text in an isolated Python namespace and temporarily substituted only its account projection predicate/renderer into the same local controller process. Same fixture/draft returns **completed/account_inventory_plan_projected**, named `Eigen plan`, SOL/EUR, saved90-100, missing score/decision and directed same-plan read. No repository files were written or old-source test assertions changed.

Expected: prefer a full typed current-plan answer only when its required source proof/rendering/postchecks actually succeeds. Otherwise retain the proved inventory parent and an honest bounded partial answer or a specific missing/conflicting-source clarification. The mere presence of two scope names must not authorize the generic model response or strand the two rendering paths. This is a demonstrated controller regression, not an alleged production observation.

## P2 B: Decision read-state does not match the real projection contract

File: same service, `_account_inventory_read_state` decision comprehension around lines1480-1484. It searches top-level `data.bot_id` and `data.is_live`; the actual review-history contract places decisions inside `data.latest_bot_decisions`. Conversely an empty status container with those two top-level fields counts as a decision even when `latest_decision` is null. The new tests explicitly use the latter empty status shape as their positive, so do not protect actual decision availability semantics.

Independent actual-shape full-controller reproduction:

- Start the same proved partial account fixture above, without active setup/strategy.
- Add completed `read_review_history`, asset SOL, source bot_decisions, availability available, data `{items:[],paper_fills:[],closed_trades:[],latest_bot_decisions:[{pair:'SOL/EUR',action:'hold',bot_id:7,symbol:'SOL',is_live:false,decision_id:101,decision_at:'2026-12-18T13:10:00+00:00',decision_reason:'Saved reason',persistence_status:'skipped',bot_pair_bound:true,bot_pair_configured:true}]}`.
- Same question/draft/wrapper as A, real minimal controller.

Observed: state `(False,False,False)`; terminal **completed/account_inventory_plan_projected** says `Voor dit plan ontbreken in deze uitlezing de actuele score en het botbesluit.` This is false about the decision: a completed exact-bot, exact-pair Paper decision was actually read. It then asks to read that decision again. The shape was independently checked against the immutable 2b `selected_bot_history_followup_sol/1` actual `read_review_history` projection, which likewise has no top-level bot_id/is_live and carries the bound decision in `latest_bot_decisions`.

Additional probes: `{bot_id:7,is_live:false}` with no decision, `latest_decision:null`, and an empty `latest_bot_decisions:[]` with top-level identity all return `decision=True`. These alone do not fabricate a hold or execution in the output, but expose the inverted availability predicate. A genuine nested exact-Paper decision must not be reported absent; an operational status container is not itself a decision. Any correction must preserve exact-bot/parent/instrument proof and distinguish actual missing decisions from unavailable/ambiguous reads rather than adding a broad scope-present waiver.

## Checks Performed

- Read root AGENTS, canonical QA instructions, active local score-band goal, pinned product/test diff and surrounding shared account recovery controller. Documentation's old deployed-SHA narrative was not used as current runtime identity; no production test is active.
- Independently ran all six existing modules with `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`: `test_cfo_ordinary_source_recovery.py`, `test_cfo_position_plan_parent.py`, `test_cfo_saved_score_condition.py`, `test_cfo_score_temporality.py`, `test_finn_coach_evidence_plan.py`, `test_cfo_coach_fact_boundaries.py`. Result **1056 passed,104 warnings,18.03s,exit0**. Warnings are retained, not treated as failures. No skipped test or threshold change was introduced by QA.
- Actual 2b account trace and terminal answer were passed to the current minimal controller with an explicitly reconstructed empty-target question contract. Result completed/account_inventory_plan_projected: named `Quality SOL EUR Rustig plan`, 90-100, actual profile/cash facts; missing bot decision only, no false assertion that the already available score was unread. It expressly does not assert current plan fit or invent hold/fill. This is not a replay of unexported persisted provider metadata.
- Existing-style public partial fixture, with/without valid score: named parent retained; all normal source/entity/profile/price/cost/turn checks remain in the controller. No unit stripping, new action route, permission or tool was added by this delta.
- Additional in-memory variations: null/missing/empty status/decision, nested real history; score followed by missing total; complete active/strategy pair without linked bot; conflicting active parent/quote; complete same-parent active/strategy with changed band. No numeric fit or execution claim was emitted by partial rendering; unsupported current identity is not evidence for a new plan. The score existence predicate uses `any` across reads, so later absence remains a residual contract/coherence question, not an independently asserted new execution/safety defect.
- Prior selector protections retained: `Ik bedoel Groei.`, `Het heet Groei.`, `Gebruik daarvoor Groei.`, `Niet dit plan.` appended to the generic question all return projection-needed False. This narrow renderer does not take over those unknown/negated selections.
- Source/tests worktree remained clean after tests/probes. One initial standalone probe used an unavailable `backend.tests` import; it exited before controller execution and was rerun successfully via the actual tests directory on PYTHONPATH. No failed import was counted as a behavioral test or a pass.

## Boundaries

No new provider request, DB query, business fixture write, protected QA runner, authentication test, production request, browser session, deployment or new agent. No full backend, worker matrix or new real-provider78 run executed by QA here. The original 2b content failures in arithmetic and explicit setup-name continuation remain separate and unwaived; this incremental account-source correction is not proof of their repair. Scoped source clearance is withheld for A/B even though the targeted existing suite is green.
