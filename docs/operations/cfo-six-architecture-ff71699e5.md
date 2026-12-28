# Architecture review — clean pin ff71699e5338dc5dbe91be4c67095365ca0d5660

Read-only delta against `0aa9cd8dd` in the clean `cfo-known-context-reference-coverage` worktree. Inspected shared FrontDoor/page selector, minimal-answer use, and new synthetic FrontDoor negatives. No source edits, production/protected data, provider calls, or release acceptance. Build reports 152 focused passes; I did not repeat the run.

## Scoped source clearance

The remaining bare-name page-identity issue from `0aa` is closed in the reviewed source. `_page_bot_reference_is_unqualified` now accounts for **every** `bot` noun, including bare/definite forms, before a page ID can be used. An unmatched noun needs an explicit bounded page reference; a lowercase unknown bot name, an appositive, a correction, or an unmatched `bot` compound fails closed to normal owner resolution. The same positive predicate is used by `_workspace_bot_plan_selector`, `_refers_to_open_bot`, and the B18 partial-answer wrapper. It adds no new owner authority: the existing owner bot→strategy→setup lookup still decides whether the open page ID is usable.

The reported-state branch now rejects a claimed unknown identity such as `hij rustr is` while allowing a recognized state such as `hij actief is`. The new actual FrontDoor negatives cover bare lowercase, definite and compound names, `robot`, and reported unknown identity. B18's existing inverted `waarom zegt mijn BTC-bot dan dat ...` remains an allowed unqualified page reference. This is a deliberately bounded grammar, not a guarantee for every natural-language expression.

## Limits retained

The earlier bot valuation, supplemental-read status/provenance, clarification persistence, exact score-pair separation, and no-action gates are unchanged. This source review does not certify the full backend/worker/provider matrix or independent live QA. The historical B34 execution-to-position attribution remains UNVERIFIED. No new structural blocker found in this narrow delta.
