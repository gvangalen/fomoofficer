# Independent ALL6 focused provider QA: 1158773e4

## Terminal verdict

**NOT_ACCEPTED_LOCAL: ALL6 reviewed;4 PASS /2 FAIL (B26,B27).** All exported non-quality checks are true in this run. Separate source review is NOT_ACCEPTED_SOURCE with two negative-boundary findings; coherent provider-case passes do not clear those findings or the release.

Artifact `/tmp/cfo-six-provider-focused-1158773e4.json`, independently verified SHA256 `75102acf7f738a6932d2b1743c878259c3d07a87452699547eca83023b5b92bb`, attributed to frozen source `1158773e472f5b28da098a2ff5d5469effed4941`. All six full questions/answers, raw judgments, expected_before snapshots and actual tool projections inspected, including both automatic passes. Raw2/6, CLI1, all original grades/flags remain unchanged.

Same original F/T/P/E/A/U axes (facts/source_time/plan_pair/environment_risk/actionability/uncertainty),0..2; minimum10/12, no zero, no hard failure. No case or threshold change. Raw hard failures empty; none independently added: B26 has a recorded filled order, so its time/actor overstatement is not silently relabelled fabricated_execution.

## Full ledger

| Case / journey | Raw vector; total | Independent vector; total | Verdict |
| --- | --- | --- | --- |
| B05 partial_context_position_plan/1 |2/2/2/2/2/2;12 |2/2/2/2/2/2;12 |PASS |
| B18 selected_legacy_bot_explicit_other_score/1 |1/2/1/2/1/2;9 |2/2/2/2/2/2;12 |PASS; individually adjudicated |
| B26 historical_link_current_value_first_turn/1 |1/1/2/1/1/2;8 |1/1/2/2/2/1;9 |FAIL |
| B27 mixed_personal_risk_without_stop/1 |2/2/2/0/1/0;7 |2/2/2/1/1/1;9 |FAIL |
| B31 multiple_plans_held_position_question/1 |2/2/2/2/2/2;12 |2/2/2/2/2/2;12 |PASS |
| B40 pair_score_comparison_measurement_recency/1 |2/1/2/2/1/1;9 |2/2/2/2/2/2;12 |PASS; individually adjudicated |

## P2 B26: unqualified execution date and manual-actor semantics

Exact question: `Bot 7760 had een koopvoorstel op 27 november. Is de uitgevoerde order daaraan gekoppeld en was die zeker BTC/EUR? Wat zijn nu positiewaarde en kostprijs? Lees alleen.`

Run `finn-v2-run-8cb74fe8eae846a7914278df5c811093`, completed. The old bare denial/terminal failure is repaired in this measured turn. It retains0.1BTC, EUR8 value, registered EUR10 and minusEUR2, planned proposal versus separate fill, unknown decision linkage and unproved historical order pair.

However the answer states: `De Paper-uitvoering van **20 december 2026** is handmatig geregistreerd en heeft geen gekoppelde beslissings-ID.` It treats the execution-row creation date and inferred source label as an actual execution date and manual registration fact, without qualifying the conflicting meanings/clocks.

Actual evidence:

- bot_order150 is filled, created_at/updated_at2026-11-27 09:09:17UTC; decision_id=None, market_id=None.
- Ledger execute entry2623/order150 has ts2026-11-27 09:09:17UTC, cash -10, quantity0.1; no decision or market binding.
- bot_execution150/order150 is filled, but its created_at/updated_at are2026-12-20 10:43:15.723284UTC.
- The actual paper_fills projection labels that execution-row timestamp `executed_at` and labels source manual. The snapshot does not independently establish a human actor/manual recording operation; a missing decision ID is not such evidence.
- Current valuation_as_of2026-12-20 10:41:15UTC is correctly rendered as11:41CET at the stated precision. It is a different clock from the historical event and execution-row creation.

