# Read-only Architecture review: integrated score source repair

Frozen source: `902a31406c14b707f0288ad3cf32c4ac2016e729` (score repair plus merged operations changes).

## Verdict

No remaining structural blocker found in the reviewed score provenance flow. The repair stays within the established source-moment contract and does not change Score 2.0 eligibility, source-specific TTLs, market resolution, action permissions, or portfolio calculations.

## Checks performed

- Inspected `score_temporality`, `score_claim_contexts`, `score_snapshot_claims_supported`, `complete_score_source_moments`, and `repair_score_source_clause`, plus their integration in the minimal answer path.
- The completion path uses the same numeric/pair parser as verification. It requires a completed owner read, exact catalog pair, numeric score, an eligible policy status and a valid scored-source clock. It places the attested oldest-source moment next to the relevant score clause, retaining Markdown. It declines to append when an explicit oldest-source claim or dated `bronmetingen` clause is already present, preventing a correct appended clock from laundering an incorrect existing clock.
- The targeted repair runs only after a hard source check fails. It selects one exact `(pair, market, score, oldest source)` attestation, replaces one explicit incorrect score-source clause including an unsupported `of later`, and refuses historical-score questions, wrong pair/value, missing/future/unavailable source, multiple source clocks, and clock clauses about quote, report or read time. The corrected text itself must pass the central source checker; the caller then continues the ordinary fact and safety checks. It does not rewrite plan conclusions or advice.
- Prior score metadata remains tied to the runtime's owner/conversation-bound preceding turn. Exact current pair/market reads replace prior source evidence; distinct pair clocks are not interchangeable. Identical duplicate reads of one score/source/policy are deduplicated.
- The merged operations changes are outside this score-answer review. They do not appear in the score provenance code path inspected here.

## Limits

This was a read-only source review. I did not independently run the stated 66 focused tests, full backend/frontend suites, 38-turn provider matrix, CI, or authenticated live QA. Those remain release gates. Natural-language source repair is deliberately bounded; unsupported wording should fall through to existing typed recovery rather than be inferred from another clock or pair.
