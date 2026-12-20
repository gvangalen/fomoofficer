# Architecture review — 4afdf270dc97fe6b0e44b6579ee020f806d16334

Read-only review of the clean application delta from f885 in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`. **Not cleared:** one answer-coverage gap remains. This is source review, not provider or live acceptance.

The nominal score inspection wording still uses a full-clause check and does not change score truth or eligibility. The new score-zone membership cue asks for the existing plan and score reads. I found no separate boundary issue in those two changes.

`_sole_paper_inventory_plan` has a useful conservative proof: complete unfiltered count-one owner inventory, one Paper bot, positive typed IDs, matching setup/strategy/bot children and catalog pair/market identity. The typed `render_account_portfolio_source_fallback` then names the stored plan and its saved band without inventing a current score or decision. This matches the intended source boundary.

## Blocker: a token name alone can satisfy account answer coverage

`account_portfolio_coaching_gap` (around line 1624) adds only `known_plan['name'].casefold() in text`. It does not require the pair, stored band/no-filter fact, parent attribution, or a specific next source check. Consequently a model answer can still retain the original generic question as long as it inserts the plan name somewhere.

I reproduced this through `_minimal_read_answer` using complete profile/portfolio/unfiltered sole-plan evidence (one linked Paper bot, saved SOL/EUR plan `Eigen plan`, band 90–100), the original account question, and this draft:

> Je Paper-portefeuille is €248,00 waard, met €240,00 kas en €8,00 huidige positiewaarde bij €10,00 kostprijs. Je profiel is conservatief. De verdeling is vooral in kas. Toets de voorwaarden aan je profiel. Eigen plan. Welk plan wil je bekijken?

The full controller returned `completed`, reason `None`, and delivered the raw text. It omitted SOL/EUR, the 90–100 condition, proven parent relationship and the directed score/decision check. This leaves the measured QA issue structurally possible.

Smallest correction: for this exact proven inventory-only account case, require the answer to carry the source-bound named plan, pair and saved condition plus a directed current score/decision check, or prefer the existing typed account fallback when any of those items is absent. Do not treat a bare name inside a goal or another sentence as plan attribution. Existing source/price/time/turn guards remain; no new read service or trading action is needed. Add the above full-controller regression and one valid complete answer.
