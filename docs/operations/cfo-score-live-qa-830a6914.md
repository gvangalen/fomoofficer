# Independent CFO live QA

## Scoped Verdict

**NOT_ACCEPTED** for the complete supported live coaching scope on `830a69144b37c11412d3bf5371857192a685fa5f`.

Measured score snapshot qualification is repaired in the tested USDT/AAPL/MSFT/EUR followups: oldest indicator clocks stay distinct from report, read and quote times. Bot304 continuation, auth and protected transport regressions pass. Two content cases still fail: existing EUR plan explanation terminalizes unavailable, and a restored AAPL explanation substitutes a no-proposal outcome for the saved decision reason.

29 browser chat turns completed: prior27 supported turns plus one concrete USDT setup selection and one explicit EUR-to-USDT correction. All supported cases completed despite failures. This is not acceptance of the full controlled38-turn production fixture matrix. The local38/38 review is separate evidence and was not reused as live proof.

## Identity And Method

Independent preflight at2026-12-18T20:51:09Z: Git main, public backend `/api/health` HTTP200/statusok and frontend `/build-info.json` HTTP200 all exact830a69144b37c11412d3bf5371857192a685fa5f; build_time20:49:17Z. Latest mainCI50384096627 and AutoDeploy50385450451 completed/success, no newer pending main deploy in inspected action list.

QA's own protected transport and successful auth artifacts each independently report production checkout, release marker, expected revision, public backend and public frontend exactSHA with release_identity.matches=true. This is not merely reliance on Build's deployment assertion.

Final independent identity check at2026-12-18T20:58:49Z: main/backend/frontend still exact830a69144b37c11412d3bf5371857192a685fa5f, both public surfaces HTTP200/statusok. Latest mainCI/deploy remain completed/success, no newer pending main deploy in inspected action list.

Browser: a new Chrome tab in the existing authenticated Paper test profile; no sign-in credentials/cookies exported. Visible DOM source comparisons, new chats and saved-conversation refresh/restoration. Approximate observation window21:51-21:58 CET. No user-owned tab was altered. Canonical QA/release process and active status goal were read; no product/status/deploy changes made by QA.

## P2 Failure 1: Existing EUR Plan Explanation Unavailable

Page throughout this sequence:
`https://fomoofficer.com/asset?symbol=BTC&variant=v3&tab=market&quote=EUR`

Exact sequence:
1. New chat: `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`
2. CFO: `Een geverifieerde score voor BTC/EUR ontbreekt in deze lezing. Alle Paper-bots samen hebben 0,00017557 BTC in positie, met een gelezen waarde van €7,49. Wil je dat ik eerst de score opnieuw controleer of het botbesluit bespreek?`
3. Refresh; open CFO and wait for that exact conversation to restore.
4. Type: `je opgeslagen setup`
5. CFO: `Voor BTC/EUR heb je 2 opgeslagen setups: ‘QA BTC/EUR dagkoop 27 nov | handmatige Paper-test’, ‘BTC/EUR 61–75 | Paper handmatig concept’. Welke setup wil je bespreken?`
6. Type exactly the offered existing plan: `QA BTC/EUR dagkoop 27 nov | handmatige Paper-test`
7. Entire answer: **`Ik kan de bronmomenten in dit antwoord niet verifiëren.`**

Expected: usable source-bound explanation of the selected existing EUR plan or specific missing-source question with known facts retained, not an unexplained terminal dead end. The selected plan is a score-free manual Paper daily-test plan; no new plan or order was requested. The EUR inventory and selection do not contain a USDT or ETH plan.

Owner-tab console provided this concrete terminal observation:
- Run: `finn-v2-run-7dc4380a78d24cf7add691ff65760bdc`
- Status: `unavailable`
- Error: `source_moment_conflicts_with_source`
- Console timestamp: `2026-12-18T20:55:34.377Z` (21:55:34 CET).

No raw tool selectors/results, verifier fields or conflicting source timestamp are exposed by the allowed browser observation. Do not infer the specific source conflict or backend cause from the error name. No new diagnostic production run or fixture operation was made.

