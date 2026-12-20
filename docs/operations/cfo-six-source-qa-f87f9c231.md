# Independent exact source QA: f87f9c231

Terminal verdict: **NOT_ACCEPTED_SOURCE**. The five disclosed single-field direct-node cases and same-parent generic actor controls improve, but a combined foreign strategy-node case still completes joined advice. The broader unchanged regression slice also has23failures, representing two additional source/clarification regressions. Later41697e952 or Architecture repairs are not part of this pin or verdict.

Exact clean pin `f87f9c23189e339fc178b9a4a371fa76bfdd74c0`, `/Users/gvangalen/.codex/worktrees/cfo-known-context-complete-source-graph/fomoofficer`, increment fromf135911837. Independent QA read-only product/test/controller review. No source/test/assertion/rubric edits by QA.

## P2 A: an entirely foreign direct strategy node is skipped

`finn_v2_guided_read_scope.py:1604-1612`: the new comparison locates a parent through strategy_id or setup_id. When neither ID resolves, only read_active_setup has an absence check; a read_linked_strategy simply continues. As a result, changing ONE ID is caught, but changing BOTH leaves an empty conflict set and preserves an alternative completed recovery after ordinary proof refused it.

Independent full-controller reproduction:

1. Load existing public `backend/fomoofficer-backend/backend/tests/fixtures/cfo_generic_owner_covering_read_context.json` and deep-copy tool_trace. Current setup17241/strategy12602/Paperbot8283/AAPL/USD; complete covering and filtered inventories remain unchanged.
2. In EVERY completed read_linked_strategy observation only, set data.setup_id=999 AND data.strategy_id=999. Leave names, current setup, inventory, bot/status/portfolio, scores, clocks and contract unchanged.
3. Use original question: `Apple is vandaag goedkoper, maar mijn Paper-bot koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen?`
4. Prepared nl/proposal_analysisNone/previous_responseNone/uses_previous_responseFalse, draft `Ik kan dit nog niet onderbouwen met betrouwbare gegevens.` Invoke actual `_minimal_read_answer` owner7/conversationqa-f87-direct-graph/EuropeAmsterdam, no inner-verifier stub.

Actual: ordinary_coach_recovery_subject=None; current_owner_source_conflicts(question=original)=empty; full controller **completed/reasonNone**, with the original joint parent/strategy advice:

> Wacht met bijkopen volgens dit plan: Je opgeslagen AAPL/USD-plan vraagt een benchmarkscore van 90–100. De gelezen score is 50 (laatst beschikbare momentopname), dus onder die band: de scorevoorwaarde is niet vervuld. Eerst de eigen voorwaarden toetsen past bij je opgeslagen voorzichtige risicostijl.
> - Plan: opgeslagen setup ‘Quality AAPL USD Rustig plan’, scoreband 90–100; gekoppelde strategie ‘Quality AAPL USD Rustig plan Strategie’.
> - Botbeslissing: hold op 2026-12-20 13:01:32 CET; opgeslagen reden: Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.
> - Deze Paper-bot staat nu gepauzeerd in handmatige modus.
> - Je huidige positie bij deze Paper-bot is 0,1 AAPL, nu €8,00 waard tegenover €10,00 kostprijs.
> - Dit holdbesluit is een beoordeling, geen uitgevoerde order.
> - Benchmarkscore voor AAPL/USD: 50 volgens de gelezen scorebron; oudste indicatorbron 2026-12-20 12:53:32 CET.
> Volgende controle: toets bij de volgende beoordeling opnieuw of de AAPL/USD-benchmark binnen 90–100 valt, samen met de overige voorwaarden van deze setup.

The requested current parent/strategy are17241/12602; the only completed direct strategy now asserts999/999, absent from the complete inventory. This is not a missing legacy field. Treating the direct node as uncorrelated must not authorize its requested joined plan response through a later fallback. Preserve independently supported facts and an unresolved edge if useful; do not require a matching wrong node before recognizing that its expected edge was not proved.

Independent controls: each original single mutation setup999, strategy999, pairAAPL/EUR, market999, active-setupID999 now gives a conflict clarification. Direct base_amount20 and current minimum45 also give direct_node_configuration, no joined recommendation. Coherent original completes. These controls do not waive the combined case.

## P2 B: legacy unknown instrument is misclassified as contradictory identity

Unchanged original test `test_cfo_parent_identity_and_fill_clocks.py::test_current_named_parent_rejects_contradictory_supplied_edges[legacy_missing_market]` fails. Positive control supports current named parent facts without granting a historical/unknown market join. New direct-node comparison treats inventory null/unknown instrument metadata as a contrary declaration when the same parent ID's direct read contains instrument facts, and overwrites that useful explanation with a source-conflict question.

Exact public fixture facts from the existing test:

- Parent9, nameEigen plan, symbolBTC, bot304/strategy11. Inventory parent pair/quote/market areNone; linked bot pair/quote/market likewiseNone.
- Direct active setup and linked strategy have the SAME parent9/strategy11, BTC/EUR/quoteEUR/market22.
- Question: `Mijn BTC/EUR-score is beschikbaar, waarom zegt bot 304 dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen.`
- The pre-existing known_read_facts positive relation passes. Full checked_answer now returnsclarification_required/current_owner_sources_conflict, with direct_node_identity, and no longer retains `huidige opgeslagen koppeling van Paper-bot 304` as originally asserted.

