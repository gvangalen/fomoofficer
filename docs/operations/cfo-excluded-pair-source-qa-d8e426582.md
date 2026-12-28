# Independent incremental source QA: d8e426582

## Verdict

**NO BLOCKER in the reviewed source increment.** All three retainedfbf P2 probes now fail closed; matching current-strategy readback and legitimate future-check wording remain accepted. This is limited source clearance, not a fresh58-turn content or live acceptance.

Exact HEAD verified before/after validation: `d8e42658206b1519885a814fd2c503725adb1172`.
Baseline: `fbf04b193262aead2cc4ad4fb42145b695b464da`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`, clean at verification.
Inspected the service/test delta, relevant existing helpers and controller call placement. No code/tests were modified; only this report was written.

## P2 closures

### A: preparatory versus completed current score check

The new infinitive exception now requires a same-clause affirmative preparatory prefix, in addition to the direct infinitive match and finite/result checks. It no longer treats a completed `Door ... kregen we zojuist` observation as future preparation.

Independently reran the retained exact draft with public `score_evidence(pair='SOL/EUR')`:

```text
De laatst beschikbare SOL/EUR-score was 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET. Door de actuele SOL/EUR-score te controleren kregen we zojuist 41,7.
```

Question: `Wat is de laatst beschikbare SOL/EUR-score? Lees alleen.`

Actuald8e result:

```text
current_source_moments_supported -> False
_minimal_read_answer -> unavailable / source_moment_conflicts_with_source
unsupported original draft not returned
```

Added controller negatives also cover `bevestigden`, `leverde` and a preparatory prefix followed by an explicit completed result. Existing NL/EN/DE legitimate future-check positives remain green. Numeric score parsing and source age/eligibility policy are not relaxed.

### B: explicit/focused strategy identity

The current configuration helper now reconciles strategy IDs explicitly present in the question, focused_strategy_id, target.strategy_id and target.evidence.strategy_id with the completed source strategy. Focused setup ID is also checked with exact-int semantics. Missing optional focus does not invalidate a genuinely selected coherent source; conflicting/bool/string focus does.

Fresh controller probe over public `current_strategy_readback_fixture('SOL','SOL/EUR',2)` (setup91, strategy92, amount120EUR, unconfirmed price-level units), matching parent target and question:

```text
Wat is de huidige basisinleg van mijn strategie 999?
```

With focused_strategy_id999 and source strategy92, actual result is `unavailable / price_relation_conflicts_with_source`, not `saved_strategy_current_readback`. It does not expose a substitute current-strategy amount.

Positive control, explicit/focused92 with the same current source:

```text
completed / saved_strategy_current_readback
De opnieuw uitgelezen strategie ‘Huidige strategie’ bij setup ‘Actueel ouderplan’ heeft een opgeslagen basisinleg van 120 EUR.
```

Existing new tests exercise `strategie92`, `strategie ID:92`, `strategie#92`, matching focus and parent; mismatch forms are rejected at helper/controller levels. No historical action or before/after attribution is added.

### C: directly excluded selected pair

The shared direct-exclusion recognizer is factored from the existing positive-pair grammar; its substitution semantics for positive mentions are preserved. The readback helper distinguishes an absent pair restriction from an excluded selected pair, and refuses exclusions when an unbound source cannot establish a permissible selected instrument.

Fresh controller probe with coherentSOL/EUR current strategy92:

```text
Wat is de huidige basisinleg van mijn strategie, niet SOL/EUR?
```

Actual result: `unavailable / price_relation_conflicts_with_source`. It no longer returns the excluded strategy's120EUR readback. Added tests also cover the separate-sentence exclusion, simultaneous positive/excluded selected pair and unbound source with an exclusion. Existing positive other-pair/asset checks remain present.

## Retained positive boundaries

- Strategy recovery still rebuilds only current completed configuration and discards rejected unit-bearing prose; it does not strip units from a model comparison or infer an executed change.
- Current-only temporal uncertainty for a question about a just-completed change remains intact. A typed current read is not an action journal; the foreign recent-action result is not used as provenance.
- Compound clock aliases, exact parent/pair/market source checks, amount/currency checks, scoped profile/plan fallback and downstream fact/time/turn checks remain unchanged by the incremental fixes.
- Existing source-time body-versus-footer, owner-parent, conflicting/empty portfolio snapshot, unconfirmed-unit, style recovery and current-readback tests remain green. No additional concrete blocker was established in this increment.
- The direct exclusion and preparatory grammars remain bounded recognizers, not a universal proof of arbitrary natural-language equivalence. Fresh provider content review remains required rather than inferring content acceptance from these source probes.

## Validation and limits

Executed on requested HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_plan_source_reason.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

613 passed, 102 warnings in 5.87s
```

This is the independently executed three-file slice, not Build's entire632-test command. The exact negative/positive controller probes above used in-memory existing public fixtures, SimpleNamespace preparations, localeNL, current fixture tool traces and stated contracts. No persisted run, provider or database operation occurred. No protected workflow/fixture, account, trading, deployment or status-document changes were made.

No full backend/action/provider58 gates, persistence, browser, auth/transport or live release acceptance is supplied here. Interrupted previous gates and earlier failed source/content/live reports remain unchanged, including1625 local55/58. A fresh complete58 artifact must receive independent assessment before any content acceptance claim.