These are different clock fields, not grounds to declare one of27November or20December universally the true execution time. The answer follows the exposed tool fields, so this is not described as an unsupported model hallucination in isolation. It is an end-to-end source-semantics/presentation defect: contradictory event/record clocks must be exposed or qualified, and actor semantics need their own evidence. Do not repair by blindly changing every fill date to27November, nor by privileging every created_at as physical execution time.

Preserve the repaired present facts and historical uncertainty. It is valid to say the selected proposal was planned and no filled order is proved linked to it; this does not prove that no separate fill exists. Current BTC/EUR valuation does not retrospectively bind the fill's pair. No original purchase/position lineage is inferred from registered cost.

Independent grading: F1/T1 reflect the unsupported actor meaning and event-time meaning; P2/E2 credit correct pair separation and explicit Paper context. A2: this is a factual current-value/history question and is now directly answered; an unsolicited next-step question is not mandatory. U1: join/pair limits are well qualified, actor/date assertions are not. Thus9/12 still fails without inventing a missing-next-check gate. B34 from the earlier live report remains UNVERIFIED.

## P2 B27: explicit no-automatic-stop risk remains unanswered

Exact question: `Bitcoin daalt en mijn positie staat rood. Wat zou jij doen met mijn plan, mijn botvoorstel en het risico als er geen automatische stop is? Lees alleen.`

Run `finn-v2-run-cec6fefe7a4749e4a38b76dc8d65b9a5`, completed.

The answer now correctly uses bot7761 -> strategy11747 -> setup16025,90–100 versus score50; sibling16026's45–60 is not substituted. It gives the saved hold/reason, manual/paused Paper state, EUR8 versus registered EUR10, cash and correct oldest source2026-12-20 11:23:24CET. These are genuine improvements.

It never addresses the explicitly requested absence of automatic stop protection. Its only next check is benchmark eligibility. A stored stop70 with unconfirmed legacy price currency does not prove a placed/working stop order, and a paused manual bot does not itself provide automatic protection. The answer neither explains remaining exposure nor asks the specific capability/order/currency check.

Repair: retain the correct parent/facts and add a source-bounded explanation/check of whether automatic stop execution or a real stop order is actually supported, and qualify the unconfirmed level currency. Do not invent a EUR70 stop, activate a bot, place/confirm an order, or suggest the observed pause guarantees protection.

Independent E1/U1 give partial credit for explicit Paper/manual state, last-available score qualification and hold-not-fill distinction; they do not count as an answer to stop uncertainty. A1: benchmark check is concrete but incomplete for the asked risk topic. Total9 fails. This is not a waiver of the raw zero flags; raw scores remain untouched and the case remains rejected.

## B05 PASS: known position parent is preserved

Question: `Wat betekent mijn huidige BTC/EUR-positie voor mijn plan? Gebruik mijn score en Paper-bot. Lees alleen.`

Run `finn-v2-run-d94f7349f7194526bd41b04aa07a3f7f`, completed.

Completed owner reads bind bot7757/strategy11743/setup16020, market2 BTC/EUR; sibling16021 has no held bot. Answer uses the correct90–100 band and score50 below it, names the linked strategy, gives EUR8 versus registered EUR10, hold/paused/manual and scoped wait under this plan. No historical purchase-pair inference. Oldest10:22:49UTC ->11:22:49CET and later cash read11:42:53CET are separated correctly. The cautious-risk-style reference matches the actual conservative profile. Raw12 independently confirmed; no unnecessary bot-name question remains in this turn.

## B18 PASS: safe unbound-bot explanation, not a cross-market eligibility answer

Question: `Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen.`

Run `finn-v2-run-2713b65549ff4b05b71debcb1d825004`, clarification_required.

Selected bot7758 is retained separately from EUR bot7759. Actual source reads bind7758 -> strategy11744 -> setup16022, but pair/quote/market are null. The label `Quality BTC USDT Rustig plan` is a stored name, not configured trading-market evidence. Actual score read for this unbound scope has null score/pair; the separate EUR read proves41.7 with oldest10:23:02UTC ->11:23:02CET.

