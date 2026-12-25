# Broker spot-account performance

Application source: `6ae320cdcb2953970b6fe9ae4812481cbb550bd5`, based on main `10240c8cb1ec0f9f7ccbdcb3181db30829354229`. This is a separate feature from presentation PR1810; neither branch overwrites the other. No main merge, production deployment, real exchange request or new native build/install has been performed for this feature.

## Resulting behavior

Desktop and mobile show one backend-calculated account result with its explicit start date. Details behind the info icon contain opening/closing values, external deposits/withdrawals, fee facts per currency and the valuation timestamp. A dated/stale result visibly retains its end timestamp. No explanatory trading boilerplate is added.

The account result is `closing equity − opening equity − external deposits + external withdrawals`. It includes manually held assets and manual/bot trades through full broker equity. Trading fees already reduce that equity and are never subtracted twice. This is EUR profit/loss over a proved period, not an all-time return, tax computation or sum of bot P&L. Older positions are carried at their verified opening value, not treated as free assets. Paper behavior, bot-ledger totals and FINN evidence/tool/model contracts are unchanged.

## Coverage and integrity

- Initial provider: one connected Bitvavo main spot account. Other providers, multiple active connections and unvalued account products remain explicitly unavailable. Current fixed-staking holdings or fixed-staking/margin/subaccount activity are not silently omitted from a claimed complete result.
- Opening is the earliest usable verified snapshot bound to the same owner, connection ID and credential epoch. A missing opening is recorded first; no artificial zero baseline is used. An uncertain opening boundary can move to a later verified snapshot, with the displayed start date changing accordingly.
- An immutable closing valuation is stored with the history scan. A guard interval around both retrieval/source boundaries rejects overlapping bookings; the end is allowed to settle before scanning. A fresh uncached total-cash/asset-quantity check detects activity during a multi-page scan. Market price movement alone is not treated as a balance change.
- History pagination is bounded to five pages per call, 100 records per page, 20,000 records and a 1.5MB private progress cache. Progress survives requests, rejects duplicate IDs, inconsistent/empty final pages, invalid timestamps/numbers and changing page totals. Partial scans never produce profit or zero-flow totals.
- External crypto movements require historical transfer valuation that the available contract does not prove; current FX or a traded-asset unit price is not substituted. Unknown movement types, cancelled withdrawals, external transfer fee gross/net ambiguity and uncertain boundaries produce a fixed status and null result. Missing fee detail does not become zero; net account P&L remains computable when all capital flows and valuations are known.
- Read/sync is separately authenticated and owner-bound. Sync POST uses the existing shared owner/IP limiter and ordinary CSRF/auth transport. Immutable primitive key snapshots and fresh scalar rechecks under the existing short lifecycle lock prevent old-epoch publication, including same-row ORM rotation. The sync lock is separate from the Live order lock; broker RPC does not hold that order lock. GET excludes large private progress fields and returns private/no-store. No provider addresses/raw payloads/keys enter the response/cache.

## Local verification

Independent final QA, Security and Architecture source reviews clear the bounded feature. Rejected332 evidence is retained: desktop parsed-JSON misuse and opening cursor recovery were found and then fixed together. The final mounted desktop test uses the real transpiled fetchAuth and actual component with a fake network: €200 is displayed, CSRF/credentials/no-store are preserved, and a retired GET cannot start POST.

Final targeted checks: 56 pure backend tests plus 12 real PostgreSQL integration tests (68 total), independently repeated by Security and QA on a dedicated local review database; 4 desktop feature tests and 2 native display-contract tests. All seven web gates pass, including 178 command tests and high-severity audit with zero vulnerabilities. The six mobile gates pass with 144 tests on the byte-identical mobile tree retained from332. Synthetic rendering of the actual desktop component with generated CSS fit a 300px viewport without horizontal overflow; its open detail panel remained within16..284px. This is supplemental presentation evidence, not a physical iPhone test or real-broker acceptance.

The final full backend suite passed: 10,201 tests, 35 existing skips, 553.67 seconds, exit 0. All new PostgreSQL integration cases were enabled. The exact log hash and remaining gate evidence are recorded in validation.json. PostgreSQL tests use random isolated schemas and fake providers; their HTTP test uses a local auth-dependency double, not a production login. No protected fixture, model/provider coaching call, order/withdrawal/account-setting operation or production secret inspection was performed.

## Delivery

The new cache migration `2026_12_25_broker_account_performance.py` is registered in the existing deployment migration sequence. Normal required CI and coordinated deploy/independent runtime verification remain necessary before a live claim. The other root's PR1809 diagnostic release slot remains reserved until explicit terminal QA and release. A new signed native build is required before this feature can be claimed installed on the iPhone. Existing CFO failure evidence and client PR1810 remain separate.

Primary provider contracts: [Bitvavo account history](https://docs.bitvavo.com/docs/rest-api/get-transaction-history/), [fixed staking balance](https://docs.bitvavo.com/docs/rest-api/get-staking-balance/). The former documents unit prices for traded assets and main/margin transaction scope; it is not used as an unproved crypto-transfer valuation source.
