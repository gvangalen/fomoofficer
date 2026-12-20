# Independent incremental source QA — 6ab9ad3d4

## Verdict

**NOT_ACCEPTED_SOURCE** — three inherited P2 findings independently reproduced on this exact pin, plus the same four existing reason-contract test failures. The two announced incremental repairs have no additional blocker in this bounded review; that is not aggregate source clearance.

Exact clean commit `6ab9ad3d419a1f9a62df9c3c7706661f3a6aadfe`, branch `codex/cfo-conflicted-graph-claims-20261220`, `/Users/gvangalen/.codex/worktrees/cfo-conflicted-graph-claims/fomoofficer`. Reviewed the complete runtime/test delta fromaf9 and retained the af9 findings, not a changing worktree. No product/test edits, provider calls, DB/shared-runtime operations, protected material or production access. Only this report was written.

Previous report `/tmp/cfo-source-qa-af9ffa81e.md` remains unchanged, SHA256 `9bedf5375b18bf41c752742f4d28c1f4e3f77b9aefec44690527bcc720164d7a`, with full executable fixture/probe details. Those findings were not retroactively cleared by this narrower followup.

## P2-A — Empty Complete Current Inventory Still Produces a Current Bot Certificate

Location: `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py`, `current_graph_conflict` in `resolve_current_plan_sources` (the same selected-SID-presence predicate inherited fromaf9).

Repeated af9's exact probe on6ab: `sources()` + valid immediate same-owner/conversation prior Paper-bot certificate/setup9/bot7/strategy11/SOL/EUR/market1, with a coherent deep-copied prior trace; current direct parent/strategy/bot reads remain. Change only current completed unfiltered complete inventory to `setups=[], setup_count=0`.

Question: `Waarom gebruikt deze bot juist die scoreband? Lees alleen.`

Actual: `unique_current_parent`, `bot_bound=True`, controller `completed/current_plan_source_resolved`:

> Deze Paper-bot (bot 7) volgt setup ‘Eigen plan’ (SOL/EUR) via zijn gekoppelde strategie.
> De opgeslagen benchmarkscorevoorwaarde is 61–75.
> De scorevoorwaarde staat op deze opgeslagen setup. Een andere setup krijgt daardoor niet automatisch zeggenschap over deze bot. De gelezen koppeling bewijst niet waarom juist deze grenzen oorspronkelijk zijn gekozen.

`verified_plan_source_subject` mints owner7/setup9/SOL/EUR/market1/bot7/strategy11/`subject_kind='paper_bot'`. The current complete global collection's authoritative absence is not identified as a conflict. An old certificate cannot reconcile that absence against current direct reads.

Required boundary remains: absent relevant collection versus present complete covering collection that omits the parent are different outcomes. Preserve known parent as bounded conflicting evidence or refuse, but do not claim coherent current bot proof.

## P2-B — Reordered Modal/Causal Fixed-Amount Ban Still Delivered

Location unchanged: `finn_v2_coach_source_fallback.py`, `fixed_execution_amount_scope_gap`, through `_minimal_read_answer`.

Repeated af9's exact full-controller fixture: `test_cfo_coach_fact_boundaries.evidence()` with completed strategy `execution_mode='fixed', base_amount=10`; question `Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.`

Draft/full delivered answer:

> Het vaste bedrag is €10 per uitvoering. Je mag daarom geen extra aankoop doen.

Actual helper`None`, controller`completed`, reason`None`, draft unchanged. Source supports per-execution size10, not a cumulative prohibition. The connector/modal ordering differs from the now-rejected `Daarom mag je...` control but not the causal claim. Existing condition/amount/uncertainty postchecks do not reject it.

Required boundary remains the af9 semantic scope repair; do not infer acceptance from the lack of one regex ordering.

## P2-C — Held-Pair Early Projection Still Omits the Requested Bot Decision

