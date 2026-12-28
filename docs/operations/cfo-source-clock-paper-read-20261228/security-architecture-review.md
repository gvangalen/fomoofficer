# Security and Architecture scoped review

Source reviewed: clean `f4693ecff1f1ef0065e0d4c44c0aa0cb75aac6a6`; test-only successor `00e5341230f206368dc8ae317be41216d239f352`. This report contains no private captures, credentials, owner identifiers, or raw answers.

## Source verdict

**Scoped no blocker.** The exact BTC/EUR selector retains the quote and Paper mode. Bot saved-market identity remains separate from linked setup, strategy, and portfolio ledger identity. A linked parent market conflict is labeled, and conflicting holdings are withheld from valuation. An empty exact-pair result with same-base marketless owner rows is marked incomplete rather than proven absent. The historical saved-report decision's derived Amsterdam display clock is omitted from the model view; its zone and instant remain unknown. The raw source trace is unchanged. The actual next SDK input has a focused projection test.

The `00e534` delta changes only two tests. It updates an optional `quote_currency=None` mock argument while retaining owner and Paper assertions, and replaces an obsolete SQL-string oracle with checks for market-bound joins and parent-pair conflicts. Application and operational source bytes are unchanged from `f469`.

## Local helper verdicts

**Scoped pre-execution no blocker** for the reviewed R2 READ fixture and provider helpers: probe `c01c875964449f98e1189f3caa3d788361049b36a408fc849a112cc692ceb3f1`, runner `27315fd1cfe55ed119e8aabe2793f2f467f23da6bde9430a0b05ccb0badc7d71`, provider launcher `40696f3831cd389f8e37d4fe2fc6a1cc995fe1c55facaa5f1e79f1f98f393935`, fence `bb57194112000310505176f1d1c3d8bbefc06138f643e945f6c89e9137fc7ed5`. R2 removed only the nonexistent `daily_reports.generated_at` fixture column; `created_at` and the saved snapshot remain. The runner retains exact source and helper pins, borrowed-runtime verification, and failure stop. No generation-time attestation is inferred from that fixture.

**Scoped pre-execution no blocker** for the R3 canonical action18-only helpers: launcher `cc64131b218b221f3743d90967e3942b7ee387653ff6c6ef5f499f6fc8aaeefc`, role `7b2f4925c344a2e3167cf1dfef88b6cb0aea14390d8dac8891bc6c57d9a51514`, unchanged fence `bb57194112000310505176f1d1c3d8bbefc06138f643e945f6c89e9137fc7ed5`, bootstrap `761ced54d9cfaf19e79aec4fd5429b5b27ac15a60c1e3d46d35f6c4fbc214299`, and fence test `74e03623dd82bd925266b44616470d206e568b7bc426c41161de7f4547ed8dbf`. The reviewed R2-to-R3 changes are the test-only source pin, fresh local paths/names/queue/label, and hash references. The provider action fence and canonical matrix contract are unchanged.

## Retained limits and negative evidence

- R1 READ probe failed before provider questions because its local fixture referenced a nonexistent `daily_reports.generated_at` column. This was a fixture failure, not a source-clock runtime pass.
- R2 produced three local READ answers and passed its reported source/domain checks, but the probe sent `{}` to `/auth/logout`, receiving HTTP 422; `/auth/me` then returned HTTP 200. R2 remains **RED**.
- A separate verified owner-scoped repository cleanup revoked the R2 synthetic owner's remaining active session, with active count 1 to 0 and other owners unchanged. This is not an HTTP logout proof. The lost old token means retrospective reuse status remains **UNKNOWN**.
- R3 whole action18 and the isolated full backend suite were running when this note was written. Their outcomes, provider behavior, live QA, and deployment are not certified here. No services, databases, provider calls, or production systems were operated for this review.
