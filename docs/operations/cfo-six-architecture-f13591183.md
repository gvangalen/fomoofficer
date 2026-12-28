# Architecture review — f135911837da66fba45b792d5467c221116faece

## Scope
Read-only review of the clean `cfo-known-context-owner-edge-closure` pin against b9ddf89f6. Inspected conflict graph scoping, Paper portfolio selector, final `_minimal_read_answer` boundary, typed conflict explanation, and targeted regressions. No repository edits, production/protected access, or provider execution by Architecture.

## Findings
No scoped Architecture blocker remains for the source-conflict repair. The conflict scan starts from the requested asset/pair or explicit bot and expands across the same positive bot/strategy IDs before filtering by asset. It therefore sees a duplicate actor under another parent while leaving unrelated actors outside an exact question. Direct bot rows with the same ID and an explicit differing setup, symbol, pair, quote or market are conflicts. A bot-only partial answer derives an instrument from one coherent owner bot/portfolio observation; multiple candidates cannot contribute score facts.

Completed portfolio observations for the relevant actor are compared before any Paper value is retained. An explicitly Live or unknown declaration cannot be screened out while a compatible Paper snapshot supplies the same value. An explicit, fully consumed Paper-account question requests a Paper-only portfolio read through the existing executor; this does not use a page or model preference as source authority.

The shared `source_supported` check applies the existing time, saved-entity, profile, price, amount and currency guards to independent partial facts and to the one pre-existing typed `conflicting_relevant_sources` explanation. That explanation is retained only when the freshly recomputed resolver status is exactly conflicting, the text is an exact match, and the amount check also passes against independent evidence. Arbitrary model prose cannot take this exception. The finalizer still covers the four outer `_minimal_read_answer` returns without promoting `unavailable`.

## Limits
The boundary reports contradictions in completed current reads. Missing or malformed sources remain unknown; this is not a universal proof of source coherence or language understanding. Build reports 331 targeted tests. I did not repeat them. Full backend, provider/worker, Security, independent QA and live release verdicts are separate.