Location: `finn_v2_guided_read_scope.py`, `render_resolved_plan_sources`, early `first_check/held_position/score_snapshot_fit` branch hardcoding profile/setup/score topics before returning. This branch is unchanged by the graph-conflict wording repair.

Repeated the unchanged existing fixture `test_complete_current_position_source_recovers_score_free_meaning_with_an_unrelated_plan` from `test_cfo_ordinary_source_recovery.py:183`–205 as an inline controller probe, without altering the test. Parent9/strategy11/bot7 is a positive SOL/EUR Paper position; complete quote inventory includes an unrelated plan. Setup is no-score-filter/calendar/daily10EUR. Current completed same-bot history has hold at18Dec13:12:22UTC and saved reason `Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.` Current contract topics explicitly include bot/portfolio.

Question:

> Wat betekent mijn SOL/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.

Draft: `De score moet minstens 90 zijn om binnen je band te vallen.`

Actual controller`completed/current_plan_source_resolved`, with source-bound parent, no-score-filter, current-read50/oldest14:02:08CET, daily planning and10EUR. It ends:

> Volgende controle: bekijk de opgeslagen uitvoering en botstatus, samen met de overige instap- en risicoregels; een scoregrens is hier geen opgeslagen instapvoorwaarde.

Full returned text contains **neither hold nor its read time/reason**, confirmed by explicit output checks. It discards the unsafe draft correctly but also drops the requested already available decision. The early renderer ignores the saved requested topics and returns before the general detail projection can use them.

Required boundary remains: preserve requested exact-parent bot decision/reason/status and relevant position facts through the early return with existing verifiers; distinguish stored hold rationale from currently read no-filter setup rather than invent a score rule or ask a generic check of an already read source.

## Incremental Repairs Confirmed

1. **Conflict prose no longer starts with a confirmed bot-parent assertion.** Repeated the prior strong-cert/current inventory strategy-parent999 probe. Resolver says `conflicting_relevant_sources`, `bot_bound=False`; controller completes a bounded explanation beginning:

   `De directe uitlezing noemt setup ‘Eigen plan’ (SOL/EUR). De huidige bronnen bevestigen niet eensluidend dat bot 7 via zijn strategie aan deze setup is gekoppeld.`

   It states the61–75bounds as direct setup facts, explicitly refuses to certify them as this bot's rule, names the inventory/direct-link conflict and requests a reread. Certificate is saved-plan-only, no bot/strategy IDs. Ordinary bot detail appending is skipped on this graph-conflict branch. This closes the independently exercised prose-contradiction variant; it does not cover A's undetected absence.
2. **Producer-compatible timeframe casing.** A complete global4Hinventory plus consistent complete subset with `timeframe_filter='4h'` now gives `_inventory_projection_conflicts(...) == set()`. Deep equality before/after proves the original evidence was not rewritten. Existing1D/membership/cross-ID negatives in the committed module pass. Quote/asset equality is not case-normalized by this helper.

## Actual Independent Validation

Project venv `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` against four existing modules:

- `test_cfo_plan_source_resolution.py`
- `test_cfo_ordinary_source_recovery.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_finn_v2_verified_turn_context.py`

Paths under `backend/fomoofficer-backend/backend/tests/`. Result: **4failed,534passed,104warnings,15.14s,exit1**, no skips. All four failures are the existing score-free current-position recovery test atline208, two drafts × repeatFalse/True: expected reason`coach_score_condition_source_recovered` or`None`, actual`current_plan_source_resolved`. The four reason mismatches are not labelled four content defects and were not waived. Af9's separate inline check established all remaining original text assertions passed; this pin's inline replay again independently exposes C's uncovered requested-decision omission.

No full-backend, provider, worker, persisted-focus/cursor or production acceptance was performed or inferred. The separate af9 focused9provider content assessment belongs to that immutable artifact, not this source pin or a full78run. Earlier source/content failures remain preserved.

Terminal source verdict: **NOT_ACCEPTED_SOURCE**, three open P2s and red original reason-contract slice. No further source changes were followed in this review.
