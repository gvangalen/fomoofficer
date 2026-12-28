# Architecture review — 5b26cc270cb5ef124fe1a1b39a57e0f93ecf2602

Read-only review of the application delta from `df1b1c6ab7b0ca5915b7e45d6f12f6ba5774cd1f` in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`. No production, protected fixtures, or provider tests. A local pure helper call was used to verify the finding.

## Blocker: an earlier uncertainty phrase can waive a later purchase assertion

`portfolio_cost_claim_supported` splits sentences, semicolons and newlines, then searches the entire prefix before a purchase match for uncertainty wording. It does not split an adversative clause. With completed `read_portfolio` evidence, the helper returns `True` for both:

- `Het is onbekend of die positie is gekocht, maar de positie is voor €10 gekocht.`
- `Ik kan niet bevestigen voor hoeveel deze positie is gekocht, maar de positie is voor €10 gekocht.`

The positive claim after `maar` remains unsupported: registered cost and current holdings do not establish original acquisition, and a separate fill is not lineage proof. This permits exactly the category of false purchase claim the new guard is meant to reject. Bind the uncertainty to the matched purchase assertion, or split adversative clauses before checking. Add both examples as negative regressions. Keep the existing source-bound typed recovery and full fact/time/turn rechecks.

## Other boundaries

The helper is placed before the normal minimal-read completion and calls the existing account/coach typed recovery with the normal source, entity, profile, price and turn-contract checks. It adds no tool, read contract, action, authentication or storage path. The global model instruction and registered-cost wording are appropriate as supporting guidance; they do not substitute for the deterministic guard. The parent's focused run reported 309 passes, but the two counterexamples above expose a source-boundary gap before release. Earlier independent NOT_ACCEPTED evidence remains until fresh complete gates and live QA.
