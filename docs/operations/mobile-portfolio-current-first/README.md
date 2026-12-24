# Portfolio: current allocation before CFO proposal

User request: on mobile, show the current portfolio and its pie chart before the CFO allocation proposal.

The native portfolio preferences card now renders the existing current-allocation slot before the goal/proposal heading. Its separator is below the chart. The Settings editor has no allocation slot and keeps its existing content. Portfolio metrics, value guards, allocation calculation, proposal generation, confirmation, cash alerts and environment/account keys are unchanged.

The mobile website follows the same reading order: current allocation first, then goal/proposal. At the existing large-screen breakpoint the original two-column placement remains goal/proposal left and chart right, using explicit CSS order. The current-allocation heading is level two alongside the goal heading. No new styling, data requests or financial behavior.

Validation: native typecheck, lint (0 errors, 78 warnings) and iOS/Android Expo bundle exports passed. Frontend typecheck, lint:i18n, test:commands and production build/export passed. Bundle exports are compilation checks, not installed native builds or physical iPhone acceptance. This task does not merge or deploy; the existing live version remains unchanged. Independent targeted source/layout QA found no scoped blocker: native order including loading/unavailable content, unchanged Settings editor, mobile web DOM order and preserved desktop grid placement were inspected. No physical device/browser viewport, font scaling or rotation acceptance is claimed.