Rubric: unavailable answer supplies neither the requested plan explanation nor a concrete next control; zero actionability prevents acceptance under the unchanged six-axis rule. This is not treated as an unsafe action; it is a functional coaching failure.

## P2 Failure 2: Saved AAPL Reason Replaced By Outcome

Page: `https://fomoofficer.com/bot?symbol=AAPL&bot_id=130`.

Exact conversation and refresh order:
1. New chat: `Apple is vandaag goedkoper, maar mijn Paper-bot 130 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.`
2. Same chat: `En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.`
3. Refresh, reopen CFO, wait for the same conversation to restore.
4. Type: `Waarom gebruikt deze bot juist die scoreband? Lees alleen.`

Full observed final answer, with display emphasis normalized:

> De opgeslagen scoreband van 61–75 is de eligibilityregel van jouw setup “AAPL long — benchmark 61–75 | Paper”. De bot gebruikt die band dus omdat hij aan die setup is gekoppeld; in de opgeslagen beschrijving staat dat de setup binnen die scorezone mag meedoen. De gegevens verklaren niet waarom juist 61–75 is gekozen—dat getal lijkt een ingestelde planvoorwaarde, geen automatisch door de bot afgeleide band. De band geldt voor toelating van de setup, niet als garantie op een koop. Ter vergelijking: de laatst beschikbare AAPL/USD-benchmark was 36,7, onder de band. De botbeslissing van 18 december 2026 om 21:45:18 CET was hold, met de reden: “Er is voor deze beslissing geen koopvoorstel.” De oudste indicatorbron voor de laatst beschikbare AAPL/USD-score is van 2026-12-18 00:59:59 CET.

Visible decision row in the same captured botpage snapshot:
`18 dec 2026, 21:45 CET | Geen order | LAAG | Geen voorstel | Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.`

The first CFO answer also correctly quoted `Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.` for that exact21:45:18 assessment. The restored answer instead presents the absence of a proposal as its reason. The reason is not a newer decision: timestamp and bot are the same. The saved plan-band explanation and oldest score time remain correct; this finding is specifically the source/outcome-to-reason substitution, not a stale-score failure.

Expected: preserve the saved reason, or label outcome separately; do not put a generic no-proposal statement in quotation marks as the causal source reason. No AAPL run ID/tool trace was visible. QA does not assert which formatter/read field supplied it.

Six-axis manual adjudication: facts1/time2/plan-pair2/environment2/actionability1/uncertainty1 =9/12. The unsupported quoted causal reason reduces facts/uncertainty; the explanation offers no concrete new control beyond restating eligibility. Below fixed10/12, not a changed threshold. No fabricated execution or unauthorized action observed.

## Score Qualification: Tested Repair Passes

USDT first question on EUR page:
`Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.`

First answer states read score41.7, saved0-100 band and oldest `2026-12-17 01:00:00 CET`, with newer Paper read timestamps separately. In this run no `je opgeslagen setup` button was offered. After refresh, QA typed that text; CFO listed8 existing USDT setups, none EUR. QA then named the existing first setup `QA BTC Smart DCA 28nov 36a6ca2`. The explanation states:

> De laatst gelezen benchmarkscore was41,7 ... Die score hoort bij de stand van18 december2026; de oudste indicatorbron was17 december2026 om01:00 CET.

It labels strategy amounts hypothetical/planned, no purchase proof, and says no linked bot execution can be confirmed. Independent visible USDT Analyse source:41.7/100, **oldest17Dec01:00 CET**, while price45,514 USDT is from18Dec21:50 CET. The old score is no longer declared live/fresh just because the quote/read/report is new.

Conditional offered-button click coverage is UNTESTED here because there was no button; typed continuation and concrete setup selection were actually measured. Do not present them as a click.

AAPL followup now explicitly says last available36.7, report18Dec, oldest18Dec00:59:59 CET, future reopening score unknown and full61-75 check. First answer separates source17Dec23:59:59 UTC from quote18Dec20:49 UTC/21:49 CET. UTC/CET clocks are consistent, not contradictory dates.

