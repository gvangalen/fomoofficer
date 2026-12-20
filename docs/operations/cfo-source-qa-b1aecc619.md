# Independent local source QA: b1aecc619

## Verdict: NO_BLOCKER_SOURCE

Exact reviewed clean source: `b1aecc619332cf4c830b8c4d30fdd0d7471fb4f7` in `/Users/gvangalen/.codex/worktrees/cfo-factual-field-relations/fomoofficer`, branch `codex/cfo-factual-field-relations-20261220`. Reviewed the complete runtime/test delta from `242c3cf28aad4c7187b614f81b81e3463a7df670`.

No additional blocking finding was established in this bounded review. Both retained relational counterexamples are closed in the whole controller, including the inherited source-time fallback. A correct source-verified indicator/component answer is still deliverable unchanged. This is source clearance, **not** a new provider/full78/worker/backend/release or production verdict. The earlier failed242 source report, focused2426/6 adjudication, prior full78 failures and unchanged nonblocking amount-copy P3 remain retained.

## Verified P2 Closure

The former word-removal proof in `backend/fomoofficer-backend/backend/services/finn_v2_source_moment_partial.py` is replaced by a fullmatch grammar for independent coordinated fields. It no longer erases `van` to make `score van de oudste indicatorbron` appear equivalent to `benchmarkscore en oudste indicatorbron`.

`_factual_score_request_fields` distinguishes:

- supported independently coordinated benchmark/source-time/availability fields;
- recognized `oldest_indicator_score` relations, which are not covered by the benchmark/time renderer;
- uncovered factual score requests (empty set);
- other intent/request types (`None`), which retain their existing handling.

The factual pair selector now requires covered fields as well as its existing factual intent and current instrument proof. `render_source_moment_partial` checks the same field contract at entry, so the later generic source-time fallback cannot silently turn a relation/component request into a benchmark-only answer after the early route refuses it.

The new run-service branch after failed source recovery asks the bounded Dutch indicator-score-versus-measured-value question for the recognized oldest-indicator-score relation. It does not publish an unproved component value, invent a benchmark answer, acquire a new source or authorize an action.

### Whole-Controller Reproductions

Repeated the exact two questions from independent242 QA:

1. `Wat is de score van de oudste indicatorbron voor BTC/USDT? Lees alleen.`
2. `Welke score is van de oudste onderliggende meting voor BTC/USDT? Lees alleen.`

Used the public `time_only_score_read()` fixture with BTC/USDT market21, benchmark41.7 and oldest `2026-12-17T00:00:54+00:00`; added the same explicit reported components and indicator evidence as the earlier probe: DXY/macro20 at00:00:54UTC, RSI/technical25 and price/market80 at00:10:54UTC.

Draft: `De oudste indicatorbron is DXY, met score 20. De benchmarkscore is 41,7. Die ligt onder de band van je plan.`

For both questions, observed:

- independent-field certificate empty;
- requested field is exactly `oldest_indicator_score`;
- `factual_score_read_pairs` refuses benchmark/time projection;
- direct `render_source_moment_partial(..., require_facts=True)` returns `None`;
- `_minimal_read_answer` returns **clarification_required / indicator_score_relation_unverified**;
- complete visible question: `Wil je de toegekende indicatorscore of de oorspronkelijke meetwaarde van de oudste bron weten?`

The rejected text is not retained and benchmark41.7 is not substituted for the requested indicator score. This closes the actual delivered loss measured on242, not only the pure helper certificate.

## Positive and Negative Controls

Fifteen additional in-memory controller invocations were performed, separate from pytest, using the existing public source fixtures. The two retained negatives are included in those15.

Positive current-only recovery controls:

- `Wat is de benchmarkscore voor BTC/USDT en de oudste indicatorbron? Lees alleen.`
- `Wat is de BTC/USDT-score? Lees alleen.`
- `Ik bedoel BTC/USDT, niet BTC/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.`

With the same unasked plan contamination, each completes with the correct41.7 and17Dec01:00:54CET, selected positive pair only, and no plan/scoreband question. The article-before-bound-pair form is accepted rather than made unavailable. No old prior-plan fact is used as current score evidence.

Uncovered/negative requests tested: additional components, an explanation of why the score is low, weighting, direct negative instruction not to show the score, user `@pair@` placeholder, an added buy request and a historical/yesterday request. They receive no benchmark/time certificate, no factual-pair authorization and no source-only partial from this renderer. With the deliberately source-incomplete/contaminated draft, the controller refuses completed delivery rather than silently dropping the extra request. Their ordinary resolver/answer paths are not claimed universally successful by that refusal test.

Three correct-answer controls verify that the ordinary delivery path is actually preserved:

1. Request for benchmark plus components; truthful draft states BTC/USDT41.7, macro20/technical25/market80 and correct oldest17Dec01:00:54CET. **completed, reason None, text unchanged**, including all requested components.
2. Request for score of oldest indicator source; truthful draft states `De oudste indicatorbron is DXY, met macro-score 20` and correct full oldest clock. **completed, reason None, text unchanged**. Thus a source-verifiable answer is not forced into clarification merely because the request is relational.
3. Ordinary last-available BTC/USDT benchmark/time answer. **completed, reason None, text unchanged**.

These are synthetic local controller tests, not actual dispatched conversations or a new real-provider sample. They have no runtime run IDs and do not attest persistence/cursor behavior.

## Guard and Scope Review

- The grammar handles explicit pair tokens, supported independent field coordination and complete read-only directives; user placeholders and unconsumed extra fields do not become proof. It does not add component/weight/indicator numerical authority.
- Original positive/negative pair resolution, strict market identity, catalog checks, completed-row coherence and factual/read-only preprocessor boundaries remain. The patch changes field eligibility, not owner/source acquisition.
- All callers of the shared partial renderer pass through the new entry check for factual score requests. The existing final source-time/entity/profile/price/amount/currency/turn-contract verifiers remain before delivery; no verifier was bypassed to make the two relation tests pass.
- The targeted clarification carries matching visible text, clarification question/reason and current evidence. It is an uncertainty question, not a component-score claim. No new operation, action, tool, storage or authentication contract was introduced.
- Stored profile/entity quotations and source-clock protection code are unchanged. Existing quote-goal assertions run unchanged in the regression slice; neither the prior four reported failures nor a count alone is used as clearance.

## Independent Test Result

Command: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` with the following existing files under `backend/fomoofficer-backend/backend/tests/`:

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

Result: **2,641 passed, 332 warnings, 63.39 seconds, exit0**, no skips/failures reported. This includes the five added parameterized cases and all original assertions in these modules. It is QA's12-module result, not a reproduction of Build's separate13-module2694 count or the full backend.

## Limits

No product or test changes, real provider requests, shared/runtime/production DB access, protected fixtures/runners, business writes, browser/production tests, orders, activation, merge or deployment by QA. Only this external report was written. Exact HEAD/clean worktree and `git diff --check` were verified.

No public39-journey/78-turn case, raw grade, rubric, gate, threshold or permission was changed or waived. A narrow fullmatch grammar is intentionally not universal natural-language parsing; unrecognized forms retain normal handling instead of acquiring reduced-answer authority. Fresh full backend/provider78/worker gates and independent live QA remain separate required evidence. No new focused provider artifact was assigned onb1 during this review; the old2426/6 acceptance is not transferred to this source.
