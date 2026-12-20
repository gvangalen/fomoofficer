# Saved plan visual grouping

Application source:122bf1799295f9a38970d3a77044af41f2b7369d.

Each saved setup and its linked strategies now share one standard neutral surface with a visible border,16px radius,12px inset and16px separation from the next plan. Linked strategies have a localized heading and indentation/connecting rule. There is no enclosing card around the list. Existing setup/strategy/action handlers, exact IDs, creation and deletion contracts remain unchanged.

Build: TypeScript pass; lint zero errors and79 existing warnings; explicit local API18001 web export pass. Signed iOS Release and strict codesign verification pass; installed/launched on physical iPhone. Native JS SHA256:b55179e1a134b4c84417e947ebb520539633d6e7bb908db4d807ea400f3081dc. No new tests for this presentation-only change. No backend/businesswrites, main merge or production deployment. Native grouping interactions not separately observed for this source.

Independent targeted QA: ACCEPTED at320/390px. A real disposable local setup with two strategies and browser-only synthetic second plan/long names displayed separate bounded groups (x12..308 or12..378), one linked heading per group, connecting rules and wrapping names without document overflow. Setup and both distinct strategy editors opened their own ID/name and cancelled without saving. Only local GET and read-only POST strategies/query allowed; automatic allocation/analytics blocked. Screenshots remain local under /tmp/mobileqa-plan-groups-{320,390}.png and /tmp/mobileqa-plan-groups-long-{320,390}.png. Build also inspected the long-name320px screenshot. The synthetic second plan is UI-layout evidence only; QA did not test physical native interaction.
