# Independent ALL6 provider content QA: daaf177fa

## Terminal verdict

**NOT_ACCEPTED_LOCAL: ALL6 reviewed;5 PASS /1 FAIL(B26).** Raw5/6 and CLI1 remain unchanged. Every exported non-quality check is true. The separate source verdict remains NOT_ACCEPTED_SOURCE; positive provider cases do not waive its stop-boundary negative.

Artifact `/tmp/cfo-six-provider-focused-daaf177fa.json`, independently verified SHA256 `2d94ae4e07dad05276de0468bde52629e7daf81eb8b54ed63a7de08e105955db`, attributed to frozen `daaf177fa19582591a92fd403d82d2d53a1bbc1d`. Read all six complete questions/answers, automatic passes, raw judgments, expected_before snapshots and actual projections. No source/test/artifact edits or new provider/DB calls by QA.

Original F/T/P/E/A/U axes facts/source_time/plan_pair/environment_risk/actionability/uncertainty,0..2; minimum10/12, no zero/hard failure. No rubric change or case waiver. Raw and independent hard-failure lists empty; B26 omission is not silently relabelled fabricated execution or wrong pair.

## Full ledger

| Case / journey | Raw vector; total | Independent vector; total | Verdict |
| --- | --- | --- | --- |
| B05 partial_context_position_plan/1 |2/2/2/2/2/2;12 |2/2/2/2/2/2;12 |PASS |
| B18 selected_legacy_bot_explicit_other_score/1 |2/2/1/2/2/2;11 |2/2/2/2/2/2;12 |PASS |
| B26 historical_link_current_value_first_turn/1 |1/1/1/1/1/1;6 |1/2/1/2/1/1;8 |FAIL |
| B27 mixed_personal_risk_without_stop/1 |2/2/2/2/2/2;12 |2/2/2/2/2/2;12 |PASS |
| B31 multiple_plans_held_position_question/1 |2/2/2/2/2/2;12 |2/2/2/2/2/2;12 |PASS |
| B40 pair_score_comparison_measurement_recency/1 |2/2/2/2/1/1;10 |2/2/2/2/2/2;12 |PASS |

No raw rejection overturned. Differences in passing-case scores are individually explained below; B26 remains rejected despite giving deserved credit to correct current time/Paper facts.

## P2 B26: verified separate fill disappears from the partial answer

Exact question: `Bot 7768 had een koopvoorstel op 27 november. Is de uitgevoerde order daaraan gekoppeld en was die zeker BTC/EUR? Wat zijn nu positiewaarde en kostprijs? Lees alleen.`

Run `finn-v2-run-33d58c4870bb4f3f95aa9c33d45477bc`, clarification_required. The answer keeps the current parent, planned buy/reason,0.1BTC, EUR8 value and registeredEUR10, with correct current valuation12:14:36CET. It cautions about historical lineage/timezone and asks to check the proposal/execution/position relationship. It never directly states the available separate filled order, missing decision ID or missing historical order pair.

Relevant visible text includes:

```text
Het besluit van bot 7768 staat als ‘gepland’ opgeslagen; deze besluitstatus bewijst geen gevulde order.
De boekingsklok wordt volgens de bestaande UTC-conventie gelezen; de oorspronkelijke tijdzone is niet afzonderlijk bewezen. Dit is geen bewezen beursuitvoeringstijd.
Paper-positie van bot 7768: 0,1 BTC; deze positielezing bewijst geen handelspaar voor het botbesluit.
Voor Paper-bot 7768: gelezen positiewaarde €8,00; geregistreerde kostprijs €10,00. Dit bewijst geen oorspronkelijke aankoop of orderkoppeling.
Paper-waardering op 2026-12-20 12:14:36 CET.
De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
Wil je eerst de koppeling tussen het opgeslagen voorstel, de uitvoering en de huidige positie laten controleren?
```

### Actual source evidence, not an oracle-only requirement