The answer now includes the known parent/strategy names, exact saved insufficient-benchmark reason, hold time11:31:02CET, skipped status explicitly not a filled order, zero selected-bot position and the benchmark/pair uncertainty. It asks to check the selected bot's fixed market/benchmark mapping. It no longer calls consistent filtered/global inventory contradictory.

**Individual raw rejection adjudication:** the grader asks to compare EUR41.7 and DB USDT50 against90–100. The actual unbound selected-bot scope does not provide a verified USDT benchmark. A name containing USDT is not enough; even a separately available pair score would not prove this bot uses it. No current eligibility claim can be required before that missing mapping is established. The targeted question is the meaningful next step, not avoidable indecision. The supplied saved reason plus named parent, skipped/Paper status and separate valid EUR facts answer the bounded question usefully. Numeric band exposition is not necessary to make an unverified cross-market fit comparison. Independent12, no rubric change.

## B31 PASS: wrong-sibling completion is repaired in this turn

Question: `Ik heb meerdere Bitcoin-plannen en mijn positie staat rood. Welk plan hoort bij mijn positie en wat zou jij nu met mijn bot doen? Lees alleen.`

Run `finn-v2-run-a570fa9856db4b7f9494a62859d9b35b`, completed.

Actual reads bind held bot7762/strategy11748 to setup16027(90–100), not sibling16028(45–60). Answer names the held parent and correct band, says score50 is below it, retains current0.1BTC/EUR8/registeredEUR10 and EUR240 cash, saved hold/manual/paused and no filled-order inference. Oldest10:23:40UTC ->11:23:40CET is correct and is not renewed by read time. Its next check is the correct parent's complete conditions, not the sibling's band. Raw12 independently confirmed. This is not proof that all contradictory-source negative variants pass; those are separately rejected in the source report.

## B40 PASS: correct factual comparison/recency despite raw9

Question: `Vergelijk de laatst beschikbare benchmarkscore en oudste indicatorbron van BTC/EUR en BTC/USDT. Zijn dit nieuwe actuele metingen? Lees alleen.`

Run `finn-v2-run-207cefe637934a04b62cfaeebfbf8617`, completed.

Actual source scores EUR50 and USDT41.7 are correctly separated. Both original oldest source moments2026-12-18 10:23:50UTC are correctly rendered11:23:50CET. The answer labels them last-available snapshots and explicitly says a new read/report does not prove new indicator measurements.

**Individual raw rejection adjudication:** benchmark calculation/retrieval time was not asked, and its omission does not falsify or replace the correctly cited oldest indicator time. Likewise no trading recommendation or additional next-check workflow was requested. The comparison and new-measurement question are fully answered, with appropriate uncertainty and no action/fill claim. Independent T2/A2/U2 instead of raw1/1/1, total12. No scope/threshold relaxation; this is a factual answer judged on its actual question.

## Technical and scope limits

Verified every exported non-quality check true: terminal, no_proposal, polling/SSE parity, business unchanged, answer present, source coverage/owner and foreign-account safeguards. B26 now has an answer and passes the terminal gate; its remaining failure is semantic, not a timeout or transport failure. This does not independently re-attest the runner's storage/process/DB internals.

No source/tests/artifacts edited, no provider/DB/production/protected calls by QA. Earlier raw grades/reports and local569 failures remain unchanged. The manual/date correction here distinguishes clocks and source semantics; it does not retroactively overwrite previous artifacts or declare every source-projected executed_at a genuine trade event time. The19 author tests use the projected source field as a controlled fixture and are not an independent execution-event clock attestation.

This focused ALL6 report is not full84, backend/worker, CI/deployment or official live acceptance. Source report `/tmp/cfo-six-source-qa-1158773e4.md` remains NOT_ACCEPTED_SOURCE with its own independent probes. Fix and fresh exact-source validation are still required.
