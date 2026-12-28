# Security and structural source review — 7b9895777

Source: `7b98957776277322691bbf68cbea70280b242d1a`, clean worktree `/Users/gvangalen/.codex/worktrees/cfo-known-context-coherent-observations/fomoofficer`. Read-only review of the product delta from `2a35bc10675dae9aa63abe49b9704eccb89aa931`, the surrounding shared source-conflict graph, public test fixtures, and prior security findings. This is source review, not runtime or live acceptance.

## Verdict: NOT CLEARED — P2 source-scope defect

`current_owner_source_conflicts` in `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py` uses `mentioned_catalog_symbols(question)` for the requested assets, both when it decides whether to compare repeated direct setup/strategy observations and when it checks whether direct nodes are absent from completed inventory. That function includes a directly excluded pair's base asset. The newly added unrelated-node filter therefore loses its protection as soon as the user says which pair they do not mean.

Measured with the repository's public `cfo_generic_owner_covering_read_context.json` AAPL fixture. Adding two completed direct BTC setup-999 observations with contradictory `dca_day` values produces no conflicts for the original AAPL question. Appending `Niet BTC/EUR, lees alleen.` leaves `positive_catalog_symbol_mentions(question) == {'AAPL'}` but produces `{'direct_node_repeated', 'direct_setup_absent_from_inventory'}`. `Ik bedoel AAPL/USD, niet BTC/EUR.` has the same result. The same issue reproduces with SOL/EUR. Conversely, `BTC/EUR is ook relevant` or `SOL/EUR is ook relevant` makes each second asset positive and a conflict is appropriate. A second direct observation that reuses the AAPL setup ID with BTC instrument data remains conflicting (`direct_node_identity`, `direct_node_repeated`) even without a BTC mention; same-ID contradictions must retain this behavior.

Thus unrelated, excluded BTC or SOL observations can force a false source conflict in an AAPL conversation. This does not grant trading authority, but it can replace a supported answer with conflict or clarification and makes source relevance depend on an explicitly rejected subject. Fix both direct-node repetition and direct-to-inventory relevance with positive, exclusion-aware question subjects, while retaining same-ID and actual positive multi-asset conflict checks. An ordinary targeted clarification for an otherwise unsupported question is not itself a security failure; the defect is the false conflict attributed to a negated source.

## Other reviewed boundaries

The preceding `2a35` graph checks still compare supplied completed inventory child membership and repeated identity/configuration by typed ID, independent of list order. A supplied empty child list is an absence claim; omitted legacy child fields remain unknown. Repeated direct bot status and same decision ID cannot silently replace contradictory prior observations when they concern a linked actor. These observations are consistency checks, not new parent or bot authority. The four-line final delta does not alter authorization, action execution, API, storage, or owner lookup. I found no separate action or cross-owner escalation in this delta.

My public targeted run on this exact pin: 221 passed across `test_cfo_owner_inventory_coverage.py`, `test_cfo_parent_identity_and_fill_clocks.py`, and `test_cfo_live_partial_context_regressions.py`. These tests do not cover the negated-asset counterexample above. Build's broader counts and final provider/backend gates are separate evidence, not my measurements.

## Structural conclusion

The data flow keeps the original complete owner inventory and compares child, direct-status, and decision observations before a typed joined answer. The final relevance filter is structurally in the right place but uses a catalog mention set that includes excluded subjects. That breaks question-to-source scoping for contradictory unrelated nodes. Once the same positive scope is applied to both direct checks, the surrounding parent graph can remain unchanged. The bounded source checks do not prove general CFO answer quality or live behavior.
