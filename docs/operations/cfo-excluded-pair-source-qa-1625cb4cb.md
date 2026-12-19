# Independent incremental source QA: 1625cb4cb

## Verdict

**NO BLOCKER in the reviewed increment.** The retained731 current-parent snapshot-coherence P2 is closed in the helper and guided recovery probes. This is limited source clearance, not acceptance of a fresh provider58 matrix or a live deployment.

Exact HEAD verified before/after validation: `1625cb4cb7117b66f72cde6641436ad7c5b2376c`.
Baseline: `7315a56f0fd288b0a600fe222ed0a8ea135198a5`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.
Working tree was clean at verification. No code/tests were modified; only this report was written.

## Retained P2 closure

The new filtered-inventory branch collects matching-ID observations separately for every relevant completed Paper portfolio snapshot, retaining empty lists and contrary same-ID records until validation. It requires exactly one row per snapshot, exact-int positive decision botID, exact-int observed botID, explicit Paper flag and equality across the held records. An earlier occurrence can no longer conceal a later absent bot or a contrary Live row. Existing positive parent/strategy/quantity and pair/name checks remain downstream.

Independently reran guided recovery probes over in-memory copies of the public `filtered_position_parent_reads()` fixture. Question:

```text
Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.
```

Same preparation as retained731 probe: localeNL/free_text, trace carrying completed inventory/portfolio/history reads, coach read_tools `[read_active_setup, read_review_history, read_portfolio]`, initial unavailable answer reason`coach_source_incomplete`. No provider/database calls were involved.

| Case | Actual guided result | New current-parent statement |
|---|---|---|
| Coherent original held-bot snapshot | clarification_required | Retained, as intended |
| Additional later empty portfolio | clarification_required | Absent |
| Additional earlier empty portfolio | clarification_required | Absent |
| Later same-bot is_liveTrue record | clarification_required | Absent |
| Duplicate same-ID row in snapshot | clarification_required | Absent |

The added existing tests also exercise a same-snapshot Paper/Live conflict. Empty/contrary observations are not silently filtered out before the coherence decision. The forbidden historical-fill/setup-link assertion is not introduced by the positive path.

## Positive retained-source check

Read the exact failed57f first-turn question and unchanged actual completed projection from `/tmp/cfo-excluded-pair-quality-57fceb43d.json`, `score_free_setup_selection/1`, then called the current `known_read_facts` with Europe/Amsterdam.

Actual facts now include:

- Current position parent `Quality BTC EUR Dagkoop 27 nov` from the portfolio record.
- Separate bound Paper hold19-Dec2026 15:27:32 CET and the saved setup-condition/benchmark reason.
- Explicitly no proof of historical setup linkage or an executed order.
- Inventory coverage limited to a timeframe, not a global conflicting-source statement.
- BTC/EUR50, oldest19-Dec2026 15:19:32 CET,0.1BTC/value8EUR and actual portfolio read clock.

This verifies the positive repair survives the coherence fix using the retained real projection. It is not a reconstruction of the entire original provider preparation, persisted conversation or new model answer. It does not retroactively change the failed57f content verdict.

## Validation and limits

Executed on requested HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_plan_source_reason.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

474 passed, 102 warnings in 4.82s
```

This is the independently executed three-file slice, not an assertion that it is the same command/count as Build's reported493-test slice. Existing wrong pair/parent/environment/bool/zero-position and source clock/unit boundary tests remain green. No additional concrete blocker was established in this increment.

Only report writing and local tests/in-memory public-data probes occurred. No protected fixture, account, model, production, trading, deployment or status-document changes. Full backend/action/provider58 gates, persistence, browser and live auth/transport were not run here. Fresh complete content evidence still needs independent review. Earlier731 source failure,57f57/58 content failure and prior live failures remain unchanged; non-blocking copy/closing-check observations are not claimed repaired by this delta.
