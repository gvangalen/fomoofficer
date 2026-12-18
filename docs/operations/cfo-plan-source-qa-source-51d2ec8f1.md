# Independent QA source review

## Verdict

**No scoped blocker found** in application diff830a69144b37c11412d3bf5371857192a685fa5f..51d2ec8f1b2f786961fab85397c01375a3805c51. Read-only static review, separate from the accepted local44-turn content review. No code/test changes, test execution, provider/browser/production/protected workflow or new agent.

## Reviewed Boundaries

- BotRepository.get_latest_bot_decision adds reason_json without weakening the existing user_id+bot_id filter or newest-decision ordering. BotToolAdapter projects saved decision_reason separately from guardrail_reason. Shared bounded_decision_reason replaces the duplicated history normalizer rather than creating different normalization rules for status/history. Legacy reason alias can still fall back to guardrail when saved reason is absent; the model boundary explicitly prohibits presenting that as a saved cause. It remains a live regression target, not a proven static bypass.
- Guided read recovery still requires unavailable status with an allowlisted incompleteness/source rejection, read/evaluate polarity, no financial execution intent, and an eligible answer kind. Generic policy/execution denials are not admitted by the added source-clock/price rejection reasons. The fallback allowed scopes derive from the existing server turn contract, not arbitrary user tool names.
- Selected-plan recovery does not reuse rejected prose. It requires one positive integer target, completed identical setup reads, exact saved name/ID/asset/pair and the shared selected-source matcher. It states saved band/no-filter facts only and explicitly leaves current market eligibility unresolved. It does not convert an old score into current eligibility.
- Inventory recovery requires complete coherent owner-read inventory, consistent count/filter headers, exact per-row identity/market checks and no explicit competing plan selection. Model-generated targets are not treated as user choices. Current position-parent recovery requires coherent Paper holding snapshots and matching parent/pair/quote/market; historical purchase-pair proof is expressly excluded.
- Profile recovery uses known enumerated profile labels and a single exact inventory target; it does not render raw goal text or price levels. Renamed/rebound rows, competing instrument or excluded pair prevent this recovery. The reused inventory_setup option is subordinate to an actual active-setup read when one exists, so it is not an alternate way to hide a conflicting completed setup read.
- Front-door setup choices issue a fresh owner-scoped inventory read, optionally exact quote, rather than resurrecting an earlier model-selected plan. The explicit personal-plan parser now uses the common positive pair parser and keeps unsupported catalog-pair rejection. Prior setup continuation adds positive/negated-pair checks rather than accepting a negated prior instrument.
- The source-moment change uses component-specific observation sets and refuses to let an appended correct oldest-source tail validate a wrong component clock elsewhere. Multi-component ambiguous assignments fail closed. Report/read/quote clocks are not made equivalent to observation time by this diff.
- The new recovery paths are used from minimal answer verification and directed recovery; these are distinct stages, not an unused duplicate public route. After recovery, the inspected source/entity/profile/price validation remains present. No new order/confirmation/Live action path or auth exception was introduced.

## Regression Coverage Read

Inspected the added source test coverage for saved cause versus guardrail, exact selected setup/no-filter, wrong/ambiguous source identity, negated/unsupported pair, complete inventory versus default model target, malformed or conflicting position-parent proof, Paper/Live source-clock separation, conflicting equivalent source clocks, profile recovery boundaries, policy/execution denial, component-clock borrowing and oldest-source alias laundering. Tests were read, not rerun by QA under this assignment.

## Residual Risks / Limits

- This is a sizable rule-based recovery increment, especially finn_v2_guided_read_scope.py. Coupled local imports into private shared helpers and Dutch lexical gates increase maintenance sensitivity; future changes should keep negative identity/locale/polarity tests alongside positive cases. This is a maintainability risk, not a demonstrated blocker requiring unrelated refactoring before this release.
- Several new rich recoveries are intentionally Dutch-only. Other locales retain existing conservative fallbacks; equivalent localized helpfulness is not established by this review.
- Historical decision-parent IDs remain absent from some tool projections. The current-parent explanation must not be interpreted as historical configuration attestation. The reviewed content preserves that caution; do not remove it solely to match raw DB-based grading.
- Static checks cannot prove DB query behavior, dispatcher call-site reachability for every runtime shape, persisted/visible answer equality or model adherence to reason-field guidance. The existing final-source runtime/action gates and later immutable-SHA live tests remain necessary.
- No full repository security/architecture certification or frontend/mobile review is claimed. No new P1/P2 or concrete dead-route/guard-bypass defect found in the inspected repair diff. Existing content verdict and previous live NOT_ACCEPTED are unchanged by this source-only report.
