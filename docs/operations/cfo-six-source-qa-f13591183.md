# Independent exact source QA: f13591183

Terminal verdict: **NOT_ACCEPTED_SOURCE**. The exact b9 direct-bot/portfolio and extra-asset probes are closed. One meaningful gap remains in the same source-coherence family: contradictory direct setup/strategy reads are not part of the final conflict comparison and can still produce completed joined advice.

Exact clean pin `f135911837da66fba45b792d5467c221116faece`, `/Users/gvangalen/.codex/worktrees/cfo-known-context-owner-edge-closure/fomoofficer`, increment from `b9ddf89f6057bdc96219d8999a94e369207753e8`. This is independent local read-only source/controller review, not provider or release acceptance.

## P2: final identity closure omits direct setup/strategy observations

`backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1515` builds direct_bots only from read_linked_bot/read_bot_status plus portfolio bots. Lines1567-1586 compare those observations with inventory parent/child fields. The new actor-parent closure compares inventory child identities, but no corresponding direct read_linked_strategy or read_active_setup node is checked against the selected current inventory parent. `_minimal_read_answer.finalize` depends on this conflict set; an empty set still preserves another completing recovery after ordinary proof refused the source.

Independent full-controller reproduction on this exact pin, using only existing public synthetic fixtures:

- Fixture `backend/fomoofficer-backend/backend/tests/fixtures/cfo_generic_owner_covering_read_context.json` supplies complete original question, contract and trace: current setup17241/strategy12602/Paperbot8283/AAPL/USD, band90-100/current50, hold13:01:32CET and valueEUR8/costEUR10.
- Original question: `Apple is vandaag goedkoper, maar mijn Paper-bot koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen?`
- For each row below deep-copy the trace; flatten call.result.results and mutate EVERY observation of the indicated scope only. Keep inventory, direct bot/status/portfolio, other source fields, clock, contract and owner unchanged.
- Prepared locale nl/proposal_analysisNone/previous_responseNone/uses_previous_responseFalse; draft `Ik kan dit nog niet onderbouwen met betrouwbare gegevens.` Invoke actual `_minimal_read_answer`, owner7/conversationqa-f135-direct-strategy/EuropeAmsterdam. No checked-inner bypass or fabricated renderer return.

| Source mutation | ordinary helper | final conflict set | Full controller |
| --- | --- | --- | --- |
| read_linked_strategy.data.setup_id=999 |None|empty|completed/reasonNone/joined advice |
| read_linked_strategy.data.strategy_id=999 |None|empty|completed/reasonNone/joined advice |
| read_linked_strategy.data.pair=AAPL/EUR |None|empty|completed/reasonNone/joined advice |
| read_linked_strategy.data.market_id=999 |None|empty|completed/reasonNone/joined advice |
| read_active_setup.data.setup_id=999 |None|empty|completed/reasonNone/joined advice |

Representative wrong-strategy-parent output:

> Wacht met bijkopen volgens dit plan: Je opgeslagen AAPL/USD-plan vraagt een benchmarkscore van 90–100. De gelezen score is 50 (laatst beschikbare momentopname), dus onder die band: de scorevoorwaarde is niet vervuld. Eerst de eigen voorwaarden toetsen past bij je opgeslagen voorzichtige risicostijl.
> - Plan: opgeslagen setup ‘Quality AAPL USD Rustig plan’, scoreband 90–100; gekoppelde strategie ‘Quality AAPL USD Rustig plan Strategie’.
> - Botbeslissing: hold op 2026-12-20 13:01:32 CET; opgeslagen reden: Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.
> - Deze Paper-bot staat nu gepauzeerd in handmatige modus.
> - Je huidige positie bij deze Paper-bot is 0,1 AAPL, nu €8,00 waard tegenover €10,00 kostprijs.
> - Dit holdbesluit is een beoordeling, geen uitgevoerde order.
> - Benchmarkscore voor AAPL/USD: 50 volgens de gelezen scorebron; oudste indicatorbron 2026-12-20 12:53:32 CET.
> Volgende controle: toets bij de volgende beoordeling opnieuw of de AAPL/USD-benchmark binnen 90–100 valt, samen met de overige voorwaarden van deze setup.

The current inventory still names parent17241/strategy12602, while its completed direct strategy source declares another parent/ID/instrument. Likewise direct setup999 is not the unique inventory parent17241. The generic completing path ignores these conflicting current observations and still presents a validated joint plan explanation. This is not a request to discard independently known current50 or Paper position facts, nor to declare every missing legacy field a contradiction. Supplied contradictory identity requires an explicit unresolved relationship, not silent joined completion.

Required boundary: include every relevant direct setup/strategy/actor observation in the same typed parent/instrument consistency outcome before any completing renderer can assert the joined current plan. Merely adding more calls to finalize does not help when its source-coherence predicate omits these node kinds. No action/owner/source/time guard relaxation is requested.