Actual replacement starts `De gelezen plan- en botgegevens spreken elkaar tegen.`, states independent Eigen plan/41.7 and position/cost facts, then asks to recheck the plan-bot coupling. The earlier expected distinction was known current parent/strategy/name versus unproved instrument or historical decision link. Unknown stored market metadata does not by itself prove a contradicting parent. Do not repair by granting a historical pair, relaxing a real contrary supplied market, or deleting the positive assertion. Preserve the partial current-identity proof and label only the missing market/decision relationship as unknown.

This is one of the23 original suite failures, not an assertion added by QA in this review.

## P2 C: generic actor-choice guard overwrites directed unknown-name clarification

`finn_v2_run_service.py` new generic_bot_choice_needed/finalize treats several unrecognized literal-name forms as generic bot ambiguity because `_has_explicit_bot_name` is not the whole-message owner selector. Existing FrontDoor whole-message proof correctly refuses page authority, but the final guard replaces the directed missing-name question with 'multiple matching bots' based on all owner bots.

Unchanged whole-FrontDoor test `test_cfo_live_partial_context_regressions.py::test_b18_selected_unbound_bot_and_explicit_pair_are_not_silently_a_different_bot[lowercase_unknown]` independently repeated. The test uses FakeResponses and public owner-resolver/read stubs, NOT a real provider or DB. Original assertions verify page129 is not selected for the supplied unknown name and no supplemental selected-bot read is made.

Exact question:
> Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Ik bedoel mijn bot onbekenderobot.

Actual full controller output, observed through a return-original wrapper solely to print the result:

> Ik kan nog niet vaststellen welke van je bots je bedoelt.
> Opgeslagen BTC/EUR-setup: ‘Eigen plan’.
> Laatst gelezen score voor BTC/EUR: 41.7/100; oudste indicatorbron 2026-12-17 01:00:00 CET.
> Paper-positie van bot 129: 0 BTC; deze positielezing bewijst geen handelspaar voor het botbesluit.
> Paper-positie van bot 304: 0,1 BTC; deze positielezing bewijst geen handelspaar voor het botbesluit.
> Voor Paper-bot 304: gelezen positiewaarde €8,00; geregistreerde kostprijs €10,00. Dit bewijst geen oorspronkelijke aankoop of orderkoppeling.
> Paper-waardering op 2026-12-18 14:20:00 CET.
> Ik behandel deze afzonderlijke feiten daarom niet als één bewezen koppeling.
> Welke opgeslagen bot bedoel je? Er zijn meerdere passende bots in je account.

Actual reason=current_owner_bot_ambiguous. There is no evidence that these known bots match the explicitly supplied unknown literal. This is not merely the absence of the exact string 'opgegeven naam': the replacement changes a name-resolution problem into a generic positive-match ambiguity and drops the given name/description from the next question. The original owner/page refusal remains effective; no wrong execution or new owner access is inferred. Preserve the directed unknown-name clarification rather than overriding every incomplete answer with a generic actor choice.

Twenty-two existing unknown-name forms fail the same original assertion in the full slice: lowercase_unknown, predicate_unknown, qualifier_unknown, appositive_unknown, lower_appositive_unknown, correction_unknown, state_name_unknown, bare_noun_unknown, definite_noun_unknown, compound_unknown, robot_unknown, reported_name_unknown, reported_label_unknown, reported_reverse_label_unknown, question_label_unknown, state_question_label_unknown, page_question_label_unknown, later_question_label_unknown, later_state_label_unknown, prefix_label_unknown, later_name_unknown, later_quoted_name_unknown.

Build subsequently reported a separate41697e952 correction restricting generic actor override to completed outputs. It is not in this reviewed pin; no retroactive pass is claimed here.

## Tests and other reported blockers

Exact seven complete modules: owner_inventory_coverage, public_wrong_zone_answers, parent_identity_and_fill_clocks, runtime_parent_regressions, live_partial_context_regressions, account_required_reads, account_held_plan_context. Venv `/tmp/cfo-integrated-validation-venv/bin/python`, PYTHONPATH=backend/fomoofficer-backend.

- First run: **23 failed /280 passed /103 warnings /24.43s /exit1**.
- Independent terminal rerun with --tb=no: **23 failed /280 passed /103 warnings /23.74s /exit1**. Same failures; counts are not added together.
- Focused original legacy_missing_market +lowercase_unknown: **2failed /102warnings /1.40s /exit1**, unchanged assertions.
- Additional pure/controller single/combined-ID/configuration probes above; no source or test edits.
- Same-parent second-actor controls with same/different strategies and both unsubstantiated/prior completed drafts are in owner_inventory_coverage and passed within the280 positives. This is useful new protection, not whole-source acceptance.

Build also disclosed two Architecture findings on this exact source: incomplete inventory can legitimize absent setup999, and repeated same-ID configuration/dca_day disagreement can be hidden by last-wins parent selection. They remain known unresolved source blockers; this QA report does not count them as independently rerun probes. P2A above is an additional complete-controller foreign-strategy observation with a complete covering inventory. P2B/C are independently measured existing regression failures.

## Limits and preservation

No product/test/assertion/rubric/artifact modifications, new fixtures, provider/DB/protected/production calls, new agents, business actions or deployment by QA. FakeResponses logs may say 'provider round' but use only in-memory test doubles. Original authored19-test checksum is checked separately; no test-authoring permission is assumed in this source task.

Earlier f135/b9 source failures and accepted focused12 content reports remain separately scoped and unchanged. No f87 provider, full84, backend/worker release, persistent focus/cursor, CI/deploy/public identity or official live verdict is issued. Neither passing200 targeted controls reported by Build nor the280 passes here override the complete-controller negative case or the23 retained original failures. Source must be reviewed again on the next exact immutable correction; later worktrees are not implicitly accepted.
