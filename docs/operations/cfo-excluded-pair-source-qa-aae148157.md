# Independent incremental source QA: aae148157

## Verdict

**NOT_ACCEPTED_SOURCE: retained explicit strategy-name P2 is only partly closed.** The direct `strategie 'Andere strategie'` wording is now refused, but a quoted name as the possessive object or a separate explicit name correction still produces a completed readback of a different strategy.

Exact HEAD verified before/after validation: `aae1481571b6e2d79fabc3c2909a7566c41de259`.
Baseline: `d8e42658206b1519885a814fd2c503725adb1172`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`, clean at verification.
No product/test file was modified; only this report was written.

## P2: absence of a parsed name is treated as an unqualified request

Location: `render_strategy_configuration_source_readback` in `finn_v2_guided_read_scope.py:1056`, loop over `strategie|strategy` and its following text until punctuation.

The new check only interprets text after each keyword. A keyword at the end of a quoted entity name has no following name to compare; a second-sentence correction is likewise lost. Both questions below clearly request a different named strategy, but the fallback treats them as ordinary reads of the existing focus.

Public existing fixture: `current_strategy_readback_fixture('SOL','SOL/EUR',2)` from `test_cfo_coach_fact_boundaries.py`. Completed source is setup91 `Actueel ouderplan`, linked strategy92 **Huidige strategie**, baseamount120EUR, unconfirmed price-level currency. Contract has the coherent parent target, focused_strategy_id92 and question equal to the actual query.

Exact independently reproduced questions:

```text
Wat is de huidige basisinleg van mijn ‘Andere strategie’?
```

```text
Wat is de huidige basisinleg van mijn strategie? Ik bedoel ‘Andere strategie’.
```

For each, pure helper and full `_minimal_read_answer` return:

```text
completed / saved_strategy_current_readback
De opnieuw uitgelezen strategie ‘Huidige strategie’ bij setup ‘Actueel ouderplan’ heeft een opgeslagen basisinleg van 120 EUR.
```

Preparation: localeNL, previous_responseNone, proposal_analysisNone, uses_previous_responseFalse, fixture current completed tool trace, the stated contract, and rejected-unit draft `De instap (€100) is opgeslagen.` Existing imports/fixture loaded through runpy; no database or provider operation.

The returned current configuration is true for strategy92, but is not the explicitly requested named entity. A focused prior ID does not authorize replacing an explicit different name in the current request. This is same-owner request/source isolation, not evidence that the named strategy exists or another owner was read.

Expected: unfamiliar named/composite wording must fall back to the normal resolver/clarification rather than be interpreted as no name constraint. Recognize and verify an explicit name only when safely bound, or constrain this narrow typed readback to fully understood request forms. In particular, quoted entity text and separate corrections must not disappear merely because the scanning keyword falls inside the quote or before a sentence boundary. Add both exact helper/controller negatives, preserving matching-name/ID/current-only positives. A historical-change disclaimer does not solve a wrong current entity.

## Closures and positive controls retained

- Previous exact direct query `Wat is de huidige basisinleg van mijn strategie ‘Andere strategie’?` now returnsNone from the helper and unavailable/price_relation_conflicts_with_source from the controller.
- Matching direct query with `Huidige strategie` still returns the correct completed120EUR readback.
- New contract name constraints are normalized and compared with the completed source name. ID/focused-parent, excluded-pair, exact typed parent/instrument and current-only temporal boundaries remain present and their existing tests pass.
- The prior completed-score-check P2 and numeric-ID/excluded-pair P2 closures remain unchanged. No additional concrete blocker beyond the surviving name variants was established in this increment.

## Validation and limits

Executed on requested HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_plan_source_reason.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

622 passed, 102 warnings in 6.40s
```

This is the independently executed three-file slice, not Build's full641-test command. The new name variants are additional in-memory observations, not edits to tests or raw provider evidence. No persisted run IDs exist for these probes.

No provider, production/protected fixture, account, trading, deployment or status-document action occurred. Full backend/action/provider58 gates, persistence, browser and live auth/transport were not run here. The originald8e source report and its named-followup addendum, and all prior failed content/live reports, remain unchanged. Overall source clearance is still withheld onaae.
