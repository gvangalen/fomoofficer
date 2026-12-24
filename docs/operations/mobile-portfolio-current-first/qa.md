# Independent targeted QA — Portfolio current allocation first

Verdict: NO_BLOCKER_SOURCE for the small render-order/layout change on base20539c33345bed57cce20f1d008d968e206531d1. Implementation was uncommitted at review. Exact three reviewed source hashes are in /tmp/portfolio-current-first-source-hashes.json.

Read-only checks:
- Native PreferencesBody renders the allocation ReactNode before Jouw portefeuilledoel and every proposal/editor/cash control. PortfolioScreen always supplies that node. Valid allocation, unavailable allocation and loading-era unknown placeholder therefore all precede the proposal. ResourceStatus and capital metrics remain in their prior positions.
- Native phone/tablet order follows the same component tree. At widths720–999 the outer layout stays stacked; at>=1000 capital overview remains the first/left child and current allocation precedes the proposal in the right preferences column. The chart and its sizing/legend math are unchanged; only its separator moves from top to bottom.
- Settings hosts editor/flat PortfolioPreferencesCard without an allocation prop. That empty slot adds no separator/content, and existing editor text/inputs/actions remain in the same relative order.
- Web DOM now contains current allocation first with an h2, then the goal/preferences/proposal block. Belowlg the single-column grid follows that order. Atlg the explicit goalorder1/chartorder2 maintains the existing desktop1fr+300px two-column placement and left separator on the chart; the mobile bottom separator is removed atlg.
- Source diff contains no data, effect, state, API, save/confirmation/action or valuation-math change. No backend/ops/workflow diff. git diff --check clean. No new tests or product edits made by QA.

Limits: source/layout review only. No browser/auth/production access, physical iPhone/iPad/Android test, viewport screenshot, screen-reader traversal, dynamic font-size or rotation measurement. Device clipping/readability and native runtime behavior are not independently accepted by this report. Build's currently running typecheck/lint/platform exports/frontend gates remain separate measurements. Frozenhead/export parity may be checked after those complete. Existing CFO-content status is not changed by this order-only task.
