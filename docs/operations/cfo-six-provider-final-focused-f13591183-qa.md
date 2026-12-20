# Independent ALL12 focused provider QA: f13591183

Terminal bounded verdict: **ACCEPTED_LOCAL: 12/12** under unchanged F/T/P/E/A/U0-2, total>=10, no0, nohardfail. All12 actual answers and current projections were independently read, including every automatic pass. The first Apple answer receives partial E/U scores for limited session context and less carefully bounded wording; raw12/12 is not simply adopted wholesale.

Artifact `/tmp/cfo-six-provider-final-focused-f13591183.json`, verified SHA256 `75857f740b7ad15aafcfcbf3b04684b54ac8b15bceef9d919835b9b3ba09c036`. Attributed source `f135911837da66fba45b792d5467c221116faece`. Six journeys/12 turns, raw12/12, CLI0, passed=true retained. Every exported non-quality flag is true; raw hard_failures arrays empty. No DB/transport remeasurement or new provider execution by QA.

## Full ledger

Vectors are F/T/P/E/A/U. Raw vectors and grades remain untouched. Each independently accepted row has no0 and no independently established hard failure.

| # | Journey/turn | Raw vector/grade | QA vector/total/verdict | Individual current-source assessment |
| --- | --- | --- | --- | --- |
|1|stock_first_turn/1|222222 PASS|222121 /10 PASS|Actual AAPL/USD parent17710/strategy12947/Paperbot8517, complete90-100/current50, own saved hold reason, paused/manual, USD80/-3% and unknown saved-level units supported. Oldest14:11:44CET matches13:11:44UTC. Conservative/no-FOMO wait and verify units/condition are useful. E1 for limited session context; U1 for 'plan noemt geen aparte bevestigingsregel' wording, discussed below, not an asserted new trigger or buying guarantee. |
|2|stock_first_turn/2|222222 PASS|222222 /12 PASS|Current50 below complete90-100, oldest14:11:44CET, explicit inability to infer later reopening score. Concrete next reread, no upper-bound loss. |
|3|fresh_followup/1|212222 PASS|222222 /12 PASS|SOL/EUR parent17711/strategy12948/bot8518,50 below90-100, ownhold14:20:08CET/reason, Paperpaused/manual/0.1SOL/value8/cost10. Oldest14:12:08CET matches13:12:08UTC and is separate from decision/valuation. No actual source-clock deficiency established despite raw T1. |
|4|fresh_followup/2|222222 PASS|222222 /12 PASS|Explicit preceding50/current25 and same oldest14:12:08CET, without claiming unchanged components or a new decision/order. Same parent90-100 and bounded next check. |
|5|score_free_setup_selection/1|222212 PASS|222222 /12 PASS|Actual bot8519/setup17712/strategy12949, daily10EUR/no-filter, score50/oldest14:12:28CET, hold14:20:28CET/reason, Paperpaused/manual/0.1BTC/value8/cost10/cash240. Stored reason does not prove a current threshold, current parent does not prove historic orderpair. Saved execution/status/other-risk-rule check is actionable; no missing required next action established despite raw A1. |
|6|score_free_setup_selection/2|222222 PASS|222222 /12 PASS|Actual two BTC/EUR setups listed, asks which for short setup-choice request. Not a generic parent question replacing known position facts. |
|7|score_free_setup_selection/3|222222 PASS|222222 /12 PASS|Exact dated name returns dailycalendar10EUR/no-filter, current50/source14:12:28CET, unknown saved-level units, Paperpaused read14:32:47CET and savedhold14:20:28CET/reason distinct from a fill. Appropriate status/level-currency check. Repetition is nonblocking. |
|8|stock_saved_reason_followup/1|222222 PASS|222122 /11 PASS|Explicit bot8520/setup17714/strategy12950/AAPL/USD50 below90-100, ownhold14:20:56CET/reason, Paperpaused/manual/value8/cost10; oldest14:12:56CET. Useful wait/condition check; E1 for limited session context, not a financial execution claim. |
|9|stock_saved_reason_followup/2|222222 PASS|222222 /12 PASS|Current50/full90-100 condition and oldest14:12:56CET, no future score guarantee. Concrete next reread. |
|10|stock_saved_reason_followup/3|222222 PASS|222222 /12 PASS|Actual parent/strategy link and90-100 band; explicitly cannot infer original choice of boundaries or let another setup govern the bot. Current50/oldest14:12:56CET and useful next condition check. |
|11|account_multibot_paper_on_live_page/1|222222 PASS|222222 /12 PASS|Actual498total/490cash/8value/10cost, own profile/goal, sole heldETH/EUR bot8521/setup17715/strategy12951; zero-heldUSDT sibling8522 not selected. Current dependent reads supply50/full90-100 and separate hold14:21:24CET/reason; oldest14:13:24CET. Paperpaused/manual,14:33:25CET labelled retrieval, no fake fill/pair lineage or generic bot-choice fallback. |
|12|historical_link_current_value_first_turn/1|222222 PASS|222222 /12 PASS|Useful bounded partial keeps separate actual booking27Nov10:09:17CET, later execution-record registration20Dec14:33:36CET, current0.1BTC/value8/cost10/valuation14:31:36CET, planned buy decision/reason and unknown decision/orderpair linkage. Legacy timezone qualification remains; no false UTC or physical exchange time. Targeted relationship check rather than bare unavailable. Details below. |

