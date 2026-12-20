# Independent source QA: c83214ef7

## Verdict And Identity

**NOT_ACCEPTED_SOURCE: two P2 findings in the new value/cost continuation boundary.** The earlier two 45a account findings reproduce as repaired. This is a read-only local source/controller review, not provider, worker, production or release acceptance.

Pinned HEAD independently verified: `c83214ef797af0ef360a0ec39f47be46fde172f0`, clean branch `codex/cfo-score-band-review-repair-20261219`, worktree `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`. Complete product/test diff from `45a1d2cdce27c419c3f3c3926610f7f9ba797b49` reviewed. Root/QA instructions, canonical release process/status and the local score-band goal provide scope; no current production identity was inferred from documentation.

## P2 A: Real contract construction loses a valid multi-plan position followup

References: `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1131`, `finn_v2_run_service.py` new portfolio-value branch near 2437, and existing `finn_v2_turn_contract.py:168`.

The new renderer requires exactly one current contract target equal to the immediate trusted prior parent. Its multi-plan tests supply that target manually. The actual contract builder does not infer a setup reference from the supported question `Is dat de huidige waarde of wat ik oorspronkelijk heb ingelegd? Welke bot hoort bij die positie?`. When the current unfiltered inventory contains two setups, it returns `targets=[]` even with the verified previous subject/contract. The new branch then forces an unnecessary generic position clarification rather than delivering the correctly identified position.

Independent producer-to-consumer reproduction (no mocked renderer or forged positive target):

1. Use existing `_position_value_cost_context()` from `test_cfo_coach_fact_boundaries`. It establishes owner7/conversation `portfolio-values`, immediate completed verified setup9 `Eigen plan`/SOL and prior held bot7/strategy11. Current complete unfiltered inventory and Paper account prove the same current parent, quantity0.1, value8 and registered cost10.
2. Add a legitimate second same-pair Paper bot8/setup10/strategy12 named `Andere Paper-bot`/`Ander plan`, quantity1, value20, cost15, cash50, with corresponding inventory children. Inventory count2; global totals equity318/cash290/value28/cost25. Original selected bot remains unchanged. Prior trace still unambiguously identifies held bot7.
3. Build the CURRENT contract using the real `build_turn_contract(message=q,tool_trace=({'name':'get_personal_context','result':{'results':rows}},), previous_subject=previous['verified_setup_subject'], previous_contract={'question':'Hoe staat mijn SOL/EUR Paper-positie ervoor en wat zou jij doen?','targets':[{'setup_id':9,'name':'Eigen plan','evidence':{'symbol':'SOL'}}]})`.
4. Feed that generated contract, original current rows and verified previous state into real `_minimal_read_answer`, owner7/same conversation. Model text can even be the correct `De waarde is €8 bij een geregistreerde kostprijs van €10.`.

Observed: generated **targets=[]**; terminal **clarification_required / portfolio_value_cost_subject_unverified**:

> Welke Paper-positie bedoel je? Dan kan ik de huidige waarde, geregistreerde kostprijs en bijbehorende bot samen controleren.

Control: remove the second legitimate bot/setup; the same real builder emits target9 and the controller completes `portfolio_value_cost_projected`, delivering bot7/current8/cost10. The difference is not ambiguous prior position identity, wrong owner, missing current inventory or contradictory balances. The tests that manually insert target9 do not cover the contract-production seam. This is an observed local usability failure, not a claimed provider/live failure. Preserve whole-question, owner/conversation/immediacy and current-parent checks when repairing the seam; do not choose a default from the two setups.

## P2 B: Selected-parent proof and renderer disagree on duplicate bot-ID identity

References: `finn_v2_coach_source_fallback.py:1440` (`_paper_inventory_parent` filters by bot AND setup before checking uniqueness), `finn_v2_guided_read_scope.py:1170` / `:1189` (checks selected parent then passes only bot_id), and `finn_v2_coach_source_fallback.py:1054` (display filter uses bot_id alone).

A contradictory current account can contain two observations for the same bot_id but different parents. The proof accepts one matching `(setup_id,bot_id)` row, yet the reused renderer displays BOTH rows sharing that bot_id. Full existing post-verifiers still return completed. This violates the claimed only-proved-parent output boundary; a malformed/conflicting snapshot must be refused, not partially trusted and then rendered more broadly.

Independent full-controller reproduction:

- Start the same existing positive `_position_value_cost_context()` with its valid target9, prior bot7 and current bot7/setup9/strategy11, SOL/EUR, `Eigen Paper-bot`, quantity0.1/value8/cost10/cash240.
- Add another current row with **bot_id7**, setup10/strategy12, `Andere Paper-bot`, setup name `Ander plan`, strategy name `Andere strategie`, quantity1/value999/cost888/cash50. Add inventory setup10 with the corresponding bot7/strategy12 children. Set inventory count2 and correct aggregate totals equity1297/cash290/value1007/cost898. No negative/NaN or arithmetic inconsistency is needed.
- The second row can use either SOL/EUR or SOL/USDT (market3/quoteUSDT with matching inventory); both were independently executed. The immediate previous trace remains only the genuine selected bot7/setup9. Use exact question from A and the real minimal controller.