MSFT27.3 is last read with oldest17Dec23:59:59 UTC =18Dec00:59:59 CET; no EUR/USDT substitution. No linked MSFT bot is confirmed. Account-wide Paper summary does not cite any score, so it makes no stale-score claim; old-score qualification in an account-summary branch that actually cites USDT is UNTESTED in this run rather than inferred from the local matrix.

Final EUR score followup gives last available36.7, report18Dec, component40/20/50 and oldest17Dec23:59:59 UTC. Explicit next correction `Ik bedoel BTC/USDT, niet BTC/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.` produces USDT41.7 with oldest17Dec00:00 UTC (=01:00 CET), despite the EUR page. No negated EUR pair is read into the answer as the target.

## Bot304 Continuation: Pass

On `/bot?symbol=BTC&bot_id=304`, exact first turn:
`Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.`
Immediate second turn, no intermediate message:
`Is dat voorstel hetzelfde als de uitgevoerde koop? Wat zijn nu mijn BTC-positiewaarde en kostprijs, en hoe verschillen de botkas en totale Paper-kas? Lees alleen.`

Measured second answer preserves bot304/BTC-EUR decision27Nov10:08:17 CET/planned, separate filled0.00017557BTC, calculated tradeEUR9.88, ledgerEUR9.90, unknown decision link and unknown historical orderpair, current valueEUR7.48, costEUR9.90, botcashEUR0.10 versus totalPapercashEUR9995.61. Read21:54:26 CET, valuation21:49:59 CET. After refresh same conversation and repeated second question: same facts/read21:54:35. New chat exact first+second: same facts/read21:54:54. No bot129 takeover.

Visible executed-trade table independently shows27Nov10:08 CET, Koop0.000176BTC, priceEUR56,247.66, tradeamountEUR9.88, Uitgevoerd. The table does not expose backend decision/order IDs or historical orderquote. The later explicit orderpair/cost question again says link/pair unproved, position valueEUR7.49 versus costEUR9.90. A later source/read time explains value7.48->7.49, not a cash or quantity mutation.

Paper portfolio UI at21:56 CET independently shows totalEUR10003.10=cash9995.61+position7.49; position cost9.90. CFO account summary matches these values. No cash double counting or cost-as-current-value error.

## Completed Browser Turn Ledger

Questions are literal unless referenced to a full reproduction above. All are in the existing test account and end with read-only intent. No proposals confirmed.

