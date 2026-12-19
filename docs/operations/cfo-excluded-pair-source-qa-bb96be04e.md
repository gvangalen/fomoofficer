# Independent incremental source QA: bb96be04e

## Verdict

**NOT_ACCEPTED_SOURCE: retained strategy-reference P2 survives an unquoted name/composite request.** Earlier quoted-possessive and `Ik bedoel` variants are closed, and quoted punctuation is preserved. A different saved strategy reference ending in an allowed descriptor still silently returns the current strategy.

Exact HEAD verified before/after validation: `bb96be04e4f232f38a5ea4af6d70468aa6c35dc2`.
Baseline: `aae1481571b6e2d79fabc3c2909a7566c41de259`.
Worktree `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer` was clean at verification. No code/tests were modified; only this report was written.

## P2: permitted last adjective hides a different reference

Location: `render_strategy_configuration_source_readback` in `finn_v2_guided_read_scope.py`, prefix check after scanning `strategie|strategy`.

The prefix check accepts any preceding text that ends in `mijn|de|die|deze|opgeslagen|huidige|gekozen|gekoppelde`. It does not validate the rest of that reference. A different unquoted strategy name ending in `opgeslagen strategie`, or an explicit other-saved-strategy request, is therefore mistaken for an unqualified current read. Empty punctuation-only tails then pass.

Public existing `current_strategy_readback_fixture('SOL','SOL/EUR',2)` provides setup91 `Actueel ouderplan`, current strategy92 **Huidige strategie**, baseamount120EUR and unconfirmed price-level units. Contract has the coherent parent target, focused_strategy_id92 and question equal to the actual query.

Exact independently reproduced questions:

```text
Wat is de huidige basisinleg van mijn andere opgeslagen strategie?
```

```text
Wat is de huidige basisinleg van mijn strategie? De naam is Andere opgeslagen strategie.
```

For each, pure helper and full `_minimal_read_answer` return:

```text
completed / saved_strategy_current_readback
De opnieuw uitgelezen strategie ‘Huidige strategie’ bij setup ‘Actueel ouderplan’ heeft een opgeslagen basisinleg van 120 EUR.
```

The first request explicitly asks for another saved strategy; the second explicitly supplies the name. Neither proves that the focused `Huidige strategie` is the requested entity. Naming the returned substitute does not explain that it conflicts with the request. No claim is made that the other strategy exists or belongs to another owner; the missing proof should prevent this narrow recovery rather than permit substitution.

Preparation: localeNL, previous_responseNone, proposal_analysisNone, uses_previous_responseFalse, fixture current completed tool trace, the stated contract, and rejected-unit draft `De instap (€100) is opgeslagen.` Existing imports/fixture loaded through runpy; no database or provider operation.

Expected: the entire explicit named/composite reference must be reconciled with the current source, or rejected by this narrow recovery and left to the normal resolver/clarification. It is not sufficient to validate only a last adjective plus the noun tail. Add these exact controller negatives while retaining unqualified/current/matching-name/ID positives. The failure class is arbitrary unknown references ending with a permitted descriptor, not a reason to append another single-word name denylist.

## Closures independently confirmed

- `Wat is de huidige basisinleg van mijn ‘Andere strategie’?` now returnsNone from the helper and unavailable/price_relation_conflicts_with_source from the controller.
- `Wat is de huidige basisinleg van mijn strategie? Ik bedoel ‘Andere strategie’.` now also fails closed.
- Matching quoted possessive `mijn ‘Huidige strategie’` still returns correct completed120EUR readback.
- New punctuation tests distinguish a quoted name containing `!`, `.`, `;`, `?` or `:` from the same name without that punctuation, accepting the exact current stored name when it actually includes the mark. Name canonicalization no longer deletes meaningful punctuation.
- Contract name constraints, explicit/focused IDs, excluded pairs, parent/instrument proof and current-only temporal uncertainty remain present; their existing tests pass. No other concrete blocker was established in this increment.

## Validation and limits

Executed on requested HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_plan_source_reason.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

633 passed, 102 warnings in 7.45s
```

This is the independently executed three-file slice, not Build's full652-test command. The new counterexamples are in-memory observations over public test data, not added/modified tests, provider answers or persisted runs. No protected workflow/fixture, account, trading, deployment or status-document action occurred. Only report writing occurred.

No full backend/action/provider58 gates, persistence, browser, auth/transport or live acceptance is supplied. Earlier source reports/addenda and content/live failures remain unchanged. Source clearance remains withheld onbb96 despite closure of the previous exact wordings.
