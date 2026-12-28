# Architecture review — clean pin 6b138fa8320ad3e18d1378c51ee7942236e0982f

Read-only delta against `ff71699e5` in `cfo-known-context-page-reference`. Reviewed the changed FrontDoor reference proof, existing owner selector and partial-answer use, and new exact negative tests. No source/test edits, production or protected data, provider calls, or release acceptance. Build reports 1,411 six-module passes; I did not repeat them.

## Scoped source clearance

The reference guard now distinguishes three cases without granting new authority: an unqualified personal/deictic bot reference, an explicit bounded reference to the bot physically open on the page, and an unresolved named/qualified bot. The bare-noun page anchors are consumed with bounded tails, which restores existing physical-page questions while an arbitrary trailing name cannot use the page ID. Personal report clauses now accept only recognizable operational states or a missing score/benchmark observation; `hij rustr is` and `hij rustr wordt genoemd` are not treated as source identity. The B18 inversion (`waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken`) remains supported.

The same guard continues to gate `_workspace_bot_plan_selector`, `_refers_to_open_bot`, and the B18 partial wrapper. The page bot is still resolved through the owner's bot→strategy→setup lookup. A positive EUR score remains a separate instrument subject; nothing in this delta chooses a pair for an unbound legacy bot, changes a current parent, or permits an action. New exact FrontDoor negatives cover both orders of the reported unknown-name claim; prior bare/definite/compound/appositive/correction negatives remain.

No concrete structural blocker found in this narrow delta. This is a bounded grammar, not a universal proof for all natural-language references. The earlier failed ff backend run remains failed evidence; the source fix needs fresh full backend, worker, provider and later independent live QA. B34 historical attribution remains UNVERIFIED.
