# Security source review — daaf177fa19582591a92fd403d82d2d53a1bbc1d

**Verdict: NOT CLEARED (P2, unsupported active-exit claim survives).** Read-only review against `0da39daee0990b384129062805633182a43a5d7d`; no provider, production or release acceptance is implied.

The two `execute` ledger writers now store `(NOW() AT TIME ZONE 'UTC')` in the naïve `bot_ledger.ts` column. The Paper fill query selects, filters and orders on the same ledger `MAX(ts)` event basis, retaining execution/order record clocks separately. The adapter marks original timezone unverified for historical naïve rows and the typed answer describes the UTC convention as a bookkeeping clock, not a proven exchange clock. The parent-projection check now examines all same-bot inventory children before accepting a strategy and checks same-ID direct score bounds. Those changes close the earlier scoped source issues for new events and current parent identity; historical rows still carry the explicit clock limitation.

**Remaining P2:** the completed stop-order coverage in `_minimal_read_answer` removes only sentences containing `stop*` or `bescherm*` from an already checked model answer. It then appends a caution about missing active stop proof. Semantically equivalent unsupported active-exit claims without those words remain and pass `supported()` and `turn_contract_gap`. Public exact-SHA repro using the existing B27 position evidence and a checked completed result:

| Original sentence | Result |
| --- | --- |
| `Er staat een actieve verkooporder klaar.` | completed, sentence retained |
| `De automatische verkoop loopt al.` | completed, sentence retained |
| `De positie wordt vanzelf verkocht bij het niveau.` | completed, sentence retained |

Each is followed by the disclaimer, leaving a contradictory and potentially unsafe answer. A source-only typed answer or a directed clarification should replace the unprovable protection claim; lexical deletion of selected model sentences cannot establish the remaining text is safe. The three existing negative tests cover only `stoporder`/`beschermd`/`stop` wording.

Own checks: inspected the complete product/test delta, both real `execute` writers, Paper fill SQL/adapter, parent identity path and completed-answer boundary; `git diff --check` clean. Ran the changed public clock/parent tests and historical SQL test: **28 passed**. The unsupported-synonym repro above was run read-only. Parent-reported 243 focused tests and local PostgreSQL diagnostics are Build evidence, not tests I ran. No protected fixtures, production, provider, or shared runtime/DB were accessed.
