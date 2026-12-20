# Security and structural source review — d40a0ed03

**Pin:** `d40a0ed03a8cdb7a821113a89815c98392edac40`, clean worktree `/Users/gvangalen/.codex/worktrees/cfo-known-context-child-proof-release/fomoofficer`. Read-only incremental review against previously cleared `0ff3d4323e73956f36122a2779ceed62d0ee3d34`. This is source review, not final backend/worker/provider/live acceptance.

## Verdict: scoped source clearance

The new condition narrows the *new* child-absence conflict outside the separately proved held Paper-account parent. A direct `read_linked_bot` is checked against a complete parent's supplied child list only when it carries the parent's confirmed current crypto pair and typed market ID, or the canonical stock/ETF instrument fields. A legacy bot with an unconfirmed pair/market and a `read_bot_status` fact are not turned into a current parent-child claim by this new absence check. They may remain separately readable as saved bot facts, but this code does not grant their plan or market linkage. Within the independently proved Paper or legacy-`None` account certificate, all unlisted linked-bot and parent-bearing status checks from `0ff3` remain active, including unknown child IDs.

I inspected the actual condition's short-circuit and type checks. A crypto pair must equal the stored parent pair and its market ID must be an exact `int` equal to the parent; optional symbol/quote fields may be absent but cannot contradict the pair. For stocks/ETFs, the direct symbol and null market must match and supplied pair/quote cannot contradict the canonical parent. Unknown asset classes do not gain a child claim. The existing complete-inventory membership test still runs after this gate. No bot-ID whitelist or new parent selector is introduced.

The original regression `test_owned_unbound_selected_bot_keeps_its_own_hold_separate_from_eur_score` now passes: its own saved hold remains separate from the EUR score without claiming a proved current pair. The new explicit ETH/EUR case still flags an unlisted direct child, while its unconfirmed pair/market variant does not. The earlier account `environment=None` and Live/unknown-mode negatives remain in the targeted suite. I found no separate Security or structural blocker in this delta.

**My exact-pin validation:** 227 passed across account sibling, held-plan, exact-pair zero-position, and owner-inventory tests; the original unbound-bot regression passed separately (1 test). Build's broader 854 tests and future full backend/worker/provider results are separate evidence.

## Structural conclusion

The child list is authority only for a current parent-child edge, or for a separately proved held account parent. The delta restores that distinction: an unbound legacy bot can report its own decision without a false current-plan conflict, while a confirmed current pair and a certified held Paper account still enforce complete child membership. It neither creates a new join nor relaxes action authority. Runtime and live behavior remain outside this source verdict.
