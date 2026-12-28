# Independent targeted QA — PR1806 unified native portfolio goal

Verdict: **SOURCE_BLOCKED (P2)** on the reviewed dirty delta based on fa93a261cfb06a36283fc437fab479acdb472e60.

## Finding

**P2 — Edited target is stale after returning from Profile.** `mobile/src/components/portfolio/PortfolioPreferencesCard.tsx:45–49` fetches current preferences when Portfolio regains focus, but updates only the cash-alert threshold. `portfolio_goal`, `draft` and consequently `confirmedTarget` stay unchanged. The single Edit action opens the Settings portfolio editor (`mobile/src/screens/PortfolioScreen.tsx:119`), where goal confirmation can PATCH a new goal. Returning to the preserved Portfolio tab therefore shows the old target percentages and old cash deviation, or the original unconfirmed proposal when the goal was confirmed in Settings. MainTabNavigator preserves the screen; no unmount-on-blur behavior is configured. The initial fetch dependency list contains no focus state (component line37). This is material to the new coherent goal/cash summary.

The existing return-focus regression verifies cash settings only and does not change `portfolio_goal`. Closure needs an updated saved goal reflected after return, including confirmed/freeform transitions and a late-initial-read race, without issuing a new proposal or PATCH merely on focus.

## Checks completed

- Independently ran actual-component hook/element-double suite and preference helper suite: `node --experimental-strip-types --test scripts/portfolioCashSummary.test.mjs scripts/portfolioPreferences.test.mjs` in mobile: **15 passed, 0 failed** (12 component cases + 3 helper cases).
- `git diff --check`: exit0.
- Chart is a peer bordered card before the goal card; one noneditor edit link; no cash form on Portfolio. Wide tablet remains a right-hand vertical chart/goal stack next to capital overview; phone order remains chart then goal.
- Unconfirmed proposal uses proposed-cash label and explicit confirmation; saved typed goal uses confirmed target and signed percentage-point deviation. Freeform goal remains readable with no invented numeric target. Unknown current cash renders dash. Cash-alert status is quiet text.
- Confirmation is explicit; existing save lock prevents duplicate PATCH. No automatic PATCH was introduced. Main proposal-generation effect and cash focus cleanup/version protection are retained. Profile editor controls and validation remain in the editor branch.
- NL/EN/DE goal keys are present; app.json changes only buildNumber5→6. No backend/web/action/service changes in this dirty delta.

## Limits

Source/layout and component-double checks only. No native build6, physical device, real navigation session, browser screenshot, production account, network call to production, settings update, message, or order was tested. Real small-screen wrapping/Dynamic Type and build6 artifact/install need separate checks. Prior build5 signature/install evidence is not build6 evidence. No product files or tests edited by QA.

## Reviewed SHA256 hashes

- `mobile/src/components/portfolio/PortfolioPreferencesCard.tsx`: `1f76cf0042cbc1075f65452ef3264ebe13fb93c2ed4aabcd6f7151efab06aba4`
- `mobile/src/screens/PortfolioScreen.tsx`: `3d8b267333fd9b4e3906b0f95b91b992c3df908fdd4eff522f2d2ab01e1a8b97`
- `mobile/src/i18n/index.ts`: `2fc1b757903e1c27c9bb32fb2de6e86c539631c41c4b0281da58df433026feed`
- `mobile/scripts/portfolioCashSummary.test.mjs`: `0373f2209a7f262a4274bf9075b12269c581c855e0842c00bd5843cb0eb355e4`
- `mobile/app.json`: `40e70354462bf0381ed72941e34942050c87f09f54f0f1c52a15f99ebe527b71`
