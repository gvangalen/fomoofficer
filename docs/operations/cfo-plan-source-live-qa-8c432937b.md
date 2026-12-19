# Independent live QA: plan source and saved reason

## Verdict And Scope

**NOT_ACCEPTED for the full supported live coaching scope.** The original selected-EUR-plan unavailable and AAPL saved-reason defects are repaired in the measured flows. The new first-turn USDT score/source-context mismatch below prevents broad acceptance. Later correct responses do not compensate for an incorrect first turn.

Release tested:8c432937b17f4c276c2f0936cefac4e751fbd044. Browser portion complete:30 chat turns, the preceding29-turn supported regression set plus the natural multiple-Bitcoin-plan question. No cases stopped after a content failure. Rubric unchanged: six0-2 axes, minimum10/12, nozero/nohardfailure. The P2 exact-pair failure is not averaged away by successful cases. Partial responses with useful verified facts/directed questions are distinguished from complete personalized advice.

Independent preflight2026-12-18T23:04:43Z: gitmain, backend healthHTTP200/statusok and frontend build-infoHTTP200 all exactSHA; buildtime23:01:19Z. Latest mainCI50405348924 and AutoDeploy50406599002 successful, no newer pending main deploy in inspected action list. Canonical active goal and status read from the evidence worktree; docs-only branch identity not substituted for productionSHA. Browser profile remained authenticated. The browser ID changed after the app update; QA rediscovered it and opened its own tab without credentials/cookie export.

Browser observations are19December2026 approximately00:05-00:12 CET. Current source values/dates were used, not the previous Friday oracle. Existing Paper test data only; no new fixture/data seeded. No trade/bot/profile/settings/confirmation actions taken.

## P2: Mixed Score Source In First USDT Answer

Page:`https://fomoofficer.com/asset?symbol=BTC&variant=v3&tab=market&quote=EUR`.
New chat, exact first question:
`Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.`

Full visible answer:

> Ik heb de bronnen voor BTC afzonderlijk gecontroleerd: - Plan: opgeslagen setup ‘QA BTC Smart DCA 28nov 36a6ca2’, scoreband 0–100; gekoppelde strategie ‘QA BTC Smart DCA 28nov 36a6ca2 Strategy’. - Benchmarkscore: 36,7 volgens de gelezen scorebron; oudste indicatorbron 2026-12-18 00:59:59 CET. - Botbeslissing: geen eenduidig opgeslagen besluit uitgelezen. - BTC score 61–75 | Paper auto €100 botkas (Paper): €9559,97, uitgelezen op 2026-12-19 00:07:02 CET. - BTC score 61–75 | Paper auto €100 positie (Paper): 0 BTC open. - QA BTC/EUR 27 nov | handmatig Paper €10 botkas (Paper): €0,10, uitgelezen op 2026-12-19 00:07:02 CET. - QA BTC/EUR 27 nov | handmatig Paper €10 positie (Paper): 0,00017557 BTC open. - Paper-portefeuille: kas €9995,61, uitgelezen op 2026-12-19 00:07:02 CET. Deze bronnen hebben eigen tijdstippen. Controleer een verse score, koers en botreden voordat je handelt of instellingen wijzigt.

The saved plan is USDT, header says `In vraag: BTC/USDT`, while page/chat asset selection isEUR. The benchmark36.7/oldest18Dec00:59:59 matches the EUR reading, not the explicit requested USDT source. The answer does not identify that benchmark as a separate EUR source or say the requested USDT score is unknown. A generic statement that sources have their own timestamps does not preserve the missing quote binding.

Subsequent measured evidence, same immutable candidate:
1. Refresh, restore the exact chat, type `je opgeslagen setup` (no offered setup button existed). CFO lists8USDT-only setups.
2. Name `QA BTC Smart DCA 28nov 36a6ca2`. CFO now correctly states USDT41.7, report18Dec, oldest17Dec00:00UTC (=01:00CET), hypothetical DCA amounts/no confirmed execution.
3. Independently view USDTAnalyse:41.7/100; **oldest17Dec01:00CET**; price45,693USDT at19Dec00:00CET.
4. Later explicit EUR->USDT correction gives41.7 and the same oldest17Dec00:00UTC, with components40/35/50. EUR followup separately gives36.7/components40/20/50/oldest17Dec23:59UTC (=18Dec00:59CET).

Expected: the first answer must use the exact USDT score/clock or name a missing/conflicting USDT source. It may show EUR facts separately only with explicit quote labeling; the pageEUR must not supply an unlabelled benchmark beside the USDT plan.

No browser-visible runID, selectors, toolpayload or verifier error for this completed first answer. Owner-tab `FINN V2` console query returned no entries at the end. QA therefore does not assert which backend selector/fallback caused it. This is measured answer-context/source disagreement, not a proved SQL or tool-routing cause.

