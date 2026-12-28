# Scoped QA: diagnostic email namespace

Pin `9a96a8686a40a1595153102ef86d1c21316a9583`, base `818cb9f80469eb30a154edb84b8f932a85494786`; worktree clean.

**Scoped CLEAR.** The three-file delta adds one pure ASCII diagnostic email classifier and uses it in both positive `eligible_owner` and denied-only `consent_denial_reason`. It preserves the former `.example`, `.invalid`, `.test` namespaces and adds exact/subdomain `example.com`, `example.net`, `example.org`. It validates local-part/DNS-label boundaries, length and ASCII; malformed, lookalike, trailing-domain, whitespace and Unicode examples are rejected. This is an intentional diagnostic cohort eligibility expansion, not an assertion that admission policy is unchanged.

All other owner/SID/active/verified/recipient/source/activation/TTL/exclusion/lease constraints remain in their existing code paths. Diff versus base has only contract, store and owning test files; admin deletion/list, coaching, frontend, Ops and mobile are unchanged. Existing assertions are retained.

Own validation: 76/76 passed across `test_finn_live_diagnostic_contract.py`, `test_finn_live_diagnostic_pool_order.py` and `test_admin_user_delete.py` (53 owning and 23 adjacent), with 144 existing warnings. No production, provider, protected runner, consent or browser call. The prior 818 live block remains historical; this source review does not prove a new live outcome.