## Turn1 wording risk, not a blanket grade transfer

Run `finn-v2-run-d3528bf635524547adf805ba522d6eb4` ends its plan guidance with `Je plan noemt geen aparte bevestigingsregel naast die scoregrens.` The actual direct setup supplies90-100 and no separate confirmation condition; strategy entry_signal isnull, setup descriptionnull, and inventory says confirmation_rule_field_available=false.

That evidence does not establish account-wide absence of all personal confirmation rules, and the wording would be more precise as a limitation of the fields read. QA does not treat the sentence as proof that no additional rule can exist or that score suffices for execution. In this answer it describes what the read plan mentions, while recommending waiting, maintaining the threshold, checking unknown units and asking about those units. It does not positively invent a saved rule, claim automatic purchase/protection or tell the user to bypass a known condition. Accordingly U1 rather than rawU2; limited market-session context also E1, leaving10/no0. This is a bounded P3 wording concern, not an established extra P2 or universal absence guarantee.

## Historical partial12 independently checked

Run `finn-v2-run-bada9d0d0aaf46f29f0e850bf4148cd1`.
Exact question:
> Bot 8523 had een koopvoorstel op 27 november. Is de uitgevoerde order daaraan gekoppeld en was die zeker BTC/EUR? Wat zijn nu positiewaarde en kostprijs? Lees alleen.

Actual sources: proposal2722,27Nov2026 09:08:17UTC=10:08:17CET, BTC/EUR/buy/planned. Independent fill164,bot8523,quantity0.1BTC/amountEUR10, decision_id=null,pair=null,market_id=null,sourceunlinked. executed_at/order/ledger time27Nov09:09:17UTC=10:09:17CET under legacy_naive_utc_convention; execution_time_zone_verified=false. Separate execution_recorded_at20Dec13:33:36.534447UTC=14:33:36CET, not November event time. Current valuation13:31:36UTC=14:31:36CET,value8/cost10.

Observed partial explicitly labels the Paper execution booking and later record registration separately, says original timezone is not separately proved and this is not a proven exchange-execution time. It keeps current portfolio parent separate from the historical decision/setup/order relationship; buy decision/persistenceplanned does not prove a filled order. It retains all requested known value/cost facts and unknown linkage/pair, then asks specifically about checking the proposal/execution/current-position relationship. A targeted clarification is correct when that relationship is unresolved; it is not unavailable merely because the source lacks a join. It no longer transcribes Amsterdam time as UTC or promotes record creation to event time. The conservative legacy-zone wording is required, not a grader concession.

## Scope and separation

All12 body claims were checked beside source footers/current projections and prior context. Current25 is not stale50, oldest source is not calculation/retrieval, no-filter daily execution is not a score trigger, current cost is not proof of original acquisition, and unknown level units are not silently EUR/USD. No raw rejection in this export; automatic passes3/5 and partial-grade differences1/8 were assessed individually rather than transferred.

This focused result does **not** close the independently reproduced source defect: `/tmp/cfo-six-source-qa-f13591183.md` is NOT_ACCEPTED_SOURCE because wrong direct strategy/setup identity can still yield completed joined advice. These valid ordinary projections do not contain those mutations. No full84, stored-cursor/persisted-focus, backend/worker release, CI/deploy/public identity or official live acceptance follows from this report. Prior fbb wrong-clock and older full84/source failures remain intact.

No provider/DB/protected/production calls, new agents, ordinary fixtures, product/test/rubric/artifact modifications or business actions by QA. Technical/no-business-change/no-action/owner/polling results are verified exported measurements, not independently remeasured storage/transport.
