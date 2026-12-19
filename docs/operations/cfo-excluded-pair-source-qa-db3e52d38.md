# Independent incremental source QA: db3e52d38

## Verdict

**NO BLOCKER in the reviewed source increment.** The retained name/composite-reference P2 is closed by full-request recognition rather than ignoring unknown reference text. The exact negative controller probes fail closed; intended current-config positives remain accepted. This is limited source clearance, not a fresh58-turn content or live acceptance.

Exact HEAD verified before/after validation: `db3e52d38f70ff134cbc356cc1b6798077acbb8b`.
Baseline: `bb96be04e4f232f38a5ea4af6d70468aa6c35dc2`.
Worktree `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer` was clean at verification. No code/tests were modified; only this report was written.

## Source assessment

- The prefix/tail/last-adjective name heuristics are removed. A fullmatch now recognizes the entire narrow current-amount request or the bounded post-change current-read request. Unknown names, extra clauses and composite references cannot become absent selectors.
- Accepted identity alternatives are source-derived exact escaped names with supported quote wrappers, exact positive source strategy ID, or an understood unqualified/current-strategy reference. Case/whitespace normalization retains punctuation in the actual name; regex metacharacters in the stored name are escaped.
- Focused/explicit/target strategy IDs, focused parent, contract name constraints and completed coherent setup/strategy/pair/market proof remain required. Pair exclusions and no-advice/no-mutation restrictions remain in place.
- The helper still reconstructs typed current values after rejecting unsafe price-unit prose; it does not strip model units, carry unsupported relations into recovery, infer a before/after diff, or certify an executed action. The post-change opening explicitly says the current read cannot establish whether/which strategy just changed.
- ReturningNone for an unknown request leaves it to the existing resolver/clarification path; the fallback does not try to resolve arbitrary owner objects from unmatched prose. No extra reads or product/auth/action paths were introduced by this increment.
- No additional concrete blocker was established in this source delta. The grammar is intentionally bounded; broader natural-language coverage must be evaluated through the existing primary path/provider matrix, not assumed from source clearance.

## Independent controller matrix

Used the existing public `current_strategy_readback_fixture('SOL','SOL/EUR',2)` from `test_cfo_coach_fact_boundaries.py`: completed setup91 `Actueel ouderplan`, current strategy92 `Huidige strategie`, amount120EUR and unconfirmed price-level currency. Contract has coherent parent target, focused_strategy_id92 and the actual question. Preparation uses localeNL, previous_responseNone, proposal_analysisNone, uses_previous_responseFalse, fixture current tool_trace and rejected-unit draft `De instap (€100) is opgeslagen.`

Fresh `_minimal_read_answer` observations ondb3e:

| Actual question | Observed result |
|---|---|
| `Wat is de huidige basisinleg van mijn strategie ‘Andere strategie’?` | unavailable / price_relation_conflicts_with_source; no substitute120EUR |
| `Wat is de huidige basisinleg van mijn ‘Andere strategie’?` | unavailable; no substitute strategy |
| `Wat is de huidige basisinleg van mijn strategie? Ik bedoel ‘Andere strategie’.` | unavailable; no substitute strategy |
| `Wat is de huidige basisinleg van mijn andere opgeslagen strategie?` | unavailable; no substitute strategy |
| `Wat is de huidige basisinleg van mijn strategie? De naam is Andere opgeslagen strategie.` | unavailable; no substitute strategy |
| `Wat is de huidige basisinleg van mijn strategie 999?` | unavailable; no substitute strategy |
| `Wat is de huidige basisinleg van mijn strategie, niet SOL/EUR?` | unavailable; no excluded-strategy readback |
| `Wat is de huidige basisinleg van mijn strategie 92?` | completed / saved_strategy_current_readback; correct120EUR |
| `Wat is de huidige basisinleg van mijn ‘Huidige strategie’?` | completed; correct120EUR |
| `Wat is de huidige basisinleg van mijn opgeslagen strategie?` | completed; correct120EUR |
| `Wat heb je zojuist veranderd en wat bleef gelijk? Controleer de opgeslagen strategie.` | completed current120EUR, explicit inability to establish what/which strategy just changed |

The seven negative cases return none of the wrong entity's amount/configuration, rather than merely attaching a disclaimer to it. Four positive cases retain the intended functionality. Existing tests also retain exact quoted-punctuation name positives/negatives, matching ID variants, compound source-clock checks, preparatory-vs-completed check negatives and portfolio coherence boundaries.

These are in-memory controller probes with public test data, not provider outputs or persisted runs. No source was patched to obtain the results.

## Validation and limits

Executed on requested HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_plan_source_reason.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

637 passed, 102 warnings in 6.32s
```

This is the independently executed three-file slice, not Build's full656-test command. The source/test delta retains earlier public provider cases and thresholds; this review makes no fresh provider-content acceptance claim.

No provider, database, production/protected fixture, account, trading, deployment or status-document action occurred. Only local existing tests, in-memory probes, read-only source inspection and this report writing were performed. Full backend/action/provider58 gates, persistence, browser and live auth/transport were not run here. All earlier failed source/content/live reports remain unchanged, includingbb96 and1625 local55/58. A new complete58-turn artifact still requires independent content assessment before release acceptance.
