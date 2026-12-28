# TradingView single frame

Application source: `a236aef2d`, draft PR #1791.

Only `CompactLiveChart` in `WatchlistScreen.tsx` changes: replace the outer CardShell (20px padding + 1px border per edge) with a plain View retaining the existing 12px bottom margin. TradingViewWidget keeps its own single frame, 420px height, clipping, theme, WebView source/bridge, interval handling and error behavior. Loading and missing-source branches remain present. The wrapper removal makes 42px more width available to the actual widget at the same viewport width.

## Build evidence

- TypeScript and Expo lint pass (0 errors / 80 existing warnings); web export passes.
- Signed iOS Release build and strict codesign verification pass.
- Native bundle SHA256: `8b2131737f24661bffca29e3653fec8f2bb898cbbb17f0218091f91f0c51b051`.
- Installation and process launch of `com.fomoofficer.app` confirmed by devicectl on the unlocked physical iPhone17Pro/iOS27.2.1.
- Build's CUA inspection on that device directly observed a loaded TradingView chart. Its frame reaches the same page margins as the benchmark card beneath it, without the extra outer card/padding; the price scale and volume remain inside the chart frame. The page was left displaying the chart. No interval change, chart setting, save, model message or trading action was invoked. Automatic app loading requests were not network-audited.
- This is a layout-only change; no new tests mirroring style properties were added. It does not claim price correctness, independent native QA, dark-mode native acceptance or trading/provider acceptance.

## Independent targeted check

Independent targeted QA: **PASS on a236aef2d for the layout scope**.

- At320px: widget frame x12..308, height420, border1; direct parent x12..308, height420, border0/padding0. At390px: frame and direct parent x12..378 with the same height/border/padding properties. Document width equals viewport in both cases; no horizontal overflow or duplicate outer card remains.
- Expo web displays the existing React Native WebView unsupported-platform fallback text inside the frame. The actual TradingView source/price/interval is not accepted by this web check; the directly observed loaded native chart is separate Build evidence above.
- Loading, missing-symbol and error behavior are source-preserved by the two-line wrapper-only diff; no new runtime-error-handling claim.
- All non-GET browser background requests were intercepted before the isolated API. No model/order/settings/business write or production fixture was used.

No main merge or production deployment was performed. Prior mobile evidence remains separately scoped to its recorded sources.
