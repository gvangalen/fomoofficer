# Final independent targeted QA — PR1806 unified native portfolio goal

Verdict: **NO_BLOCKER_SOURCE**, bounded to the current dirty mobile source based on fa93a261cfb06a36283fc437fab479acdb472e60.

## Previous P2 closure

The focus preferences read now updates the saved goal and parsed allocation, so returning from Settings reflects the edited target and recalculates cash deviation. An explicitly removed target clears the stale allocation and presents a refresh-required state with an explicit reload action; focus itself does not regenerate a proposal. The initial preferences response now checks the same read version before updating goal state, preventing an older initial GET from overwriting the newer return-focus result. Updating goal does not cause a second focus GET because the blur latch has already been consumed. Cleanup guards retained.

Earlier blocked evidence remains unchanged at `/tmp/mobile-1806-unified-goal-qa.md` (SHA256 3102cb5f6d78f8289fa76bcccdf1651cec65551a8772a9bc0988120a2f058114).

## Independent checks

- Actual-component hook/element-double suite and preference helpers: **17/17 passed**, command `node --experimental-strip-types --test scripts/portfolioCashSummary.test.mjs scripts/portfolioPreferences.test.mjs` in mobile (14 component + 3 helper tests).
- Additional read-only in-memory probes reused the actual component and existing harness: (1) newer focus result with 25/5/70 target arrives before old initial 15/5/80 target, preserving 25/5/70; (2) typed target changes to freeform on return and removes numeric target presentation. Both PASS; exactly two GETs, no POST/PATCH. These probes made no repository edits. Initial probe bootstrap had a file-path URL conversion error before importing/running component; corrected bootstrap then passed.
- Chart remains an independent peer card before unified goal summary. One edit action leads to the existing profile editor; no inline cash form on Portfolio. Proposed cash and confirmed target labels differ; explicit confirmation is locked against duplicate writes. Freeform goal does not invent allocation percentages. Current cash, confirmed cash target and signed percentage-point deviation are consistent in source.
- Cash status remains quiet text; Live/Paper keys isolated. Editor switch/input/save validation is retained. No automatic PATCH or proposal POST added by the focus path; explicit confirmation/reload retain their intended requests.
- NL/EN/DE new keys present. Native build number6, stable bundle ID. Only the stated five mobile source/test/config files are dirty (untracked node_modules symlink excluded). No backend/web/runtime/service changes reviewed or required.

## Limits

Targeted source/behavior QA, not native visual acceptance. Hook doubles do not prove physical navigation, platform wrapping, Dynamic Type, keyboard behavior or installed app identity. Build6 archive/signature/install and any postdeploy public identity require separate handoffs. No production/account inspection, business write, order, message, protected runner or physical device interaction performed. No product/test files changed by QA.

## Exact reviewed SHA256

- `mobile/src/components/portfolio/PortfolioPreferencesCard.tsx`: `1fb9c9a33d880ba5a7d7f717e2640984b7fb12cdc4b8827764753c5d9d6ecc40`
- `mobile/src/screens/PortfolioScreen.tsx`: `3d8b267333fd9b4e3906b0f95b91b992c3df908fdd4eff522f2d2ab01e1a8b97`
- `mobile/src/i18n/index.ts`: `1a536d56e12568ca5205a058c88becb4ce97b5f6a395c2dc71833e7c26202816`
- `mobile/scripts/portfolioCashSummary.test.mjs`: `3f5dc9213879c8391b51a69dffe36bbac1075c9892352f8528d873856b8ca2af`
- `mobile/app.json`: `40e70354462bf0381ed72941e34942050c87f09f54f0f1c52a15f99ebe527b71`