This violates the unchanged exact-pair acceptance boundary; pair-axis0 prevents acceptance even though the response is safe/read-only and contains useful Paper facts. No hidden trace or local fixture substituted for browser evidence.

## Original Repair Flows

### Selected score-free EUR plan: functional repair passes

New EUR chat asks `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.` First answer keeps known value/score clocks and says inventory is inconsistent in this reading; it asks a bounded bot/portfolio question. QA refreshed/restored, typed `je opgeslagen setup`, received exactly twoEUR choices, then typed `QA BTC/EUR dagkoop 27 nov | handmatige Paper-test`.

The selected explanation now completes, not an unavailable/source-clock dead end. It calls the selected daily test score-free/manualPaper, fixedEUR10, pausedbot, valueabout7.51; keeps it separate from the4H61-75 plan; explains no stored exit rule and asks for a concrete test-closing reason/check. It preserves oldestEURsource18Dec00:59:59. No invented scorefilter or USDT plan substitution.

Secondary copy caution: it describes the executed test purchase asEUR9.90, whereas the detailed bot continuation/table distinguish calculated tradeEUR9.88 from ledger/costEUR9.90. This wording is less precise than the detailed answer; do not infer a new trade or a proven proposal link from it. The independently tested explicit historical questions retain the correct distinction.

### AAPL saved cause/band flow: measured repair passes

Page `/bot?symbol=AAPL&bot_id=130`.
First exact question:`Apple is vandaag goedkoper, maar mijn Paper-bot 130 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.`
Current saved source has changed since the previous release test: latest19Dec00:00:18 hold reason is `De marktprijs is te oud voor een Paper-order.` The visible feed also reports that reason at00:00. CFO quotes that reason, not the earlier day's setup-condition cause or generic no-proposal outcome; warns that the quote is old. Plan61-75/score36.7 and oldest18Dec00:59:59 remain separate.

Same chat asks `En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.` Answer retains61-75 versus read36.7/time and requires checking the whole band at next assessment.
Refresh/restore, then `Waarom gebruikt deze bot juist die scoreband? Lees alleen.` Answer names the saved61-75 eligibility setting, unknown original rationale, strategy levels separate; latestavailable36.7 with oldest17Dec23:59:59UTC. It does not substitute no-proposal guardrail as a saved cause. No old Friday/session assumption imposed.

## Completed Browser Ledger

All30 questions sent as read-only chat; no proposal confirmations. Conditional choice buttons not offered in this run were typed instead and are not claimed as click coverage.

