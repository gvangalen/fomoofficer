# Architecture review — 8f1cc9c43d80061ea71e9d5361c8d96702ceb9e8

Read-only review of the incremental delta from `a3105162ebeccbff8e891443caecad2226a802d3` in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`. No provider, production, or protected fixture checks.

## Remaining source-boundary concern

The parenthesized-unit repair now requires one completed active setup and linked strategy with matching setup ID, symbol, pair and market, and checks the shared exact-pair read scope. This closes the wrong-parent row case from the previous review. However, the claimed *explicit turn target* is optional in code: `if targets and (...)` permits the repair with `contract=None` or `targets=[]`. The repair also does not compare the question or answer's stated pair to the source pair. Thus one coherent SOL setup/strategy with entry 100 can be used to strip `€` from an answer claiming `BTC/EUR instap (€100)` when the turn target is absent; the subsequent unit guard then sees no unit. Require one positive selected contract target for this repair and check that any explicit question/answer instrument agrees with the source, or demonstrate that an existing mandatory guard rejects that case before completion. Add missing-target and wrong-request-pair same-number negatives.

## Other reviewed boundaries

The new active-setup/strategy parent and market checks, conflicting-read rejection, quoted-goal preservation, and post-repair price/turn checks are appropriate. The parent's focused run reports 276 passing tests, and the original failed-answer replay is development evidence. I did not execute a direct helper reproduction because the local system Python cannot import this backend due to an installed Pydantic API mismatch; the finding follows directly from the source branch and existing no-contract positive tests. Earlier failed QA evidence remains pending fresh complete gates and independent live QA.