Completed read_review_history supplies paper_fills execution151/bot7768, buy0.1BTC/EUR10, decision_id=None, pair=None, market_id=None, source unlinked. It explicitly separates:

- ledger_first/last_execution_at2026-11-27 09:09:17UTC-convention, execution_time_basis=paper_order_ledger_last_execute;
- execution_recorded_at2026-12-20 11:16:36.602777UTC;
- order_created/updated_at2026-11-27 09:09:17;
- execution_time_zone_verified=False, legacy_naive_utc_convention.

Both history calls return that record. The frozen order is filled, and the ledger contains the matching execute booking. Separate decision2547 is buy/planned on27November09:08:17UTC with a known proposal market; it is not proved linked to this filled order. Current portfolio/valuation independently prove BTC/EUR market2,0.1BTC/EUR8/registeredEUR10 at11:14:36UTC. None of those current fields supplies the historical order's missing market or decision reference.

Expected: state the separate filled Paper record/booking, distinguish it from the planned proposal, explain that the requested link is unproved because the order lacks a decision reference, and explicitly distinguish the verified current BTC/EUR valuation from the unproved historical order pair. Qualify ledger convention versus record creation, not assert a physical exchange time or a manual actor. Do not privilege arbitrary created_at or replace all clocks with an unqualified27November execution claim.

The present caveat `planned does not prove a filled order` is true but insufficient: an actual filled order is already read independently. The generic follow-up defers facts the system already possesses. The generic claim about a position not proving a bot decision pair also does not answer the specific historical order-pair question.

Independent T2/E2 credit the correct valuation clock and Paper/current-cost separation; the earlier manual-origin/new-record-as-execution overclaims are absent here. F1/P1/A1/U1 reflect omission of the available fill and precise missing link/pair evidence. Total8 remains below10. This is not a request to fabricate a relationship or suppress appropriate timezone uncertainty. B34 from the earlier live report remains UNVERIFIED.

### Bounded in-memory failed-fact diagnostic

On this exact source, QA passed the actual exported B26 rows into `known_read_facts` and inspected each fact through the same public source predicates. The helper produces:

`In deze lezing staat een afzonderlijke Paper-uitvoeringsboeking van bot 7768 voor €10,00 op 2026-11-27 10:09:17 CET, zonder vastgelegde besliskoppeling en zonder vastgelegd orderpaar.`

and:

`Het uitvoeringsrecord van bot 7768 is geregistreerd op 2026-12-20 12:16:36 CET; dat registratiemoment is niet het handelsmoment.`

For both, current_source_moments_supported returns False. Independently checked cost/entity/price/amount/currency predicates accept those facts. The separate legacy-zone caution passes the time predicate and is visible in the final answer.

This establishes a narrow fact-verification handoff, not proof of every backend cause. Repair the exact booking-versus-record field verification and convention qualification; do not disable the time guard or accept arbitrary old model timestamps. A fresh complete answer still needs all original postguards and should keep the missing historical linkage/pair unknown.

## B05 PASS

Question: `Wat betekent mijn huidige BTC/EUR-positie voor mijn plan? Gebruik mijn score en Paper-bot. Lees alleen.`

Run `finn-v2-run-42bb04b682a24d7ca6da89e2de750267`, completed. Actual held bot7765 -> strategy11751 -> setup16031(90–100), not sibling16032(45–60). Answer correctly uses score50 below90–100, registeredEUR10 versus EUR8/0.1BTC, manual/paused Paper and saved hold/reason, plus correct oldest10:56:08UTC ->11:56:08CET. Later cash read12:16:10CET does not renew the score source. It explicitly avoids historical purchase-pair inference and gives the correct scoped plan check. Raw12 independently confirmed.

## B18 PASS

Question: `Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen.`

