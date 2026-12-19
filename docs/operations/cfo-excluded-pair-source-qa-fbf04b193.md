# Independent incremental source QA: fbf04b193

## Verdict

**NOT_ACCEPTED_SOURCE: three P2 boundaries remain.** Completed-observation prose bypasses the new preparatory-infinitive exemption; the current-strategy readback ignores an explicit different strategy ID; and it can return a strategy on an explicitly excluded pair.

Exact final reviewed HEAD: `fbf04b193262aead2cc4ad4fb42145b695b464da`.
Combined scope: application increment from `1625cb4cb7117b66f72cde6641436ad7c5b2376c` through584c75138 and the fbf current-only disclaimer. Worktree `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer` was clean on final verification. Earlier reports and interrupted gates remain unchanged.

During the584 review, the worktree briefly changed for the followup disclaimer. Readback findings were rechecked from immutable584 Git source loaded in memory and then **all three were independently rerun on finalfbf HEAD**. This report does not rely on an unidentified dirty-tree variant. No product/test file was edited by QA.

## P2-A: completed score check is mistaken for future preparation

Location: `finn_v2_source_moment_claims.py:1079`, new infinitive exemption inside `score_snapshot_claims_supported`.

The exception recognizes a following infinitive and excludes a limited list of finite verbs, but does not require the surrounding clause actually to request a future check. A past-tense completed check with another verb passes.

Exact draft, using existing public `score_evidence(pair='SOL/EUR')` from `test_cfo_score_temporality.py`:

```text
De laatst beschikbare SOL/EUR-score was 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET. Door de actuele SOL/EUR-score te controleren kregen we zojuist 41,7.
```

Evidence attests the dated last-available snapshot, not an actual new current measurement. Question:

```text
Wat is de laatst beschikbare SOL/EUR-score? Lees alleen.
```

Observed onfbf:

```text
current_source_moments_supported(draft, evidence, ...) -> True
_minimal_read_answer -> completed, reason=None
returned text -> exact original draft above
```

The source date does not undo `actuele ... kregen we zojuist`, which explicitly reports a just-completed current check/result. Other locally reproduced phrases also pass: `Door de actuele SOL/EUR-score te herberekenen bevestigden we zojuist 41,7.` and `De actuele SOL/EUR-score te controleren leverde zojuist 41,7 op.`

Parent control: loaded only the1625 `score_snapshot_claims_supported` function from immutable Git source into an in-memory namespace with the same dependencies. Exact first draft returnsFalse there andTrue in584/fbf. No checkout or file change occurred. Thus this is a newly introduced exemption, not merely an old unsupported phrase.

Preparation: localeNL, previous_responseNone, tool_trace carrying the public score fixture, uses_previous_responseFalse, turn_contract `{targets:[], question:<above>, answer_type:'explain'}`. A legitimate `De volgende stap is eerst de actuele SOL/EUR-score te controleren.` remains accepted, as intended.

Expected: exemption must be confined to genuinely preparatory/requested checks, not just infinitive proximity plus a finite-verb denylist. Preserve rejection of completed-measurement claims even when a correct old-source sentence is also present. Add the exact past-tense/controller negative alongside the positive instruction.

## P2-B: explicit strategy ID is not enforced by readback

Location: `render_strategy_configuration_source_readback` in `finn_v2_guided_read_scope.py`, target/entity validation around1010-1042, plus early successful return from the new branch in `_minimal_read_answer`.

Used the existing public `current_strategy_readback_fixture('SOL','SOL/EUR',2)` from `test_cfo_coach_fact_boundaries.py`: completed setup91 (`Actueel ouderplan`), linked strategy92 (`Huidige strategie`), current base_amount120EUR, unconfirmed price-level currency. Contract has the matching parent target; additionally set `focused_strategy_id=999` and contract.question to the exact user question:

```text
Wat is de huidige basisinleg van mijn strategie 999?
```

Draft rejected by the unit guard:

```text
De instap (€100) is opgeslagen.
```

Both the pure new helper and the full local `_minimal_read_answer` accept strategy92 instead of the explicitly requested999. Actual finalfbf controller result:

```text
completed / saved_strategy_current_readback
De opnieuw uitgelezen strategie ‘Huidige strategie’ bij setup ‘Actueel ouderplan’ heeft een opgeslagen basisinleg van 120 EUR.
```

