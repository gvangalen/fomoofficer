# Independent incremental source QA: f18ec38a4

## Verdict

**NO BLOCKER in the reviewed source delta.** The retained unit-normalization/relational-claim P2 is closed by removing model-text unit normalization and discarding the rejected draft. One non-blocking P3 closing-copy duplication remains. This is limited source clearance, not acceptance of a fresh provider58 matrix or a live release.

Exact HEAD verified: `f18ec38a4a4705a39a6b1e9c9c6d98ae6aa50f21`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.
Reviewed service/test increment sincec957, associated call placement and existing identity/source helpers. Working tree was clean at verification. Earlier failed source reports and ee70 local56/58 remain retained and are not retroactively accepted.

## Retained P2 closure

- `_repair_parenthesized_unconfirmed_units` is removed, including its invocation before the price-relation guard. No in-place deletion of currency tokens remains on this path.
- Original unit-bearing model drafts still fail the strengthened `_price_relation_claim_supported` check.
- The new selected-setup recovery is invoked through the existing source-bound recovery path and constructs a new answer from current completed reads. It takes no rejected model prose as input.
- Eligibility is limited to Dutch, exact current setup-name choice, one positive exact-int target, matching target/question, completed active setup and linked strategy, matching parent/symbol/pair/market and existing exact-pair/scoped selected-source proof.
- The controller rechecks cost wording, current source moments, price relations, saved entity type, profile and turn contract on the reconstructed output before returning completed. No new unconditional factual-result acceptance was added.

Fresh in-memory controller probes used the existing public `evidence()` fixture and `selected_choice_contract()` from `test_cfo_coach_fact_boundaries.py` (exact SOL/EUR setup9, its bound strategy, unconfirmed price-level currency). The question was `Eigen plan`, with the explicit matching target and symbol evidence.

Adversarial drafts rerun:

```text
Voor Eigen plan: de koers is €80 en ligt onder je instap (€100), dus je hebt nog ruimte tot het koersdoel (€120).

Voor Eigen plan. De instap (€100) en doel (€120) zijn opgeslagen. De koers is €80 en ligt dus onder die instap; je hebt nog ruimte tot dat koersdoel.
```

Both return completed source-bound text, but **neither returns the unsafe comparison or EUR100/EUR120**. The output cites the real saved90-100 band, read50, oldest source2026-12-18 14:02:08 CET and explicit unknown level currency. There is no surviving `ligt onder`, `ligt dus onder` or `nog ruimte` claim. This closes both same-sentence and cross-sentence normalization bypasses, not just the first reported wording.

Existing new tests also cover the anaphoric `daaronder` variant, discount language and appended buy instruction. The input draft is discarded rather than selectively sanitized.

## Actual failed-answer replay

Independently replayed the unchanged actual third-turn answer/tool projection from `/tmp/cfo-excluded-pair-quality-ee70c30ab.json`, journey `score_free_setup_selection`. The matching current target ID/name/symbol was derived from its completed active-setup read, not guessed. Question: `Quality BTC EUR Dagkoop 27 nov`.

Observed controller result: `completed`, reasonNone, with these independently checked facts:

- Exact named BTC/EUR setup and linked strategy.
- Benchmark50, oldest2026-12-19 14:07:30 CET.
- No stored score filter; daily calendar-DCA; fixed10 EUR contribution.
- Explicitly unconfirmed saved level currency, no EUR100/EUR70/EUR120 and no quote comparison.
- Bound Paper bot paused, status read2026-12-19 14:27:46 CET.
- Stored hold2026-12-19 14:15:30 CET, recognized saved setup-condition/benchmark reason, explicit decision-not-fill distinction.
- Concrete currency/bot-status check instead of the abandoned unsafe comparison.

This is an altered local controller preparation over retained artifact evidence, not a fresh provider call, persisted run, full rubric regrade or new live observation.

## Boundary review

- Conflicting or incomplete parent/instrument/strategy proof yields no selected-setup recovery; same-value data from another parent is not borrowed.
- Quoted user goals are not rewritten; the helper constructs source facts without reinterpreting a goal as a strategy price statement. Existing quoted-data regressions check the input is unchanged.
- Foreign/conflicting/Live/bool bot status does not supply Paper status/decision facts. Current bound bot/strategy/setup identity is checked before optional status/reason additions.
- Fixed contribution currency is kept separate from price-level currency. No-filter/calendar facts come from explicit stored fields; a numeric amount is not an execution claim.
- Source-clock repair froma310 remains independently guarded and is not relaxed by this increment. Existing pair, missing proof, historical question, malformed clock and advice-boundary tests remain green.
- Replacement of abandoned normalizer-specific tests is appropriate for the removed implementation; controller tests retain the unsupported-unit and semantic-relation requirements. The public provider58 cases/rubric were not changed by this source delta.

## P3: duplicate next checks in filtered-plan recovery

Location: `render_selected_setup_read_recovery`, generic closing removal `body.split("\nVolgende stap:", 1)[0]`.

The shared renderer can instead end with `Volgende controle:`. The independently observed SOL/EUR filtered-plan replay retains that benchmark-check line and then adds a separate `Volgende stap:` about confirming level currency. Both checks are evidence-consistent; no source or safety bypass is demonstrated, so this is not a blocker. Prefer one prioritized closing check when composing the shared renderer and selected-setup additions. The actual no-filter ee70 replay has only the final composed step.

## Validation and limits

Executed on requested HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

292 passed, 104 warnings in 2.64s
```

Additional probes were in-memory imports/controller calls only, with no model, database or production requests and no fixture changes. No code/tests were edited; only this report was written. Full backend/provider58, action matrix, persistence, browser, auth/transport and deployment were not executed here. A fresh complete artifact must still receive its own independent content review. Prior local/live NOT_ACCEPTED evidence remains unchanged.