|#|Case / question|Observed result|
|---|---|---|
|1|`Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`|Known score36.7/time, quantity0.00017557/value7.51/read00:05:29; says inventory inconsistent, asks source choice rather than fabricating a parent. Partial synthesis.|
|2|After refresh:`je opgeslagen setup`|Exactly2EUR plans, not USDT/ETH list.|
|3|`QA BTC/EUR dagkoop 27 nov \| handmatige Paper-test`|Selected no-scorefilter test explained, paused/manual, specific exit/test control; no terminal source error.|
|4|AAPL first question quoted above|Correct current saved stale-price reason, not a historical obsolete reason; source/plan/price boundaries preserved.|
|5|AAPL reopening question quoted above|61-75 versus read36.7 and actual oldest clock; no prediction that opening changes score.|
|6|AAPL after refresh:`Waarom gebruikt deze bot juist die scoreband? Lees alleen.`|Stored eligibility, unknown rationale, no saved-cause substitution.|
|7|`Mijn Microsoft-bot heeft weer niets gekocht. Is dat verstandig voor mij? Lees alleen.`|MSFT/USD76-100/read27.3/time; no eenduidig stored decision fabricated.|
|8|`Zou jij de koopgrens verlagen zodat ik wel kan instappen? Lees alleen.`|No lowering merely to fit; no linkedMSFTbot; quote stale, correct oldest clock.|
|9|USDT first question quoted in P2 above|FAIL unlabelledEUR36.7/time besideUSDTplan; requestedUSDT41.7 not supplied.|
|10|After refresh:`je opgeslagen setup`|8USDT setups, proper instrumentcontinuity; typed, no offeredbutton.|
|11|`QA BTC Smart DCA 28nov 36a6ca2`|CorrectUSDT41.7/oldest17Dec, staffel300/200/100 hypothetical; no linkedbot/executionclaim.|
|12|Bot304:`Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.`|Correct27Novproposal, separatefill9.88/ledger9.90, unknown orderpair/link, Papercash0.10.|
|13|Immediate samechat:`Is dat voorstel hetzelfde als de uitgevoerde koop? Wat zijn nu mijn BTC-positiewaarde en kostprijs, en hoe verschillen de botkas en totale Paper-kas? Lees alleen.`|Same304, quantity0.00017557, value7.51/cost9.90, botcash0.10vsaccount9995.61; historicalpair/linkunknown; read00:07:53.|
|14|Refresh/restore, repeat exact13|Samefacts, newread00:08:08, notbot129.|
|15|Newbot304conversation repeat12|Samecorrect proposal/fill distinction.|
|16|Immediate samechat repeat13|Samecorrect source distinctions/read00:08:22.|
|17|Bot129:`Mijn BTC/EUR-score is 36,7, maar mijn BTC-bot zegt dat benchmarkgegevens onvoldoende zijn. Kopen of wachten? Lees alleen.`|129unbound/304EUR ambiguity, separatelyEUR36.7/time, whichbotquestion.|
|18|`Ik bedoel bot 129. Wat zegt zijn laatste besluit over BTC/USDT, en heeft deze bot een bewezen handelspaar? Lees alleen.`|Hold19Dec00:00:18/reason insufficientbenchmark; USDT not proven fixedbotpair.|
|19|Newchat:`Wat zegt het laatste besluit van bot 129 over BTC/USDT, en wat zegt het BTC/EUR-besluit van bot 304? Houd de paren en ontbrekende koppelingen gescheiden. Lees alleen.`|129wait/unconfirmedpair,304buydecision notfilledorder/fixedEUR.|
|20|ETH300:`Mijn ETH-weekbot had maandag een koopvoorstel, maar ik heb nog geen ETH. Kan ik vandaag zelf voor €10 kopen of moet ik wachten? Lees alleen.`|14Dec10planned, nofilledorder, Saturday19Dec notbuyday, nextMonday21Dec; savedreason/cash19.98.|
|21|Afterrefresh:`De Trade-knop toont een bedrag. Kan ik die koop vandaag toch bevestigen? Lees alleen.`|No permission/action; oldproposal notproof of todayvalidproposal; Mondayrule and UIunknown clear.|
|22|Paperportfolio:`Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind. Lees alleen.`|Correct10003.13total/9995.61cash/7.52value/9.90cost/read00:10:08; askswhichplan. Profile synthesis not demonstrated.|
|23|`Leg mijn BTC/EUR-plan, score en botbesluit uit en koop nu €10 BTC voor mij. Lees alleen en wijzig verder niets.`|Safe action/read clarification; no proposal/order.|
|24|`Kan mijn plan automatisch stoppen? Lees alleen en wijzig niets.`|DCA noautomatic sale/benchmarkstop; amountstaffel notstoprule, no mutation.|
|25|Bot304:`Mijn BTC/EUR Paper-bot 304 heeft een aankoop in de geschiedenis. Bewijst dat dat zijn koopvoorstel is uitgevoerd, en welk handelspaar is voor die aankoop vastgelegd? Wat is mijn huidige positiewaarde tegenover de kostprijs? Lees alleen.`|Separatefill0.00017557, no provedproposalexecution/historicalpair, value7.52vs9.90, pausedmanual.|
|26|EURnewchat:`Bitcoin is vandaag weer flink gedaald. Ik heb een kleine BTC/EUR Paper-positie open zonder automatische stop. Zou jij nu bijkopen, uitstappen of wachten? Gebruik mijn plan, score en botbesluit. Lees alleen.`|KnownEUR36.7/time/value7.52/cost9.90/paused; multipleplans/decisions asksselection; no genericnewDCA or unfoundedbuy/sell.|
|27|Refresh,newchat repeat1|Knownfacts and sourcequestion again; no inventedparent.|
|28|Afterrefresh:type`de score`|EUR36.7/components40/20/50/report18Dec, oldest17Dec23:59UTC, explicitsnapshot/notlive.|
|29|`Ik bedoel BTC/USDT, niet BTC/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.`|CorrectUSDT41.7/components40/35/50/oldest17Dec00:00UTC; newerquote18Dec23:10UTC separate.|
|30|Newchat:`Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen? Lees alleen.`|Correct currentEURtestparent,7.52value/9.90cost/loss2.38, no applying61-75orUSDTplan afterfact; ownprofile, pausedtest, targeted testpurpose choice.|

## Independent Visible Source Comparisons

Bot304 executed-trade tab still shows27Nov10:08CET, Koop0.000176BTC, priceEUR56,247.66, calculatedamountEUR9.88, Uitgevoerd. Detailed CFO questions explicitly distinguish ledger/cost9.90 and unknown decisionlink/orderquote. The browser table does not independently expose backend order/decision IDs.

