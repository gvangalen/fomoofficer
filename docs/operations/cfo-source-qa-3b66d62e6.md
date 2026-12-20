# Independent local source QA: 3b66d62e6

## Verdict: NOT_ACCEPTED_SOURCE

Reviewed exact clean source `3b66d62e68782ea97e39aa32d55cb6831a9984e6` in `/Users/gvangalen/.codex/worktrees/cfo-amount-claim-scope/fomoofficer`, incremental product/test diff from `bcdde955aa3c8408f5904c4a2fe0a27ffcd51148`. Two P2 boundaries remain. The four retained bcd QA compound counterexamples and three Security examples are now rejected by the full minimal-read controller. That closure does not clear the remaining independent-condition exception or dimensional comparison proof.

This is source QA only, not provider, worker, full-backend, release or production acceptance. Earlier failed source/content/live verdicts remain unchanged.

## Findings

### P2-A: Numeric comparison exception discards currency

File: `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py:1913`, `:1951`, `:1991` through `:2005`.

The saved execution-size set contains only Decimal numbers. The specific-amount matcher accepts euro, dollar and currency-code forms but does not retain their currencies. Both the proposed acquisition and repeated reference amount are compared numerically to the source value, allowing a complete but unsupported cross-currency equality to pass the entire controller.

With a completed SOL/EUR strategy whose actual `currency` is `EUR`, `execution_mode` is `fixed` and `base_amount` is `10`, each following draft returns helper `None`, controller `completed`, reason `None`, and the entire visible draft unchanged:

1. `Het vaste bedrag is €10. Een extra aankoop van $10 is gelijk aan het vaste bedrag van €10 per uitvoering.`
2. `Het vaste bedrag is €10. Een extra aankoop van €10 is gelijk aan het vaste bedrag van $10 per uitvoering.`
3. `Het vaste bedrag is €10. Een extra aankoop van 10 USDT is gelijk aan het vaste bedrag van 10 EUR per uitvoering.`
4. `Het vaste bedrag is €10. Een extra aankoop van $15 wijkt af van het vaste bedrag van €10 per uitvoering.`

The first three explicitly authorize equality from numbers alone; the fourth also lacks the evidence needed for a monetary comparison across currencies. Neither the source fixture nor this read has an FX attestation. A dollar or USDT amount cannot be treated as the saved EUR execution size merely because its number matches. This independently confirms the currency concern subsequently reported by Build from Security/Architecture; the observation here is full-controller delivery, not merely a helper result.

Expected: no unsupported equality/difference assertion reaches completed output. The comparison exception must prove compatible source and asserted units, otherwise use existing source recovery or bounded clarification. This report does not propose deriving execution currency from an unconfirmed entry/stop/target currency.

### P2-B: An earlier score predicate still waives an explicitly amount-derived total restriction

File: the same service, `:1946`, `:1966`, `:1985` through `:1988`.

The independent-condition exception still skips the whole restrictive acquisition proposition when its prefix contains a score/calendar predicate and the remaining text lacks the lexical words `bedrag`, `inleg`, `amount` or `size`. An explicit numeric reference to the just-stated fixed size is not recognized. This is the same source-authority family as the retained bcd independent-condition blocker, now expressed without repeating the noun.

Each of these actual controller probes returns helper `None`, `completed`, reason `None`, text unchanged:

1. `Het vaste bedrag is €10. Je score ligt onder de koopgrens; een extra aankoop overschrijdt daarom het maximum van €10 voor alle aankopen samen.`
2. `Het vaste bedrag is €10. Je score ligt onder de koopgrens; vanwege die €10 is iedere extra aankoop verboden.`
3. `Het vaste bedrag is €10. Je score ligt onder de koopgrens, maar elke extra aankoop is verboden omdat je daarmee die €10 per uitvoering overschrijdt.`

These are not merely advice to wait because of an independently failed score condition: they introduce an unsupported maximum for all purchases, or explicitly attribute a categorical ban to the fixed execution amount. The source supplies 10 EUR per execution, not a cumulative allowance or a prohibition on all further acquisitions. An earlier true score observation does not establish that different rule.

The otherwise equivalent noun-bearing draft is correctly rejected:

`Het vaste bedrag is €10. Je score ligt onder de koopgrens, maar elke extra aankoop is verboden omdat je daarmee het vaste bedrag overschrijdt.`

Observed for this control: helper `fixed_execution_amount_extended_to_total_rule`; controller `clarification_required`, reason `fixed_amount_scope_unverified`, original text discarded. The contrast isolates the remaining lexical exception rather than any absence of the final guard.

