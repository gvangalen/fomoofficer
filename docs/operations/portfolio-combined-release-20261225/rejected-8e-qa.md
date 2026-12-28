# Independent combined mobile Portfolio source/composition QA

Verdict: **SOURCE_BLOCKED P2**, immutable8e573f9aaf25a4dabc2ba334e70ac0fa0abf3885.

## Finding

**P2 — Live native account-result metric uses a different responsive width contract.** BrokerAccountResult.tsx:41 sets fixed width tablet24%/phone48%, no flexGrow. PortfolioScreen.tsx:267 ordinary Metric uses flexBasis44%/flexGrow1 with tablet20%/minWidth100. The real metricGrid wraps with16px gap. For a450px inner iPad capital grid, ordinary four metrics fit (4×100+3×16=448px); three ordinary metrics plus Live result need3×100+0.24×450+48=456px and wrap only the result. If it wraps, the result stays24% wide rather than filling the available row like Metric, constraining its dated status/result label. This inner width occurs around1032px window given tablet gutter24, two columns gap20 and card padding16. The Live/Paper layout therefore diverges. Use the same metric flex/minimum contract for the result component. This is source/layout arithmetic, not a physical screenshot observation.

## Composition checks

- Editor PreferencesCard, Settings source-aware return and navigation types byte-identical to reviewed256b; compact Portfolio screen differs from256b only by real BrokerAccountResult import/Live metric substitution. Short status/value labels retained.
- Both Analyse source files exactly match the earlier final null-score-guard review hashes. Unknown/null rows preserve operational assessment; scored rows suppress standard prose.
- Broker service, web component and readBrokerAccountResult helper byte-identical to accepted6ae; no return of parsed-fetchAuth bug or opening-cursor bug. Live uses broker SPOT account result, Paper still uses existing ledger result; per-bot Live positions and Paper totals unchanged.
- Independently compared all six diagnostic source/test bytes to upstream8a8227c and preservation record; matches. Did not inspect their runtime/content goal.
- Owner-token/focus/abort retirement remains as reviewed; finite/complete/account-binding/arithmetic gates prevent fictitious zero/result. Separate result info/dates/flows retained. No backend/action/FINN change beyond already reviewed broker source in composition.

## Independent validation

- Native focused portfolio/editor/helpers plus broker result model:28/28 PASS.
- Web broker result/model/real parsed-fetchAuth component integration:4/4 PASS.
- git diff --check PASS.
- No own PG connection: Build currently owns55437 and review55438 was not released. Existing6ae68/68 evidence remains historical exact-service coverage, not a fresh combined PG claim. Source responsive finding should be closed before new candidate acceptance.

Build6-platform/web7/fullbackend/nativearchive claims are separate Build evidence. Tracked export regeneration exists; this review did not sign off frozen artifact/export or deployment. No product/test edits, GUI, production/auth/real account/profile/order/coach action/protected runner or main/deploy by QA. Existing dependencies links untouched. Build8 installed phone is not this combined build9.
