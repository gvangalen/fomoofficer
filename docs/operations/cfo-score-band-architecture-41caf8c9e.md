# Architecture source review — 41caf8c9e

## Scope

Read-only review of clean commit `41caf8c9e7b4bdd935bdd523827a24d222474d6c` in the isolated review worktree, against `1a7b4ce0a` and especially the corrective delta from `2a441aeba`. Inspected the shared score-condition parser, existing controller/typed recovery placement and new regressions. No source edits, provider, protected fixture, production, or deployment calls. This is source assessment, not runtime acceptance.

## Findings

The new delta does not introduce a reader, action, storage contract, parent selector, or alternate advisory route. It changes only how the existing shared score-condition guard distinguishes an observation request from a score-entry assertion. The pre-existing current-source typed projection remains narrowly scoped to an affirmatively verified single-subject condition question and retains the source/entity/price/turn checks described in the earlier `2a441aeba` review.

The reported failures are addressed at the shared boundary:

- Exact inclusive overlap of a saved band and a claimed negative range now fails. A correct disjoint negative range remains eligible as a statement.
- A hypothetical condition followed by a separate current-fit assertion in the same clause is no longer treated as one proved condition.
- `controleer ... of` and `nagaan of` are accepted only as a full observational form, not as a blanket waiver for a later buy/fit assertion. Splitting at a fresh control verb preserves independent assertions as separate proof obligations.
- The score noun and polarity grammar covers `vervuld`, `scorezone`, `niet geschikt` and `voldoet dus niet`; the numeric parser no longer takes the hour of `22:01` as a score threshold. Pure read-only probes of the new negative/positive examples matched the expected result.

I found **no new scoped Architecture blocker** in this delta. The earlier bounded-language limit remains: a standalone `Vanaf 61 mag ik kopen volgens dit plan.` has no score noun and the pure helper returns `None`. The previous source review and Build's controller probes established this as a helper coverage limit, not a demonstrated delivered false answer. Do not describe the parser as universal semantic verification; keep the typed projection and the remaining controller/QA checks as the authority for source-proven advice.

Reported 644 focused tests and five recorded exchange replays are Build evidence, not my measurements. Full backend/provider and independent live QA remain outstanding; this review does not clear a deployment or replace those gates.
