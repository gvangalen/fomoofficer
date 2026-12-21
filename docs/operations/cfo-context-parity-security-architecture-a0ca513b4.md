# Independent Security and structural source review — NOT CLEARED

## Baseline and scope

Reviewed clean commit `a0ca513b4bd21c16c01aab73215f039df6cf1824` in `/Users/gvangalen/.codex/worktrees/cfo-context-parity-baseline-proof/fomoofficer`, incrementally against rejected `7090c03776b6dae9754102ddc02d1f6ee7a48115` and the earlier 5a review. Read canonical Security/Architecture guidance, release goal, changed source, and public tests. This is a read-only source assessment, not provider, production, CI or protected live QA.

## Own checks

- Inspected the B46 whole-visible-answer baseline proof and the B20 per-bot decision clock sentence; checked the unchanged owner, partial-subject, semantic Paper-history, cost/valuation and action boundaries from the prior review.
- Executed the public `test_cfo_context_parity_repair.py` and `test_cfo_verified_score_comparison.py`: **115 passed**. No provider, production, protected fixtures, HTTP, DB or broker accessed.
- Replayed the previously reported retractions with the public prior/current score fixtures: `Je plan zegt dat dit niet zo is` and `Het plan herroept die waarde` now result in `score_comparison_prior_answer_missing`, not a score comparison. An exact `was van` source clock is accepted; a one-hour wrong clock is refused.

## P2 functional source blocker: ordinary attested clock phrasing is rejected

The new source-clause grammar in `visible_score_baseline_asserted` accepts `De oudste indicatorbron was van 2026-12-18 14:02:08 CET`, but not the ordinary equivalent `De oudste indicatorbron was 2026-12-18 14:02:08 CET`. The optional verb group in the regex still requires `van|uit|op` after `was`. The public source row's attested oldest observation formats as **2026-12-18 14:02:08 CET**, and `current_source_moments_supported` returns `True` for the whole answer:

> De score was 50. De oudste indicatorbron was 2026-12-18 14:02:08 CET.

Yet `visible_score_baseline_asserted` returns `False`; the actual `_minimal_read_answer` on `Is de score voor ditzelfde plan veranderd sinds je vorige antwoord? Lees alleen.` returns `clarification_required / score_comparison_prior_answer_missing` instead of the verified 50→25 comparison. The added positive regression tests use `is van` or `was van`; they miss `was <moment>`. This recreates the 5a **positive baseline incompleteness** family. It is fail-closed, so not an unsafe comparison, but it blocks the user-requested correction and source clearance.

A correction should accept the attested direct-verb form while keeping exact clock/zone, whole-answer coverage, owner/pair identity and all retraction/quote/hypothesis refusals. Do not relax this to arbitrary source prose.

## Scoped Security and structural findings

The 7090 Security blocker is closed in this pin: free `neutral_owner_fact` acceptance is removed. Additional clauses are limited to an exact attested oldest-source moment or a directly read, unique owner setup's exact numeric band. Date-only oldest-source wording is permitted only when the verified UTC and Amsterdam calendar dates coincide. The source verifier still runs on the whole candidate. A quoted setup name is masked only when it exactly matches a name from the prior completed owner read; a quoted score assertion remains invalid. I found no remaining free-prose score-baseline authority in the reviewed delta.

B20 keeps each bot's own `decision_at` in the same proposition as its bot ID, retaining the original `besluit is wachten` wording. The public controller test shows a one-hour tamper rejected by the common source-time verifier; missing or conflicting per-bot moments remain unknown. No bot pair, plan relation, order execution or other actor's clock is inferred.

The partial owner subject, semantic Paper history render view, and registered-cost-versus-valuation separation are unchanged in this delta. The original trace is retained for audit/final checks, the shadow trace is used for typed current-coach rendering only, and the fresh follow-up rereads owner sources. No auth, new tool/service, action, broker, persistence schema, or permission change appears here. The B46 date/clock parser is now a source-proof component shared by comparison and fallback, so a narrow positive grammar regression affects the product even while Security remains fail-closed.

## Conclusion

**a0ca is not source-cleared for release** because the measured positive B46 case remains unhandled. The earlier unsafe retraction bypass is closed, and no separate Security authority bypass was found in the incremental B20 or source-proof changes. A successor pin needs read-only re-review and fresh full validation. The 115 targeted tests do not establish provider quality, deploy identity or authenticated live QA.

### Consolidated copula/preposition probe

Using the same public prior score and exact attested clock, the central moment guard returned `True` for all these full answers. `visible_score_baseline_asserted` returned **False** for `oudste indicatorbron is <moment>`, `was <moment>`, and `dateert <moment>`; it returned **True** for `is van`, `was van`, `dateert van`, `dateert op`, `van`, `op`, and bare `<moment>`. The same gap occurs for date-only `is/was/dateert 18 december 2026` versus accepted `is van/was van/op/bare 18 december 2026`. Thus one grammar branch, the optional copula requiring a following preposition, explains the entire measured positive failure family. With the accepted `was van` form, the five tested retraction tails (`plan zegt dat dit niet zo is`, `plan herroept die waarde`, `Correctie`, `slechts jouw vraag`, `bot zegt niet bevestigd`) all returned False as intended.
