# Independent local QA: source 187d242e, action matrix R4

Scope: one synthetic local matrix and retained local gates. This is not live, browser, or general coaching acceptance. No new test or provider turn was run for this audit.

## Measured R4

- Immutable source: `187d242e50f4a747e629aee69729e737d0ae66cc`; worktree clean. Canonical action-matrix source hash `6fdc63642e670a4c0880decb2e33ec1c099b995fd35bf2ed07e3b7ff5906a299`; pinned official score-template hash `55e98479f7a1d64030f52c916d5c314150170ebbc142fb8bafdf338b2797a750`.
- Matrix SHA256 `dc97ae31775f8f345e7917856a9e07a7fa5269186c0798d482d99c3beb23617e`: complete, 18 passed / 0 failed. Each case records one attempt and one dispatch, completed terminal run, expected operation, HTTP 200 publish/confirmation/execution/replay, succeeded execution, cross-user rejection, and polling/SSE parity.
- Profile matrix case records a targeted clarification without proposal/execution/profile change, followed by supplied structured fields, proposal and confirmed execution. The strategy-update case records confirmed execution and replay. These are matrix contract results, not a proof of arbitrary coaching quality.
- Runner-exit SHA256 `d3f34d6427b09e4a2dae7ccc927dc7207f4582783cd016959dabbd6ca63ab408`: exit 0, 18/18, broker orders 0, Live calls 0. Matrix records production connections 0. Session-cleanup SHA256 `596d61dd5fcb4857d74d1de56018706ce800a8a5e54f59ef55c2c8c056452fa1`: 55 issued, 55 revoked, reuse HTTP 401, no errors.
- R4 preflight SHA256 `ac327cf396f4505b375a62858b576a8cb0c6838a2ccb467aff7216f8f828cea1` binds a fresh schema, active BTC/ETH catalog references, official global score-template rules, empty user/market/action tables, source and one-run queue. The questions, model path and assertions remain the canonical source bytes.

## Other local gates

- Full backend on the same source: 11,214 passed / 3 skipped, exit 0. This count excludes the separately opted-in PG tests.
- Transaction PG opt-in: 1 passed / 0 skipped, exit 0, result SHA256 `038e4a98d5e3e32da9add139315406e31b2fd193f77f819e8a7abb61c90ec6c7`.
- Owner-review PG opt-in: 1 passed / 0 skipped, exit 0, result SHA256 `e7ee64bd7a5b23a25596f8e0e251a61dcf8d2594bda0e970da61966f08ce1e15`.
- Separate disposable curve PG proof: saved curve preserved under sparse amount update; explicit null rejected with unchanged row; provider calls 0. Proof SHA256 `8713c6ecb7f8ba7f6cacc910cafd01c8a716893be34cfcd3522ec535267939e9`.
- Separate full profile journey: four turns, two confirmations and two executions; fresh owner/parent/amount read and transport parity passed. Its discovery used completed/READ; `pending_structured_candidate=false`, so that branch was not observed in the full profile journey. Result SHA256 `4db2778fd1d075be9c6c8ca6451a2c0ab056b5b2fef0f644954c45da98531444`.

## Verdict and limits

Scoped local acceptance: **PASS** for the measured action-contract matrix and listed local gates. Earlier R1/R2/R3 failed attempts remain separate retained failures; R3 was 15/18 before the controlled reference-data bootstrap. The R4 API and worker were reported stopped; read-only inspection during this audit found the separately named R4 PostgreSQL and Redis containers still running. No production, protected fixture, DOM, or live QA acceptance follows from this report.
