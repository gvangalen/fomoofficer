# Independent source QA: 07d6ab8b9

## Verdict

**NOT_ACCEPTED_SOURCE: two P2 findings in prior-position proof.** The previous current-contract/current-bot-ID failures and the reported valuation-clock presentation failure are closed in local controller probes. The new prior-instrument check still rejects a normal producer shape and accepts a contradictory prior snapshot.

Exact clean HEAD verified: `07d6ab8b9dce862649038626cb3a856b1aff4090`, branch `codex/cfo-position-instrument-clock-repair-20261220`, worktree `/Users/gvangalen/.codex/worktrees/cfo-position-instrument-clock-repair/fomoofficer`. Complete product/test delta from `c83214ef797af0ef360a0ec39f47be46fde172f0` read, with surrounding controller, contract-builder and parent-proof logic. QA/release process/status and the existing local goal were used for scope only, not public runtime identity. No code/tests were modified.

## P2 A: Prior global-inventory prerequisite is not supplied by the normal position read

References: `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1169` calls `_paper_inventory_parent` over all prior evidence; `finn_v2_coach_source_fallback.py:1459` requires every inventory to be complete and completely unfiltered. Existing current-position prelude in `finn_v2_responses_read_executor.py` deliberately reads the relevant asset/quote inventory under the owned position scope, not necessarily a global inventory.

The new unit fixture adds an unfiltered inventory to its prior trace. That satisfies the helper but does not demonstrate that the real preceding question produces that prerequisite. The normal immutable public provider trace does not: it already proves the exact active setup/strategy/bot/instrument but contains a complete **filtered** inventory. The new helper rejects that prior trace and replaces the value/cost answer with an unnecessary generic position question.

Independent diagnostic using existing immutable public source data:

- Artifact `/tmp/cfo-score-band-quality-2b2ce67ef.json`, SHA256 `c36d74fee25adf3267ea722f083de2979e14dd77bd5033655653aedd59f185c9`, journey `position_value_not_cost`.
- Original first question: `Hoe staat mijn SOL/USDT Paper-positie ervoor en wat zou jij in mijn situatie doen?`, run `finn-v2-run-5915b8d148814d1ebf95a869991cd45b`. Completed actual prior source trace includes active setup12130 `Quality SOL USDT Rustig plan`, matching strategy8919, bot5930 and source instrument SOL/USDT market230; its inventory filters are **asset SOL / quote USDT / timeframe null / complete true**.
- Exact followup: `Is dat de huidige waarde of wat ik oorspronkelijk heb ingelegd? Welke bot hoort bij die positie?`, original run `finn-v2-run-784a05a170b34ebebf9a84bdd4c04973`. Use its actual current portfolio/global-inventory projections unchanged: held bot5930/current value8/cost10, same parent/name/instrument.
- Build the current contract with actual `build_turn_contract` and an explicitly reconstructed consistent owner7/conversation `portfolio-values`, immediate completed verified previous subject matching the source setup. Contract correctly selects setup12130. These owner/subject wrapper fields are a local test construction, not a claim about exported persisted provider metadata.
- Execute real `_minimal_read_answer` on 07d with that prior trace, current projections, previous-response flag and generated contract.

Observed: **clarification_required / portfolio_value_cost_subject_unverified**:

> Welke Paper-positie bedoel je? Dan kan ik de huidige waarde, geregistreerde kostprijs en bijbehorende bot samen controleren.

Control changing ONLY the prior inventory's three filter metadata fields to null in an independent diagnostic copy: **completed / portfolio_value_cost_projected**, named bot, last-calculated8, registered cost10, valuation `2026-12-20 02:56:09 CET`, retrieval `02:58:20 CET`. No quantities, IDs, quote, market, balances or current contract change. This mutation is a diagnostic isolation of the precondition, not authorized production normalization or a suggested way to forge global completeness.

A smaller public-fixture control gives the same result: `_position_value_cost_context()` succeeds; setting only its prior inventory `asset_filter='SOL'` causes clarification, even though its selected setup and current complete inventory are unchanged. The actual preceding position-read contract permits this filtered shape; current unfiltered completeness does not make the earlier projection global.

Expected: prove exact prior held-bot instrument continuity from evidence the real preceding route supplies, or make the supported producer supply the needed evidence. Preserve owner/conversation/immediacy, explicit instrument conflicts and current complete-parent checks. Do not silently relabel a filtered inventory as global or default to a different setup. This is a demonstrated source/controller false rejection over actual old provider projections, not a fresh 07d provider verdict.

## P2 B: Singleton candidate hides conflicting prior bot-ID observations

References: `finn_v2_guided_read_scope.py:1152` collects the full prior evidence, but `:1169` passes **[candidate]** rather than the original prior snapshot's bots into the new whole-account uniqueness check at `finn_v2_coach_source_fallback.py:1449`.

Current-snapshot duplicate bot IDs now correctly clarify. The same conflicting identity in the PRIOR snapshot is still accepted because the loop first ignores candidates belonging to another setup, then verifies a fabricated one-row candidate list. Its uniqueness count can only see that row. This is the same proof/render boundary class moved to prior lineage, not a new output arithmetic defect.