## Exact earlier findings closed in the tested scope

The new graph relevance walks shared bot/strategy IDs across inventory parents before asset pruning. Independent repetition of the cross-asset duplicate-actor case now returns clarification_required/current_owner_sources_conflict with child_multiple_parents/direct identity/parent conflicts and no joined wait/fit advice. A genuinely unrelated owner bot stays distinguishable from the same actor declared under another parent.

The exact four b9 direct/portfolio probes now behave as follows:

| Earlier mutation | Current outcome |
| --- | --- |
| Portfolio float botID |child_direct_identity; clarification; noEUR8 claim |
| Portfolio setup999 |child_direct_parent; clarification; separately labelled own bot value may remain, no joined fit advice |
| Linked-bot setup999 |child_direct_parent; clarification; no joined fit advice |
| Linked-bot pairAAPL/EUR |child_direct_instrument; clarification; no joined fit advice |

The exact bot-only extra-asset question `Waarom koopt bot 8283 niet? Lees alleen.` with added actual SOL active-asset/setup/score rows now keeps only current AAPL/USD facts, not SOL/EUR. Same current owner ID/quote observations are used to choose independent instrument facts. An additional `bot ID 8283` spelling probe returned the stronger unavailable/turn_contract_mismatch, not an actual delivered SOL leak; no new content failure is inferred from that bounded probe.

The earlier child metadata/environment and wrong-market controls remain in the independently run owner-inventory module. The exact current_plan_source_resolved exception is bounded to the existing resolver's conflicting_relevant_sources status, byte-equal typed rendering and source/entity/profile/price/amount/currency checks plus safe amount evidence; no arbitrary model answer is authorized by this exception. No independently established new blocker in that exception beyond the source-predicate omission above.

## Explicit Paper account selection

At `finn_v2_responses_read_executor.py` approximately273, only get_personal_coaching_context's read_portfolio selector becomes environmentpaper when the actual whole account question is consumed and explicitly says Paper-portefeuille/portfolio. The user request, not the page, supplies mode authority. Existing user_id/run_id remain unchanged; other read scopes/selectors are not given new action rights.

The new read-executor control supplies a synthetic same-owner Live sibling only for unfiltered portfolio queries and verifies that the explicit Paper request selects Paper, excludes that sibling from account valuation sources, and still performs all seven existing dependent read scopes from the held current owner parent. It was independently run in the full module below. Generic/unconsumed requests retain normal handling rather than forcing every portfolio to Paper. No production mixed-account behavior or persisted runtime success is inferred from this stubbed-read evidence.

## Independent validation

Exact venv `/tmp/cfo-integrated-validation-venv/bin/python`, PYTHONPATH=backend/fomoofficer-backend:

- Seven complete modules: **292 passed,103 warnings,21.10s,exit0**, no skips/fails: owner_inventory_coverage, public_wrong_zone_answers, parent_identity_and_fill_clocks, runtime_parent_regressions, live_partial_context_regressions, account_required_reads, account_held_plan_context.
- Historical-week/public-wrong-zone/parent-fill slice: **96 passed,103 warnings,11.00s,exit0**. Partially overlaps the first slice; not388 unique tests.
- Additional direct in-memory whole-controller probes and corresponding ordinary-helper/conflict-set results above.
- Original authored19-test file checksum remains `073a19a23e0b08fff1a8d8285b64e94add69187cece6b44221aa97a06d9816f9`; no original assertion or rubric changes by QA.

Passing targeted tests and all closed exact b9 counterexamples do not waive the five new complete-controller failures in the same identity family. No tests/product edits were made by QA. Source HEAD/clean worktree verified at review boundaries.

## Evidence separation and limits

The b9 focused12 report remains separately ACCEPTED_LOCAL12/12 with raw11/12CLI1 intact: `/tmp/cfo-six-provider-final-focused-b9ddf89f6-qa.md`, report SHA256 `624215b57e7f78b4adf2a0f6935e74955ce20fd7aceaa6b7caeaf933479977f8`. Its ordinary valid source projections do not contain these contradictory direct strategy/setup observations and do not clear them. The fbb wrong-UTC answer, earlier b9 source failure and previous full84 failures remain unmodified historical evidence.

The subsequently completed f135 focused12 export was independently reviewed separately at `/tmp/cfo-six-provider-final-focused-f13591183-qa.md`: ACCEPTED_LOCAL12/12, raw12/12CLI0 retained. It does not exercise the contradictory source mutations above and does not change this source verdict. No complete new backend/worker release, cursor/persisted-focus attestation, CI/deploy/public identity or official live acceptance is issued here. No provider/DB/protected/production calls, ordinary fixtures, business actions, new agents, artifact/rubric/source/test edits or deployment by QA; only /tmp reporting. Security/Architecture clearances remain their own bounded assessments, not a substitute for these independent QA probes.
