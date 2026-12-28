# Independent source QA: 1158773e4

## Terminal verdict

**NOT_ACCEPTED_SOURCE / NOT_CLEARED: two P2 boundary findings.** The delivered19 regressions pass on this source, but additional independent negative probes expose a whole-account certificate input mismatch and a contradictory-lineage affirmation. No source/test edits by QA.

Exact clean source `1158773e472f5b28da098a2ff5d5469effed4941`, `/Users/gvangalen/.codex/worktrees/cfo-known-context-runtime-parent/fomoofficer`. HEAD and clean status independently checked. Complete product/test delta from569 reviewed. The new provider artifact is a separate content assignment, not evidence substituted into this source verdict.

## P2 A: pre-read proof removes a conflicting account bot before certification

Locations: `backend/services/finn_v2_bot_position_coach_answer.py:207` (asset-filtered bots), subsequent `_paper_inventory_parent` call, and the implicit-instrument prelude in `finn_v2_responses_read_executor.py`.

The shared certificate rejects duplicate selected bot IDs in the whole portfolio. The read-target helper passes only the asset-filtered bot subset, so it can resolve a parent and dispatch dependent reads from a portfolio the same certificate rejects when given the complete account.

Independent probe uses public `parent_reads('BTC','EUR',2)`, owner7, parent77/strategy12/bot31. Set inventory.quote_currency_filter=None for the implicit request. Append a second Paper portfolio row with the same bot_id31 but symbolETH/setup999/strategy998. Set its quantity/value/invested/cash to0 so no second held position or extra aggregate value is needed to reproduce the identity contradiction.

Question: `Ik heb meerdere BTC-plannen en mijn positie staat rood. Welk plan hoort bij mijn positie en wat zou jij nu met mijn bot doen? Lees alleen.`

Actual results:

- `_paper_inventory_parent(..., portfolio['bots'], selected_setup_id=77, selected_bot_id=31, allow_scoped_inventory=True, instrument=instrument)` returns None.
- `position_plan_inventory_target(...)` returns assetBTC/quoteEUR/setup77/strategy12/bot31.
- The real `FinnResponsesReadExecutor` with a synthetic underlying execute_tool resolves `position_plan_resolution.status='resolved_current_parent'`.
- It actually invokes read_active_setup/read_linked_strategy/read_linked_bot/read_bot_status, all with setup77/bot31. Every call remains owner7; this is not foreign-owner access or an action claim.

Control without the duplicate is certified and resolves correctly. The extra-row fixture is an intentionally contradictory account projection; the defect is accepting it for the pre-read gate while the shared whole-account certificate refuses it. No provider/DB call is used. Repair must establish selected-ID uniqueness over the complete relevant portfolio before asset filtering, and pass the same coherent evidence boundary to selection/rendering. Do not repair by discarding the conflicting row or changing its identity.

## P2 B: legacy lineage facts ignore supplied contradictory parent/instrument metadata

Location: `backend/services/finn_v2_guided_read_scope.py:678–707`, particularly the child/name checks before `De huidige opgeslagen koppeling ...`.

The new named-bot fact path verifies IDs/names and collection membership, but not all supplied parent/instrument fields on the parent and linked child/strategy. It can therefore affirm a current coherent binding while the strong parent helper refuses those very reads. A partial response still contains that assertion; its final caveat concerns historical/benchmark linkage, not the current identity contradiction.

Independent complete minimal-controller probe:

Question: `Mijn BTC/EUR-score is beschikbaar, waarom zegt bot 304 dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen.`

Use the existing public `known_rows()` and `checked_answer(question, 'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.', rows)`. Apply just one mutation per run to the parent9 inventory row:

1. linked_bots[0].setup_id=999;
2. linked_strategies[0].setup_id=999;
3. linked_strategies[0].market_id=999.

In all three, the unchanged control certificate is True, the mutated complete-account certificate is None, but the **real delivered** clarification_required/turn_contract_mismatch answer still includes:

`De huidige opgeslagen koppeling van Paper-bot 304 is setup ‘Eigen plan’ en strategie ‘Eigen strategie’. Deze ouderkoppeling bewijst geen historisch orderpaar of benchmarkkoppeling.`

It also retains the EUR score/value/cost and asks which plan belongs to the position, without identifying this source contradiction. No producer or verifier return was patched.

After those independent probes, Build relayed Architecture's related parent.symbol mismatch. QA independently repeated it by changing only parent9.symbol toETH while source bot304 remainsBTC: the same current-binding assertion is delivered. This is the same identity-coherence family, not a third counted finding.

Repair boundary: validate supplied parent/child/strategy identity and instrument metadata before affirming current lineage, or state the contradictory reads separately. Legacy missing market fields can remain unknown; do not require a fictitious market merely to name a legitimately proved parent. Conversely, a disclaimer about historical orders does not authorize an explicitly contradictory present-day parent/child edge. Preserve the good partial score/value facts rather than turning every conflict into a generic denial.

## Checks and non-findings

- Independent11-module slice: **1,627 passed,327 warnings,60.21s,exit0**, no skips/fails. Includes the unchanged19-case author file,26 implicit-position controls, original position-plan parent tests, the eight earlier context/runtime/read-context modules.
- Delivered author file remains byte-identical SHA256 `073a19a23e0b08fff1a8d8285b64e94add69187cece6b44221aa97a06d9816f9`. Baseline569 six-red evidence is retained; current passing tests do not waive the additional probes.
- Source improvements observed: complete/scoped inventory comparison replaces whole-dict equality for listed facts; normal position-plan coverage no longer accepts a sibling's thresholds for a held bot; composite current-value/cost questions skip the narrow decision-only postrewrite. The one-read factual verifier requirement itself is unchanged.
- Whole-message unnamed-page grammar is unchanged, and old unknown-name/action controls remain green in the slice. No new tool/executor permission introduced by this delta. Source/scoring/price/turn postguards remain present.
- Legacy named facts are deliberately weaker than a full market certificate. That is not itself a blocker; affirming contradictory supplied identity fields is.

Command: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` with existing test_cfo_runtime_parent_regressions, test_cfo_position_parent_implicit_quote, test_cfo_position_plan_parent, test_cfo_live_partial_context_regressions, test_cfo_partial_context_boundaries, test_cfo_account_and_score_read_scope, test_finn_plan_design_context, test_finn_v2_source_moment_partial, test_finn_guided_read_recovery, test_finn_v2_responses_tool_runtime, test_finn_cfo_read_context modules under `backend/fomoofficer-backend/backend/tests/`.

Log `/tmp/cfo-six-source-qa-115877-focused.log`, SHA256 `64262170eda3c8eacb2811f937c1793b95a240e822d351641fa0d25b0867ae79`.

## Limits

Read-only local source/controller/executor probes with public synthetic fixtures. No new tests, app edits, real provider/DB calls, production/protected data, orders or business mutations. No full backend, worker, provider84, live, auth/transport or persistence/cursor acceptance. The separate six-provider export will be assessed on its own actual sources and clocks. Prior failed source/content/live verdicts and B34UNVERIFIED remain intact. Fix and independently re-review the two boundaries before final complete gates.
