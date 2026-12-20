# Security source review — de288fc9f3563e43358fd7a3212fe935e7c51b1e

## Verdict: NOT CLEARED

The new partial-context projection can publish a Paper bot's value with an asserted valuation moment even when that bot's own valuation is explicitly unavailable. This is a P2 source-provenance defect. The pinned development source should not be treated as a final release candidate. This assessment is read-only and does not judge protected/live QA.

## P2 finding: account valuation does not prove selected bot valuation

In `finn_v2_guided_read_scope.py`, the new `known_read_facts` branch checks all selected bot rows are identical and every **account** `read_portfolio.valuation_available` is true. It does not check the selected `PortfolioBotData.valuation_available` and `valuation_status`. Those bot-level fields are separate, explicit status signals in `finn_v2_evidence_schema.py` and `portfolio_overview_service.py`.

Public in-memory reproduction using `historical_rows()` from `test_cfo_live_partial_context_regressions.py`, with account `valuation_available=True` and selected bot changed to `valuation_available=False`, `valuation_status='unavailable'`: `_minimal_read_answer(B26, 'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.', rows)` returns `clarification_required/source_answer_unavailable` but states `gelezen positiewaarde €8,00` and a valuation moment. The same occurs with bot `valuation_available=True`, `valuation_status='missing_price'`. The existing final claim checks do not reject this projection.

Require the selected bot's own valuation availability/status and appropriate source moment before stating its current euro value. The registered cost can remain a separately bounded fact if its ledger evidence is valid; the historical order relationship must remain unresolved.

## Other source checks

- Confirmed clean pinned HEAD and `git diff --check`; reviewed five changed CFO service files, the new context tests, goal, and surrounding owner-bound read code. Ran the two new public test modules: **29 passed**; the two bot-valuation counterexamples above are absent from them.
- The additional selected-bot FrontDoor read uses the existing owner-scoped workspace lookup and read-only tools, with no proposal/pending operation. Explicit score-pair reads stay separate from the selected bot's read. The new partial-answer wrapper still blocks action clauses, preserves the original rejection/clarification state, and rechecks source moment, amount, currency, entity, price, profile and turn-contract claims.
- The score comparison change retains exact pair/source-time selection and states that new reads do not prove new indicator measurements. The plan capability branch only redirects mixed evaluation toward owner sources; it does not grant execution authority.
- I found no additional confirmed cross-owner or action-authorization bypass in this delta. The full runtime/provider and historical attribution B34 remain untested here.

## Limits

No product edits, provider, protected fixtures, production, DB, shared runtime, or broker actions were performed. Build's reported 2945 development passes and later full gates were not independently checked by this source review.
