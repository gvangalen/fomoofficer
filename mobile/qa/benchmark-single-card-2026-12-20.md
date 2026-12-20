# Single benchmark card — targeted mobile validation

Application source: `c29faaf0ff6bc43085957f1de9410c03d9fc24c1`, based on main `f5f3bfa73d817a757cbe84a5e07fb313f43026ff`.

Only WatchlistScreen changed: remove the inner benchmark Pressable border/background and unused card style, reduce benchmark-only padding 16→12, add button accessibility role. The outer CardShell, score values/bands/components and tuning open/save/close handlers remain unchanged.

## Measured validation

- TypeScript, Expo lint (0 errors / 80 existing warnings) and web export passed.
- Independent targeted QA on 320/390px: outer card x=12..308 / x=12..378 with 1px border and 12px padding; inner Pressable has 0 border / 0 padding. One visible card border.
- Existing tuning sheet opened and closed on both widths. No benchmark-weight save was invoked.
- The isolated local app did make automatic allocation-proposal/analytics POSTs and a preferences PATCH while loading/navigating. Therefore the whole UI run is not claimed write-free. These requests were not from the changed benchmark handler; QA used only disposable local accounts and no production account.
- Screenshots retained locally: `/tmp/mobileqa-benchmark-single-{320,390}.png` and `/tmp/mobileqa-benchmark-tuning-{320,390}.png`.
- Signed native Release build and strict codesign passed. Installed/launched on physical iPhone 17 Pro / iOS 27.2.1; existing session observed retained.
- JS bundle SHA256: `291dd376238a16c50781023f74015c7611eab89afb11747ab864fafb3788731f`.
- Native benchmark screenshot observation pending user navigation; native installation alone is not that acceptance.

This is scoped UI evidence, not score-calculation, provider, financial-execution, store or full native acceptance. No main merge or production deployment is part of this local followup.

Screenshot SHA256 (local QA, not native):
- 320px: `a314290a8bf3196f5627aedd59162a8a0e88959b6360ff82af740761df8edb98`
- 390px: `cec97b9fa8293a10d5695da4478e0dc1648f82996748aa5047ea5e91c84a5e29`

## Followup: remove duplicate Analyse footer chat entry

Application source: `aea301f4a800892852b590585335d407614f413e`. Remove only the generic bottom-page explanation Pressable (`analysis-explanation`) and its two unused styles; the global composer, indicator-specific modal/menu actions, history and benchmark remain.

- TypeScript, lint (0 errors / 80 existing warnings), web export, native signed Release and strict codesign passed.
- Independent targeted QA at320/390px: generic footer CTA count0, global Open CFO-chat count1. It opens to `CFO · Analyse · BTC/EUR`, matching the selected Analyse pair; closing restores the global bar. No chat message or benchmark save was invoked. Benchmark/history remain rendered and document width equals viewport width.
- Existing automatic requests during local navigation are the same as noted above; no claim that the entire UI run was write-free.
- Overlay screenshots: `/tmp/mobileqa-analysis-chat-320.png`, `/tmp/mobileqa-analysis-chat-390.png`.
- Updated native bundle SHA256: `a34be475565a86eeee264977816599fdc6f87bd1ef51993ba0c13aee62f2f5dc`.
- Updated signed build installed and launched on the connected iPhone. The specific native Analyse footer was not independently inspected; web UI and installation evidence remain distinct.
