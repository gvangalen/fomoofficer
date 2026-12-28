# Architecture source review — 93e9bdb91

## Scope

Read-only review of clean commit `93e9bdb91dcfa8d8cc9a9bd51e991d6165b78058` in the isolated review worktree, against the `1a7b4ce0a` base and the prior `41caf8c9e` review. Inspected the score-condition question proof, shared interval guard, typed coach renderer, final minimal-read recovery, score-source claim parser and new tests. No source edits, provider, protected fixture, production or deployment calls. This is source assessment, not runtime acceptance.

## Findings

The new `SavedScoreConditionQuestion` carries only request provenance: either no point or one explicitly hypothetical `Decimal` in the 0–100 score domain. It is not inserted into read evidence, persistent state, or an action contract. The whole-request matcher still requires one current completed setup target with coherent setup and linked strategy identity, and rejects extra subjects or unconsumed action/comparison language. The added score-meaning form uses the same typed renderer as the narrower condition question; it does not introduce another reader or advisory service.

The renderer computes hypothetical membership from saved inclusive bounds, explicitly calls the point hypothetical, and separately names the last read score. It does not represent the user's point as a measured score or imply execution. Lower-only/upper-only plans retain their true boundaries. The answer still passes coach source coverage, source-time, entity, price and turn-contract checks before delivery. The score-source verifier's narrow exemption for `hypothetische score van X` concerns only that number occurrence; a later measured-score assertion remains checked. The explicit future-inspection limit exemption is likewise restricted to the limit number, with a later current claim checked independently.

The guard changes move compound hypothetical/current predicate rejection ahead of range/point parsing and prevent a numeric inspection request from inventing a score filter on a no-filter setup. These close the reported two QA gaps without weakening the earlier parent, pair, market or action boundaries. The removed redundant upper-bound prose does not remove the bounded condition: the rendered condition and next check still state both limits when both are saved.

## Residual limits

The condition matcher is deliberately a finite whole-request grammar. Other natural score-meaning wording may still follow the ordinary coach path and can clarify or become unavailable. This is a quality boundary for the public provider matrix, not a source-authority waiver. The broad language limitations noted in the `2a441aeba` and `41caf8c9e` reports remain; the pure regex is not a universal semantic verifier. A hypothetical scenario is rendered only when the current source projection is sufficient for the existing typed answer; absent/conflicting reads must stay incomplete rather than filling current facts from the hypothetical point.

## Verdict

I found **no new scoped Architecture blocker** in this source delta. The reported 958 focused tests are Build evidence, not my measurement. Full backend, fresh provider matrix, action gates, security/general QA and independent authenticated live QA remain necessary; this review is not release acceptance.
