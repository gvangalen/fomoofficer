# Retained full-suite RED and bounded READ-contract repair

The complete canonical backend run on `80f778a11d0a71a413c9c21fb6c85cf2b942b039` ended with 20 failures, 11,350 passes, zero skips and exit1 after420.49s. Original log SHA256: `03440d6a81879dbbd4c50ebc62246dec86311a19b50bb4312b5a51f920e5fe9a`. The runner stopped only its own verified PostgreSQL/Redis containers without deleting data. Port55439 was verified free and returned to the peer, who restored their original container. Unknown hostPG55440 was never used or stopped.

Independent QA triage SHA256 `bdbc7adf8d06821c8d5f64fef68f714c7523077c6d9a0a86a981c5498eeaf175` separates:

- Four genuine source/scope guard cases: a marketless source must not silently ignore explicit stored `pair`/`trading_pair` claims, and a quote alone must not select an arbitrary base/plan. The failing negative assertions are preserved; the source guard is repaired before the adapter. A selected owner/base plan without such a contradictory pair claim may still supply known rules with its pair and quote explicitly unknown.
- Nine superseded expectations that treated a catalog price unit as a saved trading pair or required total refusal instead of safely labeled base-only facts. Migrated tests assert that no pair, quote or market identity is invented, retaining the personal plan and level-currency checks.
- Seven fixture/schema cases: intended positive market identities now include stored active market ID/base/quote/venue and child identity, and the SQLite owner-isolation schema includes existing `bot_configs.symbol` and `trading_markets.venue` columns. Exact wrong-market/owner/currency and absence-of-execution-price assertions remain.

No question patterns, model instructions, action authority, confirmations or answer processing change. No assertion threshold is reduced and no case is skipped. The exact linked-strategy dictionary includes the new explicit identity fields while continuing to exclude execution prices.

The combined fifteen affected modules pass 1,944/1,944 in65.33s with provider disabled and a fresh isolated bytecode cache. Log SHA256: `3b0542b65d728370a0d48fc6da411008f7c117bede91a5dc0f3a6ff4535d8217`. Root's guard-only rerun separately passed270 cases; initial diagnostic failures and the original full RED remain retained.

The earlier complete real-provider action18 on80f passed18/18 with one attempt per case and55 issued/revoked/reuse401 sessions. Matrix SHA256 `3e1fbbab87b7f498e63e8820391aa2426c61d393aff554d315f2589310b5458b`; independent local audit SHA256 `d89deb410b95ba54d1d21aec5632aa9c48c39644aa8f3409f8f458732836d358`. Exact own API/worker inactivity, free API port, queue0/unacked0 and stopped provider containers were subsequently checked; cleanup proof SHA256 `20e56b348982b78657c6471ff248a17819a8ddec65370fa5148f30a5706e3d83`. This remains historical80f evidence, not acceptance of the changed guard.

Before a candidate push, require successor independent source review, a fresh complete canonical backend run, complete real-provider action18 and the separately reviewed READ3/capture probe. All three live source-coverage, measurement and content verdicts remain pending. Production data and ordinary user state have not been repaired or changed.