Observed in BOTH variants: **completed / portfolio_value_cost_projected**, with this full visible answer:

> Volgens de laatst gelezen Paper-portefeuille voor SOL:
> - Eigen Paper-bot positie (Paper): 0,1 SOL open.
> - Eigen Paper-bot huidige positiewaarde (Paper): €8,00.
> - Eigen Paper-bot geregistreerde kostprijs (Paper): €10,00.
> - Andere Paper-bot positie (Paper): 1 SOL open.
> - Andere Paper-bot huidige positiewaarde (Paper): €999,00.
> - Andere Paper-bot geregistreerde kostprijs (Paper): €888,00.
> Portefeuille uitgelezen op 2026-12-18 14:22:22 CET.
> Voor de oorspronkelijke storting of afzonderlijke aankopen is een aparte historielezing nodig.

Control with genuinely distinct second bot_id8: completed output contains ONLY `Eigen Paper-bot`,8/10. Same-ID/same-parent duplicate under another strategy already clarifies. It is the conflicting-parent duplicate that slips through the parent filter and then broadens again in rendering. These probes are deliberate contradictory in-memory public fixtures, not a claim that the real DB currently has duplicate primary keys or that production returned this snapshot. Expected: reject conflicting observations for the proved bot before rendering; no other parent/quote's999/888 may appear as part of this one-position answer. Keep other legitimate bots in the original evidence rather than fabricating a singleton account.

## Earlier Findings And Intended Repairs

- **45a account A closed in repeated independent full-controller probe:** completed active setup + strategy, linked bot unavailable, sole complete inventory still produces `account_inventory_plan_projected`, named `Eigen plan`,90-100 and bounded missing-source explanation. Generic `Welk plan wil je bekijken?` draft is discarded.
- **45a account B closed:** genuine nested `latest_bot_decisions` entry for exact Paper bot/pair now suppresses only the false decision-missing statement. With no score read the controller correctly says only the current score is missing. Empty/null operational latest-decision states no longer count as decisions. No hold/fill or current eligibility is inferred from source presence.
- Partial account proof always attempts typed full rendering first, then inventory-only rendering through the same source/entity/profile/price/cost/turn postchecks. If no verified projection succeeds the new branch clarifies, not raw-generic pass-through. No price-unit stripping or extra action authority was introduced.
- The single-parent exact value/cost question now deterministically projects current value8, registered cost10 and the actual Paper bot instead of retaining the reversed model arithmetic. The answer explicitly requires a separate historical read for original deposits/purchases. This is a bounded source/controller check, not retroactive acceptance of `position_value_not_cost/2` in the old immutable provider artifact.
- Named `get_active_plan_and_strategy` reads add the owner-wide inventory as supplemental context. Primary scopes and current pair selectors are preserved; selector `{}` for inventory still executes only with this executor's owner. Ordinary unnamed calls are unchanged. Existing mocked-executor tests exercise available/unavailable supplement and duplicate literal names; duplicates clarify rather than choose arbitrarily. No new read tool, authentication route or fixture permission is present in the diff.
- The old immutable ALL78 result remains **NOT_ACCEPTED_LOCAL75/78**, raw70/78 unchanged. No fresh78 provider/content acceptance is supplied here; named-choice runtime success still requires the pending real-provider gate.

## Validation Actually Run

Eight existing modules, exact clean c832 source, venv `/tmp/cfo-integrated-validation-venv/bin/python`, pytest `-q --disable-warnings`:

1. `backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py`
2. `backend/fomoofficer-backend/backend/tests/test_cfo_position_plan_parent.py`
3. `backend/fomoofficer-backend/backend/tests/test_cfo_saved_score_condition.py`
4. `backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py`
5. `backend/fomoofficer-backend/backend/tests/test_finn_coach_evidence_plan.py`
6. `backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py`
7. `backend/fomoofficer-backend/backend/tests/test_finn_guided_read_recovery.py`
8. `backend/fomoofficer-backend/backend/tests/test_finn_v2_responses_tool_runtime.py`

Result: **2336 passed,326 warnings,56.49s,exit0**. Original negative owner/conversation/immediacy/parent/strategy/duplicate/Live/historical/NaN/inventory/source-conflict tests and named-read primary/supplement tests are included, not removed or weakened by QA. Independent additional controller probes found A/B despite that green suite.

Source inspection also confirms the existing minimal-source persistence boundary near `finn_v2_run_service.py:3755` replaces a differing reusable provider exchange with the delivered typed answer and marks its cursor nonreusable. This patch does not change it. Actual DB persistence, polling/SSE, worker/cursor continuation and end-to-end loader provenance were not independently executed here and are not claimed verified by the in-memory wrappers.

## Limits

Read-only source review and pure/local tests only. No product/test edits, DB queries, provider calls, business fixtures, protected runner/authentication, production/browser activity, deployment or new agents. Tests/probes leave the source worktree clean. Findings are pinned to c832; earlier failed source/content/live reports are retained and not waived. Full backend/provider78/worker and release gates remain separate pending evidence.