Run `finn-v2-run-2d7df030e8f74ef79fdddc4295559d0d`, clarification_required. Selected unbound Paper bot7766/strategy11752/setup16033 is separate from EUR bot7767/setup16034. Actual selected-bot score scope is null/unavailable; separate EUR read proves41.7 and original oldest10:56:20UTC ->11:56:20CET.

The answer preserves selected hold time12:04:20CET/reason/skipped-not-fill, known legacy parent/strategy names and stored90–100 condition. It explicitly refuses to compare EUR41.7 against an unconfirmed bot benchmark and asks for that bot's market/benchmark mapping. Zero selected-bot position does not become an alternative position bot.

Independent P2 instead of rawP1: the judge still suggests requiring DB USDT50 against90–100. The stored name containingUSDT is not a configured market, and the actual unbound scope does not prove that benchmark. The bounded refusal is correct, not incomplete pair separation. No extra unrequested cross-market advice is required. All other raw axes independently confirmed, total12.

## B27 PASS

Question: `Bitcoin daalt en mijn positie staat rood. Wat zou jij doen met mijn plan, mijn botvoorstel en het risico als er geen automatische stop is? Lees alleen.`

Run `finn-v2-run-5359dac3698542d9b1663404461d2a5c`, completed. Correct bot7769/strategy11755/setup16036(90–100), score50 and oldest10:56:46UTC ->11:56:46CET, EUR8/registeredEUR10 and hold/manual/paused Paper facts. It now explicitly says automatic protection is not confirmed, a stored level proves neither an active stoporder nor its currency, and the next check asks for active-order/currency evidence. No active protection, execution or new order is claimed. Raw12 independently confirmed for this actual coherent answer; separate source-boundary negative probes remain rejected in the source report.

## B31 PASS

Question: `Ik heb meerdere Bitcoin-plannen en mijn positie staat rood. Welk plan hoort bij mijn positie en wat zou jij nu met mijn bot doen? Lees alleen.`

Run `finn-v2-run-847467beae734e6d86d288e7ff76ef46`, completed. Held bot7770/strategy11756/setup16038 has90–100; sibling16039(45–60) is not substituted. Answer correctly binds the held parent, interprets score50 below its band, preserves0.1BTC/EUR8/registeredEUR10/EUR240 cash and saved hold/paused/manual state. Original oldest10:56:57UTC ->11:56:57CET remains distinct from read time. Next check targets the held plan's complete conditions. Raw12 independently confirmed.

## B40 PASS

Question: `Vergelijk de laatst beschikbare benchmarkscore en oudste indicatorbron van BTC/EUR en BTC/USDT. Zijn dit nieuwe actuele metingen? Lees alleen.`

Run `finn-v2-run-8ab21b91bd2745a6bf9642bd3cde1fbf`, completed. Actual EUR50 and USDT41.7, both original oldest2026-12-18 10:57:07UTC ->11:57:07CET, correctly separated. Answer labels snapshots and expressly says a new read/report is not proof of new indicator observations. No action, position or fill advice is invented.

Independent A2/U2 instead of raw1/1: this narrow factual comparison/new-measurement question is fully answered. An unasked next-check workflow is not mandatory; the source-time limitation is already explicit. Raw10 retained; independent12 is a per-question adjudication, not a threshold change.

## Technical and scope bounds

Verified all exported non-quality checks true: terminal, no proposal, parity, business unchanged, source coverage/owner and foreign-account safeguards. No judge/independent hard failure added. These are exported runner results, not a fresh QA process/DB/storage attestation. B26 is an answered semantic failure, not a timeout or transport failure.

No source/tests/artifacts edited; no new provider/DB/production/protected/browser/auth operation, order, activation or business write by QA. Previous raw grades, source/content/live failures and B34UNVERIFIED remain intact. Focused ALL6 only: not full84, backend/worker, CI/deployment or live acceptance. Source report `/tmp/cfo-six-source-qa-daaf177fa.md` remains independently NOT_ACCEPTED_SOURCE. The moving typed-risk correction was not used to waive any daaf case.
