# Independent Security and structural source review

## Baseline and scope

Reviewed clean commit `5a165a88203909d71fa36c0ac61b1aae8725803f` in `/Users/gvangalen/.codex/worktrees/cfo-context-parity-repair/fomoofficer`, relative to deployed `5cd69a8f7fd0952146a100cf86a4ed459e248103`. Read the canonical `docs/agents/security.md`, `docs/agents/architecture.md`, the release goal, the service changes, the public synthetic tests, and the matrix preservation/QA design notes. This review covers the nine disclosed context-parity repair families as a source boundary, not authenticated live behavior or all CFO answers.

## Own checks

- Inspected catalog compound normalization, owner subject proof and prior-turn loader, Paper-history semantic projection and raw final guards, two-bot decision projection, valuation versus registered cost, and visible score baseline comparison.
- Executed the public `test_cfo_context_parity_repair.py`, `test_cfo_coach_quality_shared_owner_matrix.py`, and `test_cfo_verified_score_comparison.py`: **118 passed**. No protected fixtures, provider, production, HTTP, DB, or broker accessed.
- Independently reproduced two B46 false-positive visible baselines in the development tree: a denied/quoted score and a score retracted in a later sentence. On the exact reviewed commit I reran those forms plus a positive single-sentence baseline. All four misleading forms now return `score_comparison_prior_answer_missing`; `De score was 50.` still permits source-verified 50→25 comparison.
- Independently probed a current AAPL coach turn with a same-asset/same-bot incidental Paper fill: the source-projected plan answer retained AAPL/USD and the 90–100 band, and the provider's unsupported UTC execution time did not survive. The committed tests also cover an unrelated same-asset fill for the held BTC/EUR plan, mixed historical execution and current-plan requests, an explicitly excluded pair, a wrong page bot, and a two-bot pair mismatch.

## Security findings

**No scoped source blocker found on this commit.**

The Paper-history exception requires a read/evaluate turn with no proposed action, a proven current owner/parent subject, and a recursively generated typed answer from a temporary trace whose Paper fill details are removed. The original trace is retained as delivered evidence. Before returning, the code checks owner-source conflicts on the original evidence, coverage, cost wording, score condition, source moments, entity/profile/price/amount/currency claims and the turn contract. The shadow recursion becomes nonhistorical because its Paper fill arrays are empty; it introduces no additional read, model, execution or storage authority. Historical execution questions retain the existing typed Paper boundary. The current-subject proof also supplies the generic-bot uniqueness condition used by the normal finalizer; it cannot select a page/default bot by itself.

The two-bot path treats each saved decision as an independently labelled bot fact. It does not infer a plan or executed order from pair difference. A bound pair remains the source row's pair; an unbound bot is explicitly unconfirmed. Action requests do not enter this read-only projection. Registered Paper cost is reported separately from current valuation, requires a finite nonnegative stored value and coherent owner portfolio rows, and states that cost does not prove an original purchase or order link.

The B46 baseline is now a **whole previous visible answer** positive score sentence matching the prior source value, alongside the existing immediate same-owner/conversation and exact instrument/market/source policy checks. A quoted, denied, conditional, retracted or other-pair score cannot donate a baseline. Changed plan is clarified instead of compared as the same plan.

Partial answer continuation persists only a setup identity recomputed from owner-read current sources and an exact target/name/pair. The prior turn is loaded by owner and conversation, marked immediate by the preceding-run query, and fresh plan/score/bot sources are read on the follow-up. Neither a stale score nor an action/confirmation is carried into the next turn. No auth, endpoint, tool, executor, broker, or trading permission changed.

## Structural assessment and limits

The new semantic trace is a *render-only projection*; the original trace remains the evidence/audit object. It runs one additional in-process answer derivation, with no external service call. This is a bounded but complex seam inside `finn_v2_run_service.py`. The repeated source/claim checks should eventually be consolidated so future changes cannot make shadow and ordinary paths drift. That is a maintenance risk, not a demonstrated blocker on this pin.

The 54-journey/100-question matrix, original 45/84 cases, six axes, four hard failures and 10/12 threshold are documented as preserved. I reviewed the public matrix design and its test result, but did not run its real-provider matrix or independently inspect protected QA material. The 118 tests and this source review do **not** establish provider quality, CI, deployment identity, authenticated browser acceptance, polling/SSE, or historical B34. Continue with Build's full gates and independent QA on the exact immutable SHA.

## Post-review QA findings on this frozen commit

After this scoped Security/structural review, independent QA reported two **functional source blockers** on the same SHA: (1) the strict whole-answer baseline rejects a valid positive score sentence followed by an ordinary source-clock sentence, and (2) the two-bot projection does not include each bot's saved decision timestamp/date. These are QA findings received after my own checks; I did not independently reproduce them in this review. They make `5a165a882...` **not releasable**, even though I found no separate Security authority bypass. Any corrective source commit needs a fresh scoped Security/structural review and fresh full gates. The 118 own test passes do not override these failures.

I then independently confirmed the shape of both QA failures with public in-memory probes, without changing source. A source-correct preceding answer `De score was 50. De oudste indicatorbron was 2026-12-18 14:02:08 CET.` is rejected by `visible_score_baseline_asserted` although its clock equals the fixture's attested oldest source. A two-bot source with distinct valid `decision_at` values (10 and 11 December) produces separate action/pair paragraphs but neither timestamp/date appears. These are **functional incompleteness** findings, not a reason to relax source proof or borrow the other bot's clock.