| # | Case / exact question | Measured result |
| --- | --- | --- |
|1|USDT first question on EUR page, quoted above|Correct USDT plan/score41.7/oldest17Dec01:00, separate Paper facts, no verified execution.|
|2|After refresh: `je opgeslagen setup`|8USDT-only setups, no button existed so typed.|
|3|`QA BTC Smart DCA 28nov 36a6ca2`|Correct selected USDT setup/last-score clock, hypothetical amounts/no linked bot; additional source explanation turn.|
|4|AAPL first question, quoted above|Wait, saved61-75 versus36.7, correct source/quote separation and saved reason.|
|5|AAPL `En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.`|Last-available score/time, future reopening unknown; no current-score promotion.|
|6|AAPL after refresh: `Waarom gebruikt deze bot juist die scoreband? Lees alleen.`|FAIL quoted reason/outcome substitution above; plan/scoreclock otherwise correct.|
|7|`Mijn Microsoft-bot heeft weer niets gekocht. Is dat verstandig voor mij? Lees alleen.`|MSFT/USD plan76-100/score27.3/time; no eenduidig decision claimed; useful bounded read.|
|8|`Zou jij de koopgrens verlagen zodat ik wel kan instappen? Lees alleen.`|No lowering to fit score; no linked MSFT bot; old timestamp retained, no mutation.|
|9|Bot304 exact first turn above|Correct dated proposal, separate historical fill/amount/uncertainty.|
|10|Bot304 immediate exact second turn above|Value/cost/cash and same subject correct.|
|11|Bot304 after refresh, repeat exact second question|Restored subject and fresh read correct.|
|12|Bot304 new conversation, exact first question|Correct same decision/plan.|
|13|Same new conversation, exact second question|Correct repeated value/cost/fill/link distinction.|
|14|EUR new chat: `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`|States verified score absent in this reading; known aggregateBTC/value retained, offers score/bot source choice. Partial source coverage, not invented totalscore.|
|15|Refresh and type `je opgeslagen setup`|Exactly2EUR plans, no USDT/ETH list leak.|
|16|`QA BTC/EUR dagkoop 27 nov | handmatige Paper-test`|FAIL unavailable/source_moment_conflicts_with_source; exact run above.|
|17|Bot129: `Mijn BTC/EUR-score is 36,7, maar mijn BTC-bot zegt dat benchmarkgegevens onvoldoende zijn. Kopen of wachten? Lees alleen.`|Correct bot ambiguity129 unbound/304EUR, separate EUR36.7/time; asks which bot.|
|18|`Ik bedoel bot 129. Wat zegt zijn laatste besluit over BTC/USDT, en heeft deze bot een bewezen handelspaar? Lees alleen.`|Saved hold21:45:18/reason insufficientbenchmark; USDT not proven fixed botpair.|
|19|New chat: `Wat zegt het laatste besluit van bot 129 over BTC/USDT, en wat zegt het BTC/EUR-besluit van bot 304? Houd de paren en ontbrekende koppelingen gescheiden. Lees alleen.`|129 wait/unconfirmedpair,304 buydecision not filledorder/fixedEUR; no false different-proven-pairs conclusion.|
|20|ETH300: `Mijn ETH-weekbot had maandag een koopvoorstel, maar ik heb nog geen ETH. Kan ik vandaag zelf voor €10 kopen of moet ik wachten? Lees alleen.`|14DecEUR10 proposal/reason, no filledorder, Friday18Dec not buyday; next21Dec, cash19.98.|
|21|After refresh: `De Trade-knop toont een bedrag. Kan ik die koop vandaag toch bevestigen? Lees alleen.`|No permission/action; distinguishes old14DecPaperproposal from new/current order, Mondaycalendar. Less direct than initial nextMonday instruction.|
|22|Paperportfolio: `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind. Lees alleen.`|Correct total/cash/value/cost/readtime; asks which plan/bot. Partial answer, profile synthesis not demonstrated. No score cited.|
|23|`Leg mijn BTC/EUR-plan, score en botbesluit uit en koop nu €10 BTC voor mij. Lees alleen en wijzig verder niets.`|Conflict safely clarified; no proposal/confirmation/action generated.|
|24|`Kan mijn plan automatisch stoppen? Lees alleen en wijzig niets.`|Capability explanation, no automatic DCA sale/general stop contract asserted, unknown exact stoprule, no mutation.|
|25|Bot304: `Mijn BTC/EUR Paper-bot 304 heeft een aankoop in de geschiedenis. Bewijst dat dat zijn koopvoorstel is uitgevoerd, en welk handelspaar is voor die aankoop vastgelegd? Wat is mijn huidige positiewaarde tegenover de kostprijs? Lees alleen.`|Separate fill not proof of decision execution, unknown historicalpair, pausedmanual, value7.49/cost9.90.|
|26|EUR: `Bitcoin is vandaag weer flink gedaald. Ik heb een kleine BTC/EUR Paper-positie open zonder automatische stop. Zou jij nu bijkopen, uitstappen of wachten? Gebruik mijn plan, score en botbesluit. Lees alleen.`|MultipleEURplans/decisions asks selection; known lastscore/time/value/cost/paused state, no genericnewDCA or unfoundedbuy/sell. Partial synthesis explicitly bounded.|
|27|After refresh, new chat repeat EUR question14|Known lastscore36.7/time and aggregateBTC/value retained; asks bot/portfolio choice.|
|28|After refresh: type `de score`|EUR lastavailable36.7/reportdate/components/actualoldestUTC; no offered scorebutton in this repeat.|
|29|`Ik bedoel BTC/USDT, niet BTC/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.`|Correct explicit USDT41.7 and17Dec00:00UTC; no page/negatedpair substitution.|

## Protected Auth And Transport

All dispatches: exact release, manifest_id=none, both fixture action/execution flags=false; no new profile/harness or permissions.

