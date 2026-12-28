# Security source review — 1625cb4cb7117b66f72cde6641436ad7c5b2376c

Scope: read-only incremental review against 7315a56f0. I inspected the changed `known_read_facts` snapshot selection and its unit and guided-recovery regressions. I did not edit product code, run provider or protected QA, or probe production.

Finding: no scoped blocker. The current-parent fact now examines every relevant completed Paper portfolio snapshot before filtering rows. Each snapshot must contain exactly one row for the decision's positive integer bot ID, that row must have a real integer ID and `is_live is False`, and all matching rows must agree. An empty earlier or later snapshot, duplicate same-bot row, or Live same-bot row therefore prevents the parent and separate decision facts. Existing exact pair, position, parent, market, and bounded name/reason checks remain. No selector, executor, or authorization path changes.

The added tests cover empty snapshots in both orders, duplicate and Live rows, and two guided-recovery cases. Build reports 493 focused tests and a retained-answer replay; those are Build measurements, not independently rerun here. This source review does not certify the full backend/provider matrix or live behavior.
