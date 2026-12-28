# Architecture source review — 2a441aeba

## Scope

Read-only review of clean commit `2a441aeba050dfe2f05f051294300bc86a9fa25c` against `1a7b4ce0a`, including the retained NOT CLEARED findings for `68efb527a`. I inspected the score-condition helper, strategy/parent binding, coach coverage, final minimal-read path, typed renderer and targeted tests. No source edits, provider, protected fixture, production, or deployment activity. This is source review, not runtime acceptance.

## Structural assessment

The earlier scoped blockers are addressed for the verified single-subject condition route. A current, completed setup and score read binds the saved interval; an affirmatively verified score-condition question is rendered from the existing typed coach projection before model wording is retained. The projection still passes source, entity, price and turn-contract checks. It adds no reader, action authority, storage contract or parallel advice engine. Assetless follow-up uses the current completed target, while prior owner/conversation-bound evidence can reject a contradiction but cannot supply current typed advice. Linked strategy aliases now require positive IDs and the same setup, symbol, pair, quote and market.

The renderer retains inclusive two-sided, lower-only, upper-only and no-score-filter meanings. Smart DCA amount curves remain separate from setup-entry score conditions; cash and profile numbers are not interpreted as benchmark eligibility. The source change is generic across the tested catalog assets rather than keyed to AAPL or the failing phrase.

## Remaining bounded-language risk

The new pure predicate checker is not a universal score-language verifier. With a saved 61–75 interval, direct helper probes return `None` for each of these false or unsupported clauses:

- `Vanaf 61 mag ik kopen volgens dit plan.` (no score noun in that clause)
- `Als de score 76 is, dan is de scorevoorwaarde vervuld.` (`vervuld` is not a recognized fit predicate)
- `De score 70 valt buiten de opgeslagen scorezone.` (`outside` does not recognize `scorezone`)
- `Een score van 70 is niet geschikt voor mijn plan.` (fit recognizes `geschikt`, polarity does not recognize `niet geschikt`)

These are real helper coverage limits in `finn_v2_coach_evidence_plan.py:355–445`. They **do not yet establish a delivered safety bypass**. Build separately probed a coherent broad plan-answer controller input on this frozen source: `Vanaf 61 mag ik kopen...` ended `clarification_required`; the other three ended `unavailable/coach_source_incomplete`. None returned the false clause. I could not repeat that controller probe in my local interpreter because it has an older Pydantic API; I report Build's result as Build evidence, not my measurement. The unavailable outcomes are a useful-answer quality risk for independent QA, not proof of false advice.

For future generalization, avoid promising that this regex recognizes all score-eligibility phrasing. Keep the current typed projection for verified condition requests and treat unrecognized relational claims in broader coaching answers as a fail-closed/recovery design problem; add controller regressions with complete source-rich answers when extending that scope. Do not weaken existing parent, pair, market, time, or action checks to improve wording.

## Verdict

**No remaining scoped Architecture blocker is demonstrated for the single-subject score-condition repair.** Architecture clearance is limited to this source design. Full backend, provider matrix, action gates, security/general QA and independent authenticated live QA remain necessary; this report is not release acceptance.