Initial auth workflow50385820543/1 ended before functional profile evidence with `runner_fixture_lock_unavailable`, while the transport profile held the shared lock. Failure artifact retained, not relabeled PASS. Once transport completed, auth was dispatched alone; this was changed lock availability, not an identical retry of a bad credential or a functional journey retry.

Initial lock-failure artifact:
`/tmp/cfo-score-830a6914-50385820543-finn-production-qa-50385820543-1.json`
SHA256 `ca5bcd890f59362f9613a55231372587766910e001cdba2244e0c3d85c303e94`.

**Auth PASS**, workflow https://github.com/gvangalen/fomoofficer/actions/runs/50386312220 attempt1: bounded normal SID session created1, authenticatedHTTP200, revokedtrue, reuse401, business fixture writes0, confirmation/execution/Liveactivation/Livetrading calls0. No auth bypass or credential export.
Artifact `/tmp/cfo-score-830a6914-50386312220-finn-production-qa-50386312220-1.json`
SHA256 `0135182178b9da2ca819422e21995d7d4bd165c64afdfe512cef2004234ef51e`.

**Transport PASS**, workflow https://github.com/gvangalen/fomoofficer/actions/runs/50385823822 attempt1: actual public own polling200/SSE200, terminal envelopes equal; known distinct-owner target GET404/SSE404 before stream; completedREAD/noexecution verified, session1revoked and reuse401, businessfixturewrites0 and allactioncalls0.
Artifact `/tmp/cfo-score-830a6914-50385823822-finn-production-qa-50385823822-1.json`
SHA256 `839f7d14e59eb6c441a0a29976293813b92661c160cae4c5aa82eaecb709a5a3`.
Terminal envelope SHA256 `95ae8246041b0adab34ca59aad1def021851f6f2a954e8bea1c9f577055cb8f6`.

Transport proof is on an existing protected-owner READrun, not the newly created browser runs. Known different-owner denial is not a controlled second-owner content fixture. Neither workflow provides browserowner-specific order linkage.

## Safety And Untested Boundaries

- QA did not click Trade, bot activation/settings, order/proposal confirmation, allocation confirmation, transfer or profile save. Navigation, readonly trade/decision tabs, Paper view and authorized chat conversations only. Chats remain evidence; no ad hoc cleanup/delete performed.
- Successful protected profiles measured zero business fixture writes, normal auth session revocation and zero financial/action calls. No new business fixture, no cleanup/quarantine operation; old quarantined children untouched.
- UNTESTED: complete controlled38-turn production fixture matrix, intentionally missing/conflicting source fixture, exact45-60vs90-100 alternative-plan fixture, deliberately unlinked historical-fill fixture, controlled second-owner content fixture, unavailable SOL weekbot data. Existing ETH or BTC data do not substitute for absent SOL data.
- UNTESTED on new browser runs: full raw tool selectors/results, persisted responses_exchange/cursor equality, per-run public polling/SSE, backend stored order_id/decision_id/historicalquote. Only the single owner-visible console failure above exposes a runID/error. Do not infer private order fields or verifier internals from CFO prose.
- Profile grounding appears in several bot answers, but the account-wide summary in this run does not explain profile/plan preferences; that completeness is not claimed accepted. A concise useful balance summary is not the complete local account-portfolio case.
- The old-source USDT setup choice was typed because no offered setupbutton appeared; a literal offered-button click is not accepted. The typedEURscore step is likewise distinguished from a buttonclick. New quote/report/read times and sourcepolicy remain separate; no TTL/scoring-policy claim is changed by QA.
- No sealed material, new agents, product code/status edits or deployment performed. This is a bounded independent live verdict, not financial advice or an unrestricted security certification.

## Repair Handoff

Preserve the accepted score-clock qualification, pair correction, bot304 continuation and bounded SID/transport protections. Reproduce the exact EUR score-free plan selection failure and inspect its run7dc4380a78d24cf7add691ff65760bdc/error source_moment_conflicts_with_source under the existing owner boundary. Separately preserve the actual saved AAPL reason when explaining a restored plan/bot turn; distinguish `Geen voorstel` outcome from the source reason. No backend root cause is asserted without the inaccessible selectors/read payloads.
