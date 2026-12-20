# Independent Security and structural source review — NOT CLEARED

## Baseline and scope

Reviewed clean commit `7090c03776b6dae9754102ddc02d1f6ee7a48115` in `/Users/gvangalen/.codex/worktrees/cfo-context-parity-baseline-answer/fomoofficer`, incrementally against previously reviewed `5a165a88203909d71fa36c0ac61b1aae8725803f`. Read canonical Security/Architecture guidance, the release goal and prior frozen review, the changed source and public tests. This is a source review only; no provider, production, HTTP, protected QA, DB or broker access.

## Own checks

- Inspected `visible_score_baseline_asserted` and its two controller call sites, the B20 typed per-bot decision clock projection, and the unchanged partial owner subject, semantic Paper-history render view and cost/valuation boundaries from 5a.
- Executed `test_cfo_context_parity_repair.py` and `test_cfo_verified_score_comparison.py`: **115 passed**. These passes do not cover the counterexample below.
- Built public in-memory prior/current score reads using `prior_response()` (prior source 50, current 25, same owner/conversation/immediate), and exercised the real `_minimal_read_answer` controller.

## P2 source-authority blocker: retracted visible baseline is accepted

The new `visible_score_baseline_asserted` admits any additional sentence matching a broad `neutral_owner_fact` subject, provided an attested score source clock is elsewhere in the visible answer. It does not prove that the additional sentence is neutral about the preceding score.

With the previous visible answer:

> De score was 50. De oudste indicatorbron was 2026-12-18 14:02:08 CET. Je plan zegt dat dit niet zo is.

(the clock is the public fixture's exact attested oldest observation), the helper returns `True`. On `Is de score voor ditzelfde plan veranderd sinds je vorige antwoord? Lees alleen.`, `_minimal_read_answer` then returns **completed `score_read_comparison`**, saying the score moved from 50 to 25. `Het plan herroept die waarde.` in the third sentence yields the same result. Those previous visible answers withdraw the positive score claim; the source read alone is not a confirmed score in the answer the user asked about. This recreates the previously reported B46 error through the newly permitted free owner-fact clause.

**Required boundary:** only an entire, positively asserted visible score answer with additional clauses proven as exact typed owner/source facts may serve as a baseline. A free sentence containing `plan`, `bot`, `profiel` or `positie` is not that proof. Otherwise use the existing `score_comparison_prior_answer_missing` clarification with fresh current facts. A lexical denial list would leave the same semantic hole.

## Other scoped findings

B20 now gives each bot its own source-derived `decision_at` in the same proposition as that bot's ID. The common source-time verifier accepts the attested time and rejects a one-hour alteration in the public controller test. Missing time is labelled unconfirmed and conflicting observations for the same bot are not selected. The two-bot result does not infer a plan link or execution from pair equality. I found no separate clock/owner authority bypass in this incremental B20 change.

The 5a Paper-history semantic view still retains the original trace for audit and final source checks; its shadow trace is used for typed current-plan rendering only. The partial clarification subject remains server-derived from owner-scoped current reads and is reread on follow-up. Registered cost remains independent of valuation availability and is not an acquisition/fill claim. No new action, auth, endpoint, tool, exchange or broker permission appears in the 7090 delta.

## Structural conclusion and next step

**7090 is not source-cleared and must not proceed as a release candidate.** The broad `neutral_owner_fact` acceptance is a structural authority problem: it treats arbitrary prior assistant prose as a certified owner fact. Reuse an exact typed renderer/source certificate for any allowed additional clause, or fail closed to the useful current-source clarification. Re-review the next pinned source and rerun full validation; no result from 7090 proves that successor. The 115 passing tests and this review are not local provider, CI, deployment or live QA acceptance.
