# Independent source QA - 1ea2aff86

**NOT_ACCEPTED_SOURCE / NOT CLEARED: one residual P2 subject-selection blocker.** The original rejected-valuation P2 and the two exact earlier named-bot wordings are repaired in the measured probes. Those repairs do not close the whole unknown-name boundary.

Exact clean reviewed source: `1ea2aff86fb3db758645a94e47a609af30344217`, `/Users/gvangalen/.codex/worktrees/cfo-known-context-valuation/fomoofficer`. Increment reviewed from retained de288 findings, in the context of the complete six-case corrective batch. QA made no product or test edits.

## P2: Unrecognized Name Syntax Still Inherits The Open Bot

Locations: `backend/services/finn_v2_responses_front_door.py:2155` (`_has_explicit_bot_name`), `:2097` (workspace selector), `:2163` (open-bot reference), and `backend/services/finn_v2_run_service.py:2126` (selected reference override).

The new helper recognizes only particular name-introduction tokens or an immediately quoted name. The broad `mijn ... bot` page-reference predicate still accepts a complete request containing an explicit name in other ordinary forms. Because both the page selector and answer wrapper use the same incomplete negative test, the unrecognized supplied subject is replaced with owner-verified page129.

Independently reproduced through the REAL FrontDoor -> minimal controller using the public owner-scoped fixture, selector-bound129 reads and storage no-op. No invented workspace marker or production selector was inserted.

Exact first question:

> Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Ik bedoel mijn bot OnbekendeRobot.

Exact second question:

> Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Ik bedoel mijn bot met naam OnbekendeRobot.

Both return `clarification_required / workspace_bot_pair_unverified`, with this complete visible text:

> Ik kan deze afzonderlijke bronfeiten wel bevestigen:
> Opgeslagen BTC/EUR-setup: ‘Eigen plan’.
> Laatst gelezen score voor BTC/EUR: 41.7/100; oudste indicatorbron 2026-12-17 01:00:00 CET.
> Paper bot 129: laatste opgeslagen besluit ‘hold’ zonder bevestigd handelspaar van 2026-12-18 14:12:22 CET.
> De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
> Het genoemde scorepaar bewijst niet welk handelspaar bot 129 gebruikt. Wil je eerst de vaste markt en de benchmarkkoppeling van bot 129 laten controleren?

The clarification concerns129, not the explicitly named unknown bot. Status clarification_required and a generic relationship caveat cannot authorize that substitution. Expected: independent score facts may remain, but the supplied bot subject must be resolved or clarified; page identity must not silently prove the supplied name. Prefer affirmative proof that the entire bot reference is unqualified/current or matches the resolved owner object, not absence of another small list of name-introduction phrases. This is a bounded demonstrated failure, not a universal language/parser claim.

Reproduction without file changes: import the final test module as `t`, temporarily set its `B18` to the exact question, wrap only its imported `_minimal_read_answer` reference with a recording spy that calls the real original unchanged, and invoke `t.test_b18_selected_unbound_bot_and_explicit_pair_are_not_silently_a_different_bot(mp, 'supported')` inside `pytest.MonkeyPatch.context()`. The fixture's real workspace owner-resolution precondition and source-shaped read callback still run. The two results above were captured after the controller, not inferred from a pure classifier.

## Retested Earlier Findings

- Exact prior `Ik bedoel mijn bot genaamd OnbekendeRobot.`: PASS. No workspace supplement/129 decision is substituted. Delivered partial retains independent EUR41.7/oldest and asks `Welke opgeslagen bot bedoel je met de opgegeven naam? Ik gebruik daarvoor niet automatisch de bot van de geopende pagina.`
- Exact prior `Ik bedoel mijn bot ‘OnbekendeRobot’.`: same PASS, normal clarification reason rather than workspace-bot identity override.
- Original per-bot valuation mutations `valuation_available=False` with status unavailable/partial/stale while account flag remains True: PASS. Output now says `positiewaarde niet geverifieerd; geregistreerde kostprijs €10,00`, preserves no-original-purchase/order-link caveat, emits neither8EUR nor a valuation timestamp. The aggregate helper also refuses a rejected child flag. Correct supported valuation retains8/cost10/source moment with the explicit Paper-waardering label.
- Missing/partial selected read propagation, the once-per-turn supplement, selector/status trace metadata, foreign owner, explicit other asset, no-action calls and original recovery status/assertions are covered by the final19+17 tests. No incomplete coverage is presented as completed. Visible recovery text equals clarification.question on the tested paths.
- Cache scope is local to one FrontDoor invocation; the new cache does not introduce another owner, session, action or execution permission. Source reads and downstream guards remain present. Actual provider/worker persistence, cursor non-reuse and cross-conversation behavior were not executed here.

## Bounded Diagnostic

A separate probe made BOTH account valuation_available=False/statuspartial and selected bot valuation_available=False/statusmissing_price while retaining its registered invested_eur10. Current helper omits the named cost line because its outer condition still requires all account valuation flags True. It preserves quantity/score and asks a relationship question. This is a conservative usability limit in the available-cost/unknown-value case, not a renewed false8EUR certification. The synthetic probe did not attest an actual producer snapshot with this complete shape; it is recorded for source-contract/runtime followup, not declared a second confirmed blocker or a demand to weaken aggregate availability checks.

## Independent Validation

Exact-source five-module suite: **192 passed, 104 warnings in12.90s, exit0**, no skips/failures:

- test_cfo_live_partial_context_regressions.py
- test_cfo_partial_context_boundaries.py
- test_cfo_account_and_score_read_scope.py
- test_finn_plan_design_context.py
- test_finn_v2_source_moment_partial.py

Log: `/tmp/cfo-six-source-qa-1ea2-focused.log`, SHA256 `d0070a9ba77b0f7ca575996410153b3ab8b8e56e3d195d35582cb97cbcafeb2a`.

The suite does not include the two residual name variants above; 192green is not source clearance. The B40 recency/pair source controls, personal-versus-pure-capability boundary, independent-known-facts preservation and historical purchase uncertainty remain green in this slice. No source freshness, historical link or original purchase is forced to make a case pass.

Final regression file on1ea2: **19 cases**, checksum `d0e36d3cc7e3c05177a74cee07f340c60e7fc95ac268b3eec6444eec9329d7de`. It extends the earlier16-case file; its19-case count must not be retroactively assigned to the original2157 baseline. That original strengthened16-case checksum `2bd442c447b8659d94f21d2d180fad094b90ed4513535d5322f0bea358acc875` retains its independent7red/9green baseline from the previous report. New named/missing-read controls are separate later-source tests. Original de288 source NOT_ACCEPTED remains unchanged.

## Scope And Handoff

Source remained clean/pinned while reviewed. Only this `/tmp` report was written. All additional probes used existing public synthetic fixtures, FakeResponses, owner-resolution stubs and no-op checkpoints. No real provider, database, protected workflow, production request, broker action, deployment or new agent was used. B34 remains UNVERIFIED, not fabricated by assumption. Matrix/rubric/gates were not changed by QA.

Close the remaining named-subject boundary with retained positive and negative full-controller controls, then request review of a new exact freeze. Full backend, provider84, canonical worker, deployment identity and later official live QA remain distinct pending gates; this report cannot replace them.