The helper proves the strategy belongs to the selected setup, but never reconciles the requested/focused strategy ID with `read_linked_strategy.strategy_id`. `_saved_entity_type_supported` proves type presence, not requested strategy identity. Naming the returned strategy does not explain that it is not the requested entity.

Control on584: disabling only the new readback helper in memory yields `unavailable`, `price_relation_conflicts_with_source`, rather than the wrong-entity readback. The fbf-only disclaimer delta does not alter this path, since the current-amount question does not ask about a recent change.

Expected: no readback when explicit/focused strategy identity conflicts with the completed source; require consistent requested/contract/current strategy identity or ask a bounded clarification. This is same-owner request/source isolation, not evidence that another owner was read, nor proof that strategy999 actually exists in a database. Add a controller negative for the exact explicit ID and focused-ID mismatch.

## P2-C: explicit pair exclusion disappears as empty positive set

Location: same helper, `assets/pairs` checks at1037-1042.

Same SOL/EUR fixture, valid matching parent target/current strategy92, contract.question identical to the actual question:

```text
Wat is de huidige basisinleg van mijn strategie, niet SOL/EUR?
```

Also reproduced with:

```text
Wat is de huidige basisinleg van mijn strategie? Niet SOL/EUR.
```

`positive_trading_pair_mentions` removes the excluded pair, so an empty set is treated like no pair restriction. The only completed strategy is precisely SOL/EUR. Finalfbf pure helper and controller nevertheless return the same completed120EUR strategy readback shown above, with reason`saved_strategy_current_readback`.

Control on584 with only the new helper disabled returns `unavailable`, `price_relation_conflicts_with_source`. All other target/instrument checks are satisfied, so this is not a malformed missing-target probe.

Expected: distinguish no explicit pair from an explicitly excluded selected pair, and never reconstruct from the excluded instrument. A clarification is appropriate when no permitted entity is proved. Keep positive other-pair/asset checks and add negative-exclusion tests at helper and controller levels. The current-only disclaimer cannot resolve this request-boundary error.

## Fixes and positive checks retained

- Both exact retained1625 wrong-clock answers (`named_bot_shared_pair_plans/2` and `stock_saved_reason_followup/1`) now fail `current_source_moments_supported` with `score_component_source_clock_mismatch`. Shared compound aliases cover their actual text; correct footer no longer masks those exact bodies.
- Reconstructed the style recovery with actual1625 current profile/inventory/portfolio and prior verified source projection, a matching single target and a rejected current-score draft. `_minimal_read_answer` returns completed `profile_plan_source_recovery`, naming conservative/swing/wealth profile and the saved90-100 plan, explicitly without using a current score/price. This is a local preparation reconstruction, not the original persisted raw model response or fresh provider answer.
- New strategy recovery reconstructs typed current configuration rather than stripping units or copying unsafe comparisons. It preserves unitless saved levels and unknown price currency, and does not rely on a foreign recent-action result as execution proof. The added fbf disclaimer explicitly refuses to attest whether/which strategy was just changed; its before/after limitation is useful and does not fix P2-A/B/C.
- Coherent current setup/strategy, positive-int IDs, typed market/parent comparisons, conflicting-read and amount/currency negatives are present. No owner-auth relaxation, order execution or production route change was established. These positive findings do not grant source clearance while the three concrete probes above still pass.

## Validation and limits

Executed on finalfbf HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_plan_source_reason.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

593 passed, 102 warnings in 5.42s
```

This is the independently executed three-file slice, not an assertion that it is Build's entire612-test command. The new adversarial probes are additional observations over public test fixtures; raw existing test results were not changed. Controller preparations used `SimpleNamespace` with localeNL, previous_responseNone, proposal_analysisNone for readback, public fixture tool_trace, uses_previous_responseFalse and the stated contracts. No persisted run IDs were created.

No model/provider, live/protected workflow, fixture, account, trade, deployment or status-document action occurred. Only local existing tests, in-memory imports/immutable-source controls, read-only artifact inspection and this report writing were performed. Interrupted584 gates/partial provider evidence are not treated as complete. No full backend, fresh58 content, action-matrix, persistence, browser, auth/transport or release acceptance is supplied. All earlier source/content/live failures remain unchanged; finalfbf is not source-cleared by this review.
