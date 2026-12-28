# Architecture review — clean pin 0aa9cd8dda643de8968e7ae52b30329bda3c5497

Read-only delta from `1ea2aff86` in `cfo-known-context-name-proof`, including the existing FrontDoor owner selector and new synthetic tests. No edits, production/protected data, provider calls, or release claim. Build's 146 focused passes are not independently reproduced here.

## Scoped finding: one residual name-boundary blocker

The new `_page_bot_reference_is_unqualified` consumes an entire clause for **personal/deictic** references such as `mijn BTC-bot`; it rejects correction tails and appositive unknown names. This closes the earlier `mijn BTC-bot, OnbekendeRobot, zegt ...` prefix loophole. `_workspace_bot_plan_selector`, `_refers_to_open_bot`, and the partial-answer wrapper share this check, so a recognized unqualified reference has no new owner authority: the page ID still passes through owner bot→strategy→setup resolution.

However, the helper's `refs` list is empty for a bare noun `bot onbekenderobot`, and it then returns True. `_has_explicit_bot_name` recognizes an uppercase bare `bot Foo` but not a lowercase bare name. On `/bot`, `Wat betekent bot onbekenderobot voor mijn plan?` can therefore reach `_workspace_bot_plan_selector` with the open page ID; the existing owner-name mismatch check cannot reject a name absent from the owner's objects. The new negative tests use `mijn bot onbekenderobot`, which the new personal-reference parser rejects, so they do not cover this case. Require a positive proof that every bot noun is either an accepted unqualified page reference or an owner-resolved explicit name; otherwise drop the page selector. Add the exact lower-case bare unknown-name FrontDoor negative. This is a bounded identity concern, not a claim that arbitrary language can be fully parsed.

## Other boundaries retained

The bot-level valuation and supplemental status/provenance repairs from `1ea2` are unchanged. The new clause proof does not read or write account state, change action authorization, or alter the pair/score verifier. Unsupported name syntax can safely fall through to ordinary owner resolution/clarification. The four old backend fixture rows updated in this pin now explicitly mark available bot valuations as available; that aligns their original assertions with the tightened schema contract, subject to the still-running full backend/provider gates.

No source or release clearance until the bare unknown-name gap is addressed and full gates pass. B34 historical attribution remains UNVERIFIED.
