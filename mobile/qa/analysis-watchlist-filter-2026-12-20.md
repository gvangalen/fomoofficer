# Analyse watchlist category retention

Application source: 6a12a32633e04cfe079150db00e8cb58531b5db4.

User report: selecting AAPL from Aandelen returns the watchlist to Alles after loading.

Cause: AnalysisWatchlistCard owned the filter and unmounted while the selected workspace loaded. Its remount initialized the filter to all. The filter now lives in WatchlistScreen, and both the inline watchlist and market picker use that controlled value. Only user category selection changes it; asset/pair requests and context behavior are untouched.

Build validation: TypeScript pass; lint zero errors and79 existing warnings;115 mobile tests pass. Explicit local API18001 web export passes. Signed iOS Release build, strict codesign verification and physical iPhone install/launch pass. Native JS SHA256:4561e2226f5acf92709acec5532175abbc7be8d4cfd66061fcec338b61b350cb.

Independent targeted QA: scoped PASS on source6a12a3263 at320/390px. A disposable local account had no AAPL, so browser-only GET overview responses were supplemented with synthetic AAPL(stock)/SPY(ETF); the actual local AAPL workspace GET was delayed1.6seconds. The watchlist card disappeared during loading and returned with Aandelen still selected and AAPL visible. Crypto/ETF/Alles/Aandelen filters and closing/reopening Markt kiezen retained the correct category. All nonGET local calls were blocked; no messages/businesswrites/production access. Screenshots remain local under /tmp/mobileqa-watchlist-picker-{320,390}.png.

Limits: synthetic watchlist entries do not establish actual AAPL-provider data correctness. Native category switching has not been separately observed for this source. No main merge or production deployment; no business writes or messages from Build.