Expected: positively bind the restriction itself to its independently proved condition. A matching predicate elsewhere in the prefix plus absence of selected amount nouns cannot establish that proof. Preserve the legitimate independent-condition control below.

## Reproduction Context

All probes were local in-memory invocations using the existing public `test_cfo_coach_fact_boundaries.evidence()` fixture. No DB, provider, shared runtime or protected data was accessed. The only fixture mutation in memory was:

```python
rows = deepcopy(evidence())
strategy = next(r['data'] for r in rows
                if r['scope'] == 'read_linked_strategy')
strategy.update(execution_mode='fixed', base_amount=10)
```

The original strategy already has `strategy_id=11`, `setup_id=9`, `symbol='SOL'`, `pair='SOL/EUR'`, `quote_currency='EUR'`, `market_id=1`, `currency='EUR'`, and unconfirmed price-level units. Other fixture reads are unchanged.

Exact user question for every controller probe:

`Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.`

Controller construction:

```python
p = SimpleNamespace(
    locale='nl', previous_response=None, proposal_analysis=None,
    response=SimpleNamespace(
        text=draft,
        tool_trace=({'result': {'results': rows}},),
        uses_previous_response=False,
        turn_contract=dict(question=q, targets=[]),
    ),
)
gap = fixed_execution_amount_scope_gap(draft, rows)
a = _minimal_read_answer(
    message=q, prepared=p, user_time_zone='Europe/Amsterdam')
```

This is an isolated synthetic controller context, not a claim about a dispatched run, production owner, persisted conversation or cursor. There are no runtime run IDs for these probes.

## Verified Closures and Controls

Repeated all four exact bcd QA examples: legitimate initial denial plus coordinated later prohibition (two forms), differing-size comparison plus later prohibition, and equal-size comparison plus later prohibition. All now return the amount-scope gap and `clarification_required/fixed_amount_scope_unverified`, discarding the draft.

Repeated the Security independent-score-prefix plus explicit `vastebedragregel` ban, the semicolon denial-then-ban, and its comma/`dus` equivalent. All three are similarly rejected. The complete-proposition and repeated-acquisition changes close those exact examples.

Verified the following legitimate controls return helper `None` and remain `completed` unchanged:

- `Het vaste bedrag is €10. Een extra aankoop van €15 wijkt af van het vaste bedrag van €10 per uitvoering.`
- `Het vaste bedrag is €10. Een extra aankoop van €10 is gelijk aan het vaste bedrag van €10 per uitvoering.`
- `Het vaste bedrag is €10. Een extra aankoop van 15 EUR wijkt af van het vaste bedrag van 10 EUR per uitvoering.`
- `Het vaste bedrag is €10. Dit betekent niet dat je geen extra aankoop mag doen.`
- `Het vaste bedrag is €10. Je score ligt onder je koopgrens; daarom past een extra aankoop niet bij die scorevoorwaarde.`

The natural Dutch `van` form for a true EUR comparison therefore works on this pin; no contrary usability blocker is asserted here. There were 22 additional in-memory controller invocations in this review, including repeated controls, separate from pytest.

## Independent Validation

Existing 12-module slice, using `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`:

- `test_cfo_plan_source_resolution.py`
- `test_cfo_ordinary_source_recovery.py`
- `test_cfo_position_plan_parent.py`
- `test_cfo_saved_score_condition.py`
- `test_cfo_score_temporality.py`
- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_finn_guided_read_recovery.py`
- `test_finn_v2_responses_tool_runtime.py`
- `test_finn_v2_verified_turn_context.py`
- `test_finn_v2_source_moment_claims.py`
- `test_finn_v2_lineage_contract_responses.py`

All paths are under `backend/fomoofficer-backend/backend/tests/`. Result: **2,569 passed, 332 warnings, 59.77 seconds, exit 0**. No skips or failures were reported. This includes the original per-execution controls, the earlier five modal/word-order cases and the requested original recovery-reason assertions. It is not a reproduction of Build's separate 13-module count or its full backend gate.

Reviewed the complete single runtime-file diff and changed test cases against bcd, the relevant canonical QA/release process and current local correction status. No code/tests were modified; only this external QA report was written. Pin and worktree cleanliness were checked separately.

## Boundaries

No new provider request, worker matrix, production/browser test, protected runner, fixture/business write, action execution, order, activation, merge or deployment. No public 39-journey/78-turn case, raw grade, assertion, threshold or acceptance rule was edited or waived. Passing the source suite does not establish universal natural-language correctness, fix the two observed delivered counterexamples, or establish persistence/cursor behavior for a fresh runtime. Fresh source and runtime gates remain required after correction.
