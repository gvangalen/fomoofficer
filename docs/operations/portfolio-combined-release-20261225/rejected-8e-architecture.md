# Independent combined-release Architecture review —8e

Source: immutable8e573f9aaf25a4dabc2ba334e70ac0fa0abf3885, mobile-portfolio-combined-release/fomoofficer. Verdict: **SOURCE_BLOCKED for the requested native/tablet layout-consistency claim**, with one scoped P2 composition finding. Backend performance/data boundaries and upstream preservation have no new blocker.

## P2 — inserted result metric has a different sizing contract

`mobile/src/components/portfolio/BrokerAccountResult.tsx` uses fixed outer width48%/24% and value font22/25. Its three siblings in `PortfolioScreen.tsx::Metric` use flexBasis44%/20%, flexGrow1, tablet minWidth100 and value font20. The parent wraps with16px gaps, while the page switches to two content cards at window width1000.

For an ordinary1024px iPad window with zero horizontal safe inset, page gutters48 and between-card gap20 produce a478px left card; padding/borders leave about444px inner metric width. Three normal tablet metrics require at least300px; the result requires about106.6px plus48px of gaps:454.6px exceeds444. The result therefore wraps onto a separate row at only24% width rather than sharing the siblings' fill contract. Larger monetary values have much less space there, and the result type size is separately larger. This is a source-derived layout prediction, not a simulator screenshot or observed clipping claim.

Use a shared outer/value style contract for all four metrics. Choose metric columns from the actual card width, or explicitly use two columns when the tablet page has split content cards. Rebuild the native artifact from the resulting new frozen source; do not call the old8e artifact layout-accepted.

## Composition checks independently completed

- Exact HEAD checked. Only untracked node_modules links are present.
- Performance service, API delta, migration, web parsed-transport helper and native result component are byte-identical to source-cleared6ae320cd; owner/connection epoch, dated opening→closing period, nullable unsupported cases and separate API envelope remain intact.
- No FINN evidence schema, tool adapter, domain/model change versus definitive upstream8a8227c.
- All six diagnostic files independently compared against upstream8a8227c and their recorded SHA256 hashes: all identical. Artifact is at `mobile-portfolio-combined-release-20261225/upstream-diagnostic-preservation.json`.
- Compact Analyse keeps numeric score/source/status controls and rawScore=null explanation fallback; removed prose does not modify backend scores or order behavior.
- Portfolio→existing Settings editor route carries explicit source/environment, consumes its return flag and returns once without changing save/confirmation contracts.
- Independently ran the real checked-in native component/navigation/model tests: `node --experimental-strip-types --test scripts/portfolioEditorReturn.test.mjs scripts/portfolioCashSummary.test.mjs scripts/broker-account-performance.test.mjs` — **25passed,0failed**. These are local component/hook doubles and model tests, not native pixel-layout acceptance.

No product edits, PostgreSQL, production, provider, protected QA or contact actions. Reported full mobile/web gates and archive/full-backend progress remain Build evidence. No independent simulator, real-device or binary-signing/layout acceptance is claimed here. The dataflow composition is otherwise clear; the one layout finding is the remaining correction batch.
