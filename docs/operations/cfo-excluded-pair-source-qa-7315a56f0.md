# Independent incremental source QA: 7315a56f0

## Verdict

**NOT_ACCEPTED_SOURCE: one P2 portfolio-snapshot coherence gap.** The original missing-known-facts output is repaired for a coherent single snapshot, but a later completed snapshot omitting the bot does not invalidate the new current-parent claim. A later same-bot Live conflict is likewise filtered away before coherence checking.

Exact HEAD verified before and after probes: `7315a56f0fd288b0a600fe222ed0a8ea135198a5`. Working tree clean at verification.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.
Reviewed service/test increment since57f, including the guided recovery caller. No changing-tree review, code/test changes, provider, production or protected execution. Only this report was written.

## P2: absence/conflicting environment excluded before snapshot comparison

Location: `known_read_facts` in `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py`, new `elif inventory_filtered and len(decisions) == 1` branch.

The new code collects only portfolio bot rows that already satisfy `is_live is False` and the selected decision's bot ID. It then checks equality only among those surviving rows. A completed relevant Paper portfolio read with an empty bot list contributes no row, so an earlier held position is still announced as the current position. A later matching-ID row with is_liveTrue is also dropped before comparison. Equality among occurrences does not prove presence/coherence in every relevant completed read.

Reproduced from the existing public `filtered_position_parent_reads()` fixture, not from protected data:

1. Baseline: complete timeframe1D filtered inventory; Paper portfolio with heldBTC bot31, current parent77/strategy12 named `Huidig positieplan`; one same-pair bound Paper hold with saved reason/time.
2. Set the portfolio read_at to2026-12-19T14:39:00+00:00 and covered_scopes to `[paper_bot_portfolio_valuation]`.
3. Append a deep-copied completed portfolio read at14:40:00UTC with `bots=[]`. Other scope/environment fields remain identical.

Actual `known_read_facts` output still contains:

```text
In je huidige Paper-portefeuille staat deze BTC-positie bij setup ‘Huidig positieplan’ en bot 31.
Een afzonderlijk opgeslagen Paper-besluit van bot 31 voor BTC/EUR is hold van 2026-12-19 15:27:32 CET, met beslisreden: ‘Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.’. Dit bewijst geen uitgevoerde order of historische koppeling aan de huidige setup.
```

The separate historical hold may remain independently known, but the current held-parent statement is not coherent with the later empty snapshot. The final historical-link disclaimer does not qualify the asserted current parent.

Separate variant: replace the appended empty read with the same matching-ID bot row but `is_live=True`. The new current Paper-parent statement still survives. This is a conflicting source observation, not an actual Live action performed by QA.

Both cases were also run through `_guided_read_recovery`, using the actual public question:

```text
Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.
```

Preparation: localeNL, answer_kind`free_text`, trace containing the constructed completed reads, contract coach read_tools `[read_active_setup, read_review_history, read_portfolio]`, and initial `FinnResponsesVerifiedAnswer('unavailable', '', 'coach_source_incomplete', evidence)`. The real recovery returns `clarification_required`, reason`coach_read_scope_choice`, and retains the unsupported current-parent line in both cases. Thus downstream per-fact source/price checks do not remove it. No model or database call was involved.

Expected: establish presence and matching held-record identity across **every relevant completed Paper portfolio snapshot**, including authoritative empty results. Do not ignore a contrary same-bot environment observation before validating coherence. A missing/conflicting snapshot must suppress or appropriately qualify the current-parent assertion; independent historical decision facts can remain if separately proven. Add negatives for empty later portfolio and Paper/Live same-bot conflict, alongside existing changed-name/zero-position tests. Do not use blanket latest-read selection without respecting source coverage/filter semantics.

## Original content repair and retained boundaries

- Independently called `known_read_facts` with the exact failed57f first-turn question and unchanged actual tool projection from `/tmp/cfo-excluded-pair-quality-57fceb43d.json`. It now names `Quality BTC EUR Dagkoop 27 nov`, the separate hold15:27:32 CET and saved reason, score50/oldest15:19:32 CET and0.1BTC/value8EUR. The timeframe-limited inventory is described as limited, not as a global contradiction. This is the intended positive repair, but not fresh provider content acceptance.
- The wording explicitly does not infer a historical setup/fill link from the current position parent.
- Single coherent-snapshot negatives for wrong pair, unbound/Live decision or bot, bool ID, bad name, missing strategy, zero position, other environment, wrong filter/count/market and multiple decisions pass. The new gap concerns information removed before comparison, not those single-row guards.
- No executor/selector changes, guessed timeframe, price-unit inheritance or invented score thresholds were introduced in the inspected delta. Source score/time qualification and previous unit-recovery protections remain unchanged.
- This review does not change the retained57f57/58 content failure; its new local positive probe is diagnostic only.

## Validation and limits

Executed on requested HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_plan_source_reason.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

467 passed, 102 warnings in 4.09s
```

Additional probes were in-memory copies of existing public test data and read-only retained-artifact inspection. They created no persisted run or fixture and changed no files except this report. Full backend/provider58/action gates, persistence, browser, auth/transport and deployment were not executed here. Source clearance is withheld until the coherence gap is resolved; prior source/content/live failures remain unchanged.
