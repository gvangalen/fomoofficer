# Security source review — a3105162ebeccbff8e891443caecad2226a802d3

Read-only review of the focused delta from `ee70c30ab5d411e4a101a715964638f69d8ede27`. **Result: one data-integrity blocker in the unit repair; no release clearance yet.** No edits, provider calls, production requests or protected QA access were performed.

## Blocker: repair can change literal saved user data

`_repair_parenthesized_unconfirmed_units` scans the entire answer for `entry (€100)` and similar fields when there is one completed unconfirmed strategy with a matching stored numeric value. It does not distinguish an asserted strategy level from literal, attributed data. A saved `read_profile.portfolio_goal` containing `entry (€100)`, quoted as `Je opgeslagen portefeuilledoel is "entry (€100)".`, can be rewritten to `entry (100)` plus an unrelated currency warning. The existing `_price_relation_claim_supported` expressly masks that exact attributed goal as data, but the new repair runs before it and lacks that exemption. An exactly quoted saved setup/strategy name containing the same substring can similarly be altered. This changes user-owned text and may break selected-name identity. Add negative regressions for exact attributed goal and saved names; protect those spans or restrict repair to proven strategy-level assertions.

## Other checks

- The time-only oldest-source repair requires one attested score candidate, a source-only full sentence, the exact pair and market reflected by completed active-asset reads, and rejects missing zone, historical questions, extra advice, multiple fields and unbalanced formatting. It replaces only the source clause with the attested oldest observation and reruns the full source-moment check. I found no scoped blocker in that branch.
- The unit repair only removes a unit when the number equals a stored entry, stop or target on one coherent completed unconfirmed strategy. The final price guard still runs, but it does not restore literal data once rewritten.
- I inspected the new targeted tests and retained-replay description. I did not independently run Build's reported 265 focused tests. Fresh full backend/provider gates and independent live QA remain separate evidence.