Independent full-controller reproduction:

1. Start the existing positive `_position_value_cost_context()` with immediate verified owner7/setup9/SOL, prior bot7/setup9/strategy11, SOL/EUR and complete unfiltered prior inventory. Keep the CURRENT account/inventory entirely unchanged and valid, bot7 current value8/cost10.
2. In only the PRIOR portfolio append another row with **bot_id7**, setup10/strategy12, `Andere Paper-bot`, `Ander plan`, `Andere strategie`, SOL/USDT, quantity1/value999/cost888/cash50. Add matching prior inventory setup10 SOL/USDT market3 with linked bot7/strategy12; prior inventory count2. Set prior aggregate totals equity1297/cash290/value1007/cost898. The original prior selected row remains SOL/EUR. This is a deliberate contradictory public in-memory snapshot, not an allegation of duplicate production DB primary keys.
3. Use the same exact factual followup and real `_minimal_read_answer` with its positive current target9, same owner/conversation and previous-response flag.

Observed: **completed / portfolio_value_cost_projected**. Full visible answer:

> Volgens de laatst gelezen Paper-portefeuille voor SOL:
> - Eigen Paper-bot positie (Paper): 0,1 SOL open.
> - Eigen Paper-bot laatst berekende positiewaarde (Paper): €8,00.
> - Eigen Paper-bot geregistreerde kostprijs (Paper): €10,00.
> Waarderingsmoment onbekend; dit bedrag bewijst geen actuele waardering.
> Portefeuille uitgelezen op 2026-12-18 14:22:22 CET.
> Voor de oorspronkelijke storting of afzonderlijke aankopen is een aparte historielezing nodig.

Direct boundary control with that exact prior evidence: `_paper_inventory_parent(prior_evidence, original_prior_bots, selected_setup_id=9, selected_bot_id=7)` returns **None**; the call-site form with `[original_selected_candidate]` returns **SOL/EUR**. Thus the intended whole-snapshot conflict check is bypassed by prefiltering its input. The output uses correct current8/10 and does not leak999/888, but its claimed same-position prior continuity is unproved. Expected: refuse conflicting prior observations before selecting the held-bot candidate; keep the original snapshot available to the uniqueness/coherence proof.

## Repeated Positive And Negative Controls

- Real current contract producer now emits target9 and the controller completes for two legitimate plans (SOL/EUR held bot7 plus SOL/USDT bot8). Only bot7's8/10 appears. This closes c832 QA finding A without selecting a page/default plan.
- Putting the duplicate bot7/different parent/quote in the CURRENT snapshot now gives `clarification_required / portfolio_value_cost_subject_unverified`, with no999/888. This closes c832 QA finding B at the current boundary.
- A coherent prior SOL/USDT inventory/bot followed by current SOL/EUR with the same IDs now clarifies. The simple reconfigured-instrument blocker is closed; A/B above concern the prerequisite and whole-prior-snapshot boundaries of that fix.
- `valuation_as_of=2020-01-01T10:00:00+00:00` now renders `laatst berekende positiewaarde`, explicit `Waarderingsmoment: 2020-01-01 11:00:00 CET`, and separate 2026 retrieval stamp. Invalid/missing valuation time explicitly says unknown and that the amount does not prove a current valuation. Retrieval is not promoted to source time. This closes the reported clock-presentation blocker without changing a max-age policy.
- Whole supported value/cost question grammar is the same pure function now shared with the contract builder. Added unknown plan clauses do not qualify for the special projection and remain on the existing ordinary route; that fact alone is not universal semantic verification of ordinary model prose.
- Product changes add no auth, executor, order, confirmation or fixture-write path. Existing minimal-source output/postchecks and persistence/cursor boundary remain unchanged by this delta. No fresh persistence or cursor attestation is claimed here.

## Independent Validation

Ran eleven existing modules on this exact source using `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`:

- `test_cfo_ordinary_source_recovery.py`
- `test_cfo_position_plan_parent.py`
- `test_cfo_saved_score_condition.py`
- `test_cfo_score_temporality.py`
- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_finn_guided_read_recovery.py`
- `test_finn_v2_responses_tool_runtime.py`
- `test_finn_v2_verified_turn_context.py`
- `test_finn_v2_source_moment_claims.py`
- `test_finn_v2_lineage_contract_responses.py`

All paths are under `backend/fomoofficer-backend/backend/tests/`. Result: **2393 passed,332 warnings,57.59s,exit0**. This explicitly listed selection differs from Build's reported2600 selection; it is not presented as independently reproducing that other total. No new tests, assertions, thresholds, skips or public matrix cases were added/edited by QA. Additional in-memory controller and proof-helper probes above are separate from that suite and found A/B despite its green result.

Source worktree remained clean. Earlier 2b/c832 source/content findings and artifacts remain unchanged. No provider request, DB query, product/test edit, new business fixture, protected/auth runner, browser/production access, deployment or new agent was used. Full backend/provider78/worker and end-to-end loader/storage/transport proof are outside this source assessment; no official live QA is active.
