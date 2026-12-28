# Independent broker SDK-contract repair QA

Verdict: **NO_BLOCKER_SOURCE / ACCEPTED_LOCAL_SDK_CONTRACT**, exact834757c31c9c581f3c99759ade0819e4da97ea87. No scoped finding.

## Independent reproduction and closure

Inspected installed lockedCCXT4.5.98 bitvavo.sign: api is list[str], implementation selects api[0]. Independently called actual SDK sign offline with fictional keys for account/history and stakingBalance. Old string private produced ExchangeError for each before HTTP; corrected list private produced GET signatures with expected access-key/signature/timestamp header names. No network request or actual credential used; values not retained.

The production service delta is only the two API-category arguments, from string to list. No arithmetic/history scope/pagination/cursor/lock/cache/owner/status logic change. Regression now uses real CCXT request/sign/fetch through the service and real local PostgreSQL schema, with only final HTTP and settled balance as doubles; it asserts both expected routes, auth-header presence and complete dated result. This directly closes a gap in earlier fake-client-only contract tests.

Independently ran both focused backend suites with local reviewDB55438: **69 passed,25 non-failing deprecation warnings,2.64s**, no skips. Test schema setup/cleanup completed. git diff --check and final status clean. Frontend/mobile/ops/.github are byte-identical to baseline7f; only service+PG test differ. ReviewDB is free; no test process remains from QA.

Earlier accepted bounded7f release report remains preserved and correctly limited to identity/export/artifact/installmetadata. Its real-broker functional gap was explicitly UNVERIFIED; this repair does not rewrite it as actual Bitvavo acceptance. Retained Build red reproduction is not waived; own old-vs-new signing check independently confirms the contract failure.

## Limits

No production/provider network/real broker history, actual-account correctness, auth, holdout/protected runner, GUI/phone/account/profile/order or CFO question. No product/test edits, merge/deploy or runtime changes. Synthetic fixture result is not a real result. Full backend/CI/live identity and any later realbroker validation remain separate handoffs. Installed native9/client bytes unchanged, so no new native artifact acceptance needed solely for this backend patch.

Sanitized proof /tmp/broker-sdk-contract-qa-proof.json SHA2564f0e41a747e542de4fd04aa619996ee70fbea08eb3726f54ef8686592489b5d0; test log /tmp/broker-sdk-contract-qa-tests.log. No keys/signature values/private context copied.