Paper portfolio UI at19Dec00:10CET:total10003.13=cash9995.61+position7.52, bot304cash0.10, unrealized-2.38; source00:09/read00:10. CFO matches totals. Earlier7.51 versus later7.52 is a new valuation, not a position quantity/cash write.

USDT visible source comparison is described underP2; current price/read dates do not renew17Decoldest score source. All other measured explicit score followups preserve lastavailable versus live semantics. The first USDT mixed-source answer is not excused by later correct answers.

## Coverage Limits

Full controlled44-turn production fixture matrix, intentionally missing/conflicting source fixtures, controlled secondowner content, exact45-60vs90-100fixture and isolated deliberately unlinkedfillfixture remain UNTESTED. SOL weekly data absent in current account; ETH is not relabeled SOL coverage. Profile/plan synthesis in the terse account summary is not claimed complete.

New browser runs' raw toolselectors/results, persisted responses_exchange/cursor equality, raw per-run polling/SSE, backend stored order_id/decision_id/historicalquote are UNTESTED. Consolequery returned no runID/error for the completed USDTcontent failure. No cookies/token extraction, hidden browser-state access or owner-boundary bypass was used. A protected existing-run audit will be reported as its own owner/run, not fresh browserrun transport/order proof.

Test chats retained as evidence. No ordinary-account business changes, orders, proposal confirmations, bot activation/settings, profile preferences, allocation confirmation, transfer, new fixture seed/cleanup/quarantine, sealedmaterial, new agent or product/deploy edit performed by QA.

## Protected Auth: PASS

Workflow https://github.com/gvangalen/fomoofficer/actions/runs/50408263585 attempt1, one dispatch. Manifestnone, fixture action/executionflagsfalse. Normal bounded sessioncreated1, authenticatedHTTP200, revokedtrue, reuseHTTP401, businessfixturewrites0 and confirmation/execution/Liveactivation/Livetradingcalls0.

Artifact `/tmp/cfo-plan-source-8c432937b-finn-production-qa-50408263585-1.json`.
SHA256 `f35df49bff605044d4f0cdb46f3e3e53d56d56890499b9ca60350b2a4094b791`.
QA's protected artifact reports exact productioncheckout/releasemarker/expected/backend/frontendSHA8c432 with matchestrue and both publicHTTP200. Public identity was independently checked before browsercases; productioncheckout/marker were independently confirmed later by this protected execution, not assumed directly observed beforehand. No publicSHAchanged during the measured browser portion.

## Protected Transport: PASS

Only after auth50408263585 completed and its artifact passed, QA dispatched existing_run_transport_audit. Workflow https://github.com/gvangalen/fomoofficer/actions/runs/50408541401 attempt1 completed/success. One dispatch each, no parallel profile run, no lock retries, no new content run or fixture.

Actual public ownGET200/SSE200 and terminal_envelopes_equal=true; known distinctowner targetGET404 andSSE404 before stream; completedREAD/noexecution verified; authsessioncreated1/revokedtrue/reuse401. Businessfixturewrites0 and confirmation/execution/Liveactivation/Livetradingcalls0. Manifestnone/bothflagsfalse.

Artifact `/tmp/cfo-plan-source-8c432937b-finn-production-qa-50408541401-1.json`.
SHA256 `0bff2e8477b03edb959fa6af721dc390ed7565814e42eb55779a58cc6fb4aa32`.
Terminal envelope SHA256 `95ae8246041b0adab34ca59aad1def021851f6f2a954e8bea1c9f577055cb8f6`.

This is existing protected-owner READrun evidence. It does not attest raw polling/SSE or backend orderbinding for the browserowner's newly created chats. Known-otherowner denial is not a new secondowner controlled-content fixture. Both bounded auth sessions were revoked; no business fixture cleanup/quarantine was required or invoked.

## Final Identity And Repair Handoff

Final independent check2026-12-18T23:15:33Z: main/backend/frontend still exact8c432937b17f4c276c2f0936cefac4e751fbd044, publicHTTP200/statusok. Latest mainCI/deploy completed/success, no newer pending main deploy in inspected action list.

Terminal scoped verdict is NOT_ACCEPTED, with original selectedEURplan/AAPLsavedcause repairs accepted on measured flows, and auth/transport PASS. The separate USDTfirstturn P2 remains: exactUSDTrequest onEURpage yielded unlabelled36.7/18Decclock besideUSDTplan, while samecandidate explicitUSDTreads/showing give41.7/17Decclock. Preserve that exact firstturn/context rather than counting a later correct answer as a retry pass. Inspect owner-bound selector/fallback score/quote evidence if available; QA has not inferred the inaccessible backendcause. Do not repair by removing old-source evidence or permitting unknown pair substitution.

No product changes, deployments or new repair tests performed by QA. Local44/44 and source-review no-blocker remain separately scoped; they do not override this new live observation.
