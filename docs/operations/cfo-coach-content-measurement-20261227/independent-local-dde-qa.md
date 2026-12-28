# Independent QA: local measurement boundary on dde7ae97

Verdict: **NO_BLOCKER_LOCAL_SCOPE**. This accepts the measured local capture boundary and canonical backend gate. It does not accept coaching content, DOM parity, or production behavior.

## Evidence

- Application HEAD: `dde7ae97ec4fb79c278e29623521e1009e1de767`, clean at review. Relative to 717, the only application change is the unsupported-execution diagnostic guard; the other three changed files are tests. SDK, worker, action, and client source bytes are unchanged.
- Full backend log SHA256 `cd0a12520c8981e2cbdf0b69edc5c58de3771606aadcc12d2e6136b21096b3de`; exit proof SHA256 `15de7af97f937efd70b8788e89e850f335236938c1ddb6f09e65467d4e05edfe`. Exit 0: 11,240 passed, 2 skipped, 3,311 warnings, 424.75 s. Skips are the intentional Sunday boundary and a separate trade-review owner PG opt-in. The proof reports both own containers stopped with no cleanup error.
- R2 result SHA256 `a1ea195cb91b59b8ea8b0e908729c3339087c4283e638ab740099c1ef8d5bd09`; exit proof SHA256 `d5fc4aa3021db5123b7265bbc570bcdac80321ad669563c352a634ac5956512b`. One four-turn local attempt; all terminal completed and capture complete. First three runs share one conversation; fourth is distinct. The three natural Main selections were the intended personal-context, portfolio, and saved-bots reads, each with two SDK calls, the same recorded model, public nullable credential-generation metadata in round-two SDK input and server trace, and a complete capture summary plus client receipt. The fourth run has zero SDK calls and a `server_authored_no_model` measurement route. Pre-stop flush polls were 1, 1, 1, 0. Exit proof reports both own containers stopped.
- R1 failed local capture remains retained separately: exit proof SHA256 `0671a9121a36817d2bd63de79fd3547ac65b9c691cf0d48e62484f03ff6650f5`, status failed and no result. R2 does not relabel it as success.

## Boundary

These artifacts establish tool-route/SDK-round and capture-chain presence from the local synthetic owner, with API-handler receipt. The result file stores event kinds, counts, hashes, and booleans; it does not retain decrypted requests, full tool DTOs, original answer text, SSE parity, or DOM text for independent content grading. The `broker_calls: 0` and provider label in the result are script fields, not independent counters. Broker and Live egress were constrained by the runner's disabled flags, broker-client denial, and network fence; no production action or content-quality conclusion follows from the fields. Client-receipt event order is not a DOM observation. The two suite skips remain open in their own scopes.
