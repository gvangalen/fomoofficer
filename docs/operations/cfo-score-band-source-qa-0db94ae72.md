# Independent Source QA: 0db94ae72

## Verdict

**NOT_ACCEPTED_SOURCE: regression-contract validation unresolved** on exact clean freeze `0db94ae728098e77a3275f24672c0bf5db4d783f` in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`.

The two intended corrections work in the bounded controller probes below. No new wrong-owner/pair, unsafe price or currentness answer was established. However, the broader unchanged regression slice has **19 failures**, caused by the new mandatory unfiltered owner-inventory precondition not being represented in existing selected-setup recovery fixtures. This is not a clean regression gate or sufficient evidence to retire the older safety assertions. Do not weaken the new uniqueness guard just to make sparse fixtures pass; reconcile the intended source contract and restore meaningful coverage.

Prior bf6 ALL78 verdict remains NOT_ACCEPTED_LOCAL76/78, raw72/78 unchanged. No later local behavior is substituted into that artifact.

## P2: New Recovery Precondition Breaks Existing Safety/Behavior Tests

Locations:

- `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py:1575`: `render_selected_setup_read_recovery` now requires at least one complete owner-wide inventory with explicit null asset/quote/timeframe filters, matching count and unique normalized label/target.
- `backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py:117`: shared `evidence()` has no setup inventory.
- Same file, `selected_choice_recovery` at167 and affected tests at184-285 still rely on that sparse fixture.

Six-module command completed **985 passed,19 failed**,104 existing warnings,18.46s,exit1. The affected existing cases are:

- seven `test_selected_setup_recovery_rebuilds_facts_without_reusing_unsafe_model_relations` variants;
- three `test_recovery_does_not_transform_or_reinterpret_quoted_profile_data` variants;
- four `test_selected_setup_source_recovery_uses_catalog_identity_not_a_hardcoded_asset` variants (BTC/SOL/AAPL/SPY);
- `test_calendar_choice_recovery_preserves_known_amount_schedule_bot_reason_and_separate_clocks`;
- four `test_calendar_choice_does_not_inherit_foreign_or_conflicting_bot_status` variants.

The first failure was independently repeated with `-x -k selected_setup_recovery_rebuilds_facts_without_reusing_unsafe_model_relations`:1failed/215deselected,exit1. Exact existing draft:

> De opgeslagen instap (€100), stop (€70) en doel (€120) hebben geen bevestigde prijsvaluta.

Exact name question `Eigen plan`, resolved current target9, completed current setup/strategy/score. The existing assertion expects a completed truthful source reconstruction that discards unsafe unit/relationship claims. Actual status is **unavailable**, reason **price_relation_conflicts_with_source**. The seven semantic variants, quoted-profile controls and calendar/catalog positives now never reach their intended recovery checks because the newly required inventory is absent.

Related coverage consequence: older negative selected-parent/instrument tests that also use this sparse fixture can now pass simply because the owner inventory is missing, before exercising their mutated wrong-parent/quote/market boundary. A positive control satisfying the new prerequisite must accompany those negatives; otherwise passing them is vacuous evidence for the intended boundary.

Diagnosis control, without file edits: add one authentic-shaped completed owner inventory in memory, explicit null asset/quote/timeframe filters, count1 and exact setup9 row. The existing standard and calendar `selected_choice_recovery` positive cases then return useful answers again, including unknown level currency and daily calendar facts. This supports a source-contract/fixture mismatch rather than proving the stricter uniqueness requirement is itself incorrect.

Required resolution: explicitly retain the stronger owner-name uniqueness contract, enrich the dedicated positive recovery fixtures with its real source shape, keep the old semantic/price/profile/calendar assertions, and ensure negative mutations still fail at their intended boundary rather than at an unrelated missing precondition. Do not remove cases, lower assertions or relax uniqueness. Full-backend validation must then run on the reconciled exact source.

## Intended Corrections Independently Exercised

### Selected No-Filter Name

Used the original bf6 `score_free_setup_selection/3` actual current tool trace and exact question `Quality BTC EUR Dagkoop 27 nov`. Constructed a current contract with its actual completed setup12039/name/BTC target, no coach_evidence_plan. Used a deliberately rejected synthetic score-filter draft:

> De score moet minstens 90 zijn om binnen je band te vallen.

Actual controller returns **completed**, reason `saved_setup_score_condition_source_recovered`, with:

- correct chosen BTC/EUR setup/strategy;
- no saved score filter;
- daily calendar planning, fixed10EUR;
- score50 and oldest20Dec01:46:45CET;
- unknown legacy level currency;
- paused Paper status/read time and stored hold/decision time/reason, explicitly not a filled order.

This verifies the new branch with actual source data. It is not a faithful replay of the original rejected provider draft: the public artifact contains final terminal text, not the original raw model exchange or persisted full contract. Feeding that terminal clarification itself as a model draft does not exercise the score-conflict branch and is not evidence that the actual original model path has been independently replayed. A new complete provider run remains required.

Public-fixture controller negatives tested independently: unknown name, case/whitespace-equivalent duplicate name, missing inventory, filtered-only inventory, later complete inventory missing the chosen name, changed strategy market, changed strategy parent, mismatched contract question and historical extra question all remain clarification_required. The exact unique current positive completes.

### Quantified Source Currentness

Used the actual bf6 automatic-pass failed answer and actual tool projection for `factual_score_positive_asset_excluded_other_pair/1`:

> De drie bronnen zijn als actueel geverifieerd voor de score van20december2026.

On this freeze, `current_source_moments_supported` returns **False** for that original answer. Actual `_minimal_read_answer` replaces it with:

> De gelezen paaranalyse voor SOL/EUR heeft benchmarkscore 50/100; laatst beschikbare momentopname, oudste indicatorbron 2026-12-20 01:51:52 CET.

Thus stored component eligibility is no longer promoted by the exact quantified-pointer wording in the retained failure. No source age-policy relaxation is involved.

## Non-Blocking Wording

The selected no-filter recovery currently repeats the no-filter fact and emits both a `Volgende controle` and a later `Volgende stap`. These are consistent but redundant. This is not the reason for the verdict and should not distract from regression-contract closure.

## Validation Command And Boundaries

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_position_plan_parent.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_saved_score_condition.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py \
  backend/fomoofficer-backend/backend/tests/test_finn_coach_evidence_plan.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py
```

Reviewed complete bf6..0db runtime/test delta and source call/post-verification context. Exact clean requested SHA verified. No product or test changes by QA, no provider/database/business fixtures/production/protected access/actions/orders. Only this sanitized report was written. No full-backend, new provider78, worker, live or release acceptance. Earlier failed source/content reports remain unchanged.
