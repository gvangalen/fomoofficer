# Independent QA: own-local broker round 2 and READ3

Source: clean test/docs-only head `2b8118fd61780807b3bafb04aed2480a4bd829b8`; application backend tree `2957fa7f3d48e6711c2c9e38098abe17533e5e5b` is equivalent to the previously reviewed 97d application. This is a read-only audit of existing synthetic loopback 55441 artifacts and owner-bound SQL records. No broker, provider, or production request was issued by QA.

## Three real-provider READ turns

The retained `real-provider-read3.json` is SHA-256 `a5ba415d883cd4d2...`. All three runs are completed READ in one conversation, each with one attempt/dispatch, no proposal or confirmation, and recorded poll/SSE contract-projection parity. The model chose `get_portfolio_and_exposure` on all three turns. Its submitted selectors were Live collection for turns 1–2 and Live/BTC collection for turn 3. Stored exchange answer, terminal projection, run response, and HTTP readback answer are byte-identical per turn; the artifact's raw-visible-Main/public parity is true. Before/after snapshots of bot configs, orders, ledger, keys, and preference hash are equal; own logout HTTP 200. This is HTTP/SSE evidence, not DOM.

Four-step grades:

| Turn | Question understanding | Source/tool | Main content | Publication |
| --- | --- | --- | --- | --- |
| 1: accounts/cash/BTC | PASS | PASS: both owner accounts complete in typed Live collection | PASS: per-account cash and BTC value match source; total cash €1,479.98, BTC value €520 | PASS: byte equality |
| 2: combined wealth | PASS | PASS: same owner-bound Live collection | PASS: €1,999.98 = €1,479.98 + €520, no bot double count | PASS: byte equality |
| 3: bot BTC vs outside | PASS | PASS: Live/BTC collection, exact account and bot rows | PASS: 0.1 BTC per bot, 0.2 BTC in bots, 5.0 BTC outside from 5.2 BTC accounts | PASS: byte equality |

The turn-3 asset-filtered aggregate marks global valuation `incomplete_accounts`/null, while the two individual broker-account rows remain complete. The answer uses their account quantities and the two bot position rows; it does not assert an asset-filtered global equity. Turn-1/2 typed valuation timestamps are UTC-aware, with separate read clock and valuation-as-of. Turn 3 has no global valuation-as-of; none of the answers claims a physical measurement instant or a new price. The retained exchange tool trace proves executed source/result and the final answer; an independent byte-for-byte final SDK request capture is absent, so exact SDK input parity is NVV beyond that trace. Hidden model reasoning is unmeasured.

## Broker execution and recovery

The strict observer response was captured before assertions in a fresh empty-pilot process. The final coexistence proof records complete two-account global equity €1,999.98, cash €1,479.98, position value €520 and 5.2 BTC without bot double counting. With Bybit unavailable, Bitvavo remains €1,199.99 and global total stays unknown; Paper has zero Live account members; coeval history matches €1,999.98. Two response captures are HTTP 200, nontruncated. The earlier failed GET assertion did not retain the necessary body/status correlation; its cause remains NVV (cache/limiter not inferred).

Read-only SQL at the own lab shows one filled Live order and one ledger fill for each broker account, owner/region binding matching the broker account; a separate Bybit order remains `unknown_exchange_state` with zero ledger fills. Each settlement worker reports one processed/settled, zero errors; repeat workers report zero processed/settled. The retained uncertainty proofs record timeout-after-remote-accept, consumed checkpoint, original identity retained, one submission, duplicate no resend, disconnect blocked, read-only recovery lookup, foreign owner denied and zero further submits. No recovery event asserts a fabricated fill. Broker provider is a local double, language provider is real OpenAI; there are no production/broker-key/Live financial calls in this QA audit.

## Retained failed attempts and scope

The first pilot start failed before service bind (`Address already in use`); its stage is retained as exit 1, not counted as a financial/protocol pass. The first coexistence assertion also failed; its unrecorded response body leaves the cause unknown. A separate fresh observer process and fresh empty-pilot READ3 produced the passing evidence above. These are separate runs, not silent retries folded into one attempt. `stage-results.json` and `stage-results-resume.json` remain incomplete records; the scoped verdict uses the explicit final observer, settlement, uncertainty, and READ3 artifacts.

Scoped verdict: ACCEPTED for the measured own-local READ3 and final broker execution/read/recovery contracts. No full-backend, protected-fixture, deployed identity, DOM, or live QA acceptance is implied.
