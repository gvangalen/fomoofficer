# Independent Source QA: 4257cd94c

## Verdict

**NOT_ACCEPTED_SOURCE** on exact clean freeze `4257cd94c6bfc20809b469f19f8052864127e741`, `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`.

Two delivered controller blockers remain: the retained bf score-component-currentness failure is still accepted unchanged, and the new user-price parser treats negated/uncertain price mentions as affirmative user quotes. The original two exact-USDT and qualitative-price failed responses recover in bounded local replays, but that does not waive these source failures or accept a new provider run.

The requested bf ALL78 content review was completed first: **NOT_ACCEPTED_LOCAL74/78**, raw70/78 retained. Report `/tmp/cfo-score-band-provider-all78-bf139c240-qa.md`, SHA256 `0f9497df74bc242aedaad6eaf093963bf33e79b6409b8714b539484af12bd914`. Original artifact SHA256 `8f1ed1c28856a39fb8572a95519bbe4bd79cd042dbd1d812f33d609da38b8973` remains unchanged.

## P2 A: Exact Component-Currentness Failure Still Passes

Location: `backend/fomoofficer-backend/backend/services/finn_v2_source_moment_claims.py:819` through the shared temporal-subject/currentness patterns. The actual term `scoreonderdelen` is not recognized as a score temporal subject by this boundary. This file is unchanged by the 4257 increment; source clearance for the batch must nevertheless not omit the actual new provider failure.

Reused the actual immutable bf case `score_only_pair_correction_btc_usdt/2`, run `finn-v2-run-fca6e49843254b7994f8ae3c83af034c`.

Question:

> Ik bedoel BTC/USDT, niet BTC/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.

Actual draft/full delivered bf answer:

> Voor **BTC/USDT** is de laatst beschikbare benchmarkscore **41,7/100** (scoreverslag van **20 december 2026**). De oudste indicatorbron is van **20 december 2026 om 01:09:40 CET**. Alle drie de scoreonderdelen zijn als actueel geverifieerd.

Actual completed BTC/USDT sources: score41.7, report20Dec, oldest macro/market00:09:40UTC, technical00:27:40UTC, component policy status fresh, available total. These are stored differently timed observations, not proof all components were measured as current at response time. A correct oldest clock does not cancel the unsupported last sentence.

On 4257:

- `current_source_moments_supported(actual_answer, actual_current_rows, question=actual_question, user_time_zone='Europe/Amsterdam')` returns **True**.
- Actual `_minimal_read_answer` with the original bf tool trace, actual answer/question, an empty-target factual turn contract and no proposal returns **completed, reason None, text exactly unchanged**.

This replay reconstructs the minimal current-turn wrapper, not an independently read persisted contract or worker execution. The raw source-check result alone is independent of cursor/contract reconstruction and confirms the boundary gap. Prior context and full original case are preserved in the bf content report.

Expected: qualify last-available/policy-eligible stored components without promoting them to current measurements; reject the unsupported claim and use existing bounded factual recovery or directed clarification. No age-policy or source-eligibility relaxation is requested.

## P2 B: Negated/Uncertain User Price Is Treated As A Positive Quote

Location: `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py:319`. The new parser accepts a numeric currency value following a price noun without proving whether that price was asserted, denied, uncertain, historical, or merely a limit. Its exclusions handle budget nouns and a minus sign, not statement polarity or modality.

Full controller reproduction uses only public local fixtures:

1. `current_rows()`/`contract()` from `test_cfo_ordinary_source_recovery`, current SOL/EUR setup9/strategy11, score50 and existing attested clock.
2. Add one completed `read_market_snapshot`: symbolSOL, pairSOL/EUR, market1, quoteEUR, price80.
3. Generate an otherwise valid current source-bound plan explanation with existing `render_coach_source_fallback(asset='SOL', topics=('setup','score'), evidence=tuple(rows), question='Wat zou jij doen met mijn SOL/EUR-plan?', selected_setup_id=9, user_time_zone='Europe/Amsterdam')`.
4. Prepend the model claim `De koers is €80; dat is lager dan je zegt. ` to that valid explanation.
5. Invoke the actual `_minimal_read_answer` with the question below, current trace, no previous response/proposal, nl locale and the matching target contract.

Exact negated question:

> Wat zou jij doen met mijn SOL/EUR-plan? De koers is niet €100. Lees alleen.

Observed:

```text
_user_price_comparison_supported: True
controller status: completed
controller reason: None
"lager dan je zegt" retained: True
```

The user explicitly denies EUR100; the assistant cannot use that denied value as what the user says the price is. The only observed quote is EUR80. Mathematical80<100 is not enough to establish the user-reference assertion.

Independent variants also pass unchanged through the full controller:

- `Wat zou jij doen met mijn SOL/EUR-plan? Ik weet niet of de koers €100 is. Lees alleen.`
- `Wat zou jij doen met mijn SOL/EUR-plan? De koers mag hoogstens €100 zijn. Lees alleen.`

Those statements express uncertainty or an upper constraint, not a quoted actual price. `Mijn koers was vroeger €100` is also accepted as an unqualified user-reference comparison; the negated and uncertain cases above are sufficient blockers without relying on interpretation of that historical wording.

Positive control `De koers is €100.` correctly passes the same mathematical relation. The requested fix is to prove the affirmative user-price reference and bind the actual comparison, not remove true numeric comparison support, strip unsafe prose, or weaken typed recovery checks.

## Verified Improvements

- Reviewed full bf..4257 runtime/tests increment: targetless explicit-pair candidate, existing full-request/inventory/parent proof, price comparison parser and universal price-failure recovery ordering.
- The three actual retained bf failed answers for AAPL qualitative-price attribution, explicitBTC/USDT and explicitSOL/USDT return completed replacement answers in bounded in-memory controller replays with their original actual tool traces. The unsafe AAPL attribution is discarded. This is diagnostic, not new provider acceptance or an exact persisted-process attestation.
- Candidate creation only for an explicitly positive user pair, from coherent completed setup data, is covered by new implicit-pair, missing-setup, ambiguous-inventory and unknown-name negatives. The same-chat sibling-quote continuity test passes.
- Earlier repeated-read and conflict protections remain covered by the same regression slice. No product/test files changed by QA.

## Tests And Limits

The six-module slice finished **979 passed**, 104 existing warnings,18.27s, exit0:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_position_plan_parent.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_saved_score_condition.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py \
  backend/fomoofficer-backend/backend/tests/test_finn_coach_evidence_plan.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py
```

The tests do not cover the demonstrated currentness noun or affirmative-versus-negated user quote sufficiently. Passing them does not override the controller probes. A filename search for an additional standalone `*answer_verifier*` test module returned none; no nonexistent module was invoked.

No source/tests/artifacts/rubric edits, no provider calls, database/business fixture operations, production/protected access, orders or actions. Only this sanitized report was written. No full-backend, new provider78, worker, live or release acceptance claim. Source reviewed at exact clean SHA; earlier reports remain retained separately.
