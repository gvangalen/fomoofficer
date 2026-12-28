# Scoped QA: owner denial reasons

Pin `4231f7329d16b156809b43d0f4ab5cd8440f1e34` on base `10240c8cb1ec0f9f7ccbdcb3181db30829354229`; clean worktree.

**Source verdict: no blocker within the classification-only delta.** The API changes one consent-only claims reason. The denied-only classifier splits persisted owner account, test-domain and reserved owner reasons. The eligibility predicate, normal SID validation, session gate, lease/start, receipt, coaching, model and non-consent paths remain byte unchanged. The later post-session 404 remains generic `OWNER_NOT_ELIGIBLE`. The frontend accepts only the new fixed reason strings under its existing 403/404, exact-code, size and diagnostic-pane restrictions; raw body logging remains suppressed for consent.

Own validation: backend owning module 20/20 passed; Node diagnostic-status tests 3/3 passed. New assertions cover claims, account state, domain, reserved membership, foreign persisted row, empty SID and missing configuration. Malformed token/no-SID in `_ordinary_sid` and the later 404 race remain source fail-closed but are not newly exercised functionally by this owning module. No test assertions were removed.

Privacy limit: `OWNER_RESERVED` reports a fixed category only for the authenticated caller's own account, with no owner ID or exclusion set. Security should independently accept that category disclosure. The historical live `OWNER_NOT_ELIGIBLE` result is unchanged and does not identify a new root cause.
