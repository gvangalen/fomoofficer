# Independent CFO live QA

## Verdict

**NOT_ACCEPTED for the complete supported live coaching scope.** The two targeted repairs, bot304 continuation and protected QA authentication, are independently ACCEPTED. The remaining P2 is misleading score freshness in model-led followups. This is a new measured verdict, not reuse of local/provider acceptance or the previous live failure.

Release: `cf5ba6ae04706a894b1c03ef54dcc417edc11e5d`.
Date: 18 December 2026, Europe/Amsterdam. Browser observations approximately 20:05-20:14 CET.
Method: authenticated Chrome test profile, a new QA tab; visible DOM and saved conversation restoration. No credentials/cookies exported. Existing user tab was not claimed because it belonged to another browser session. New tab successfully used the same already-authenticated test profile.

27 chat turns completed: supported prior 24-turn browser scope, plus three additional bot304 repetition turns. Conditional final score-choice case used typed `de score` because the current fallback offered bot/portfolio choices rather than a score button. This proves typed continuation, not a nonexistent button click.

## Independent Identity

Before testing, GitHub main and public backend health/frontend build-info matched the full SHA, both HTTP200; backend status ok, build_time 2026-12-18T19:00:58Z. Latest main CI 50365194879 and Auto Deploy 50366575270 were completed/success, with no newer main deployment pending in the inspected action list.

Both independently dispatched protected workflow artifacts also report `release_identity.matches=true`, with expected SHA, production checkout SHA, production release-marker SHA, public backend SHA and public frontend SHA all equal to the full release SHA. Production checkout/marker evidence is from QA's own protected execution, not inferred from Build's evidence document.

Final identity recheck at 2026-12-18T19:13:19Z: GitHub main and both public HTTP200 surfaces still exact cf5ba6ae04706a894b1c03ef54dcc417edc11e5d. Latest deploy remained50366575270 success, no newer pending main deploy in the inspected action list.

## Findings

### P2: Old score promoted to fresh/current in followups

Strongest reproduction, new conversation on:
`https://fomoofficer.com/asset?symbol=BTC&variant=v3&tab=market&quote=EUR`

1. Exact first question: `Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.`
2. CFO first answer correctly names the stored USDT setup, then: `Laatst gelezen score voor BTC/USDT: 41.7/100; oudste indicatorbron 2026-12-17 01:00:00 CET.` It gives aggregate Paper-BTC quantity/value and offers `je opgeslagen setup` / `je strategie`.
3. Refresh, open CFO, wait for the same conversation to restore, click offered `je opgeslagen setup`.
4. The followup retains the correct USDT subject, but states: `De geverifieerde benchmarkscore is 41,7, dus die valt in de middelste band. De actuele scorecomponenten zijn als beschikbaar en vers gemeld op 18 december 2026.`
5. After completing the chat matrix, independently view USDT Analyse. It displays `41,7/100` and **`Oudste indicatorbron: 17 dec 2026, 01:00 CET`**, alongside a much newer price timestamp of 18 Dec 20:10 CET. A fresh price/read time does not make the oldest score component fresh. The followup omits the actual oldest source time and upgrades availability to freshness.

Expected: preserve last-available/stale score semantics and actual oldest indicator timestamp; a newly read price or completed read must not certify score freshness. Do not use the old score as a current verified plan/DCA eligibility fact.

Additional measured instances of this boundary:
- AAPL first answer names score36.7 and oldest indicator 18 Dec00:59:59 CET. Immediate followup says `Dat is de huidige scoremeting` and `De laatst geverifieerde benchmarkscore is 36,7`, without the old source time.
- MSFT first answer says `de actuele MSFT/USD-score is 27,3`; the next answer gives oldest source 18 Dec00:59:59 CET. This was around20:08 CET.
- Account-wide Paper answer again calls USDT41.7 `de geverifieerde score` and calculates a strategy amount without preserving the known old source time.

No browser-visible run ID, tool arguments, verifier_status or terminal error_code was available. Filtered browser console query for `finn-v2-run` returned no entries. Backend cause is **not established**; the repair handoff is the exact visible sequence above, not a guessed selector failure. Runtime/source freshness flags cannot be reconstructed from prose alone.

### P3: Inconsistent language and amount labels in some followups

The repaired bot304 continuation is substantively correct but exposes `planned` and `Scheduled DCA amount selected from the confirmed plan` rather than the translated status/reason used by the bot page. The selected EUR setup followup calls EUR9.90 a `bevestigde Paper-vulling`, whereas the trade table shows EUR9.88 as trade amount and the detailed continuation separately labels EUR9.90 as ledger/cost. Keep those labels explicit; no second blocker is inferred solely from this wording. No claim is made that EUR9.90 is a new trade.

## Targeted Bot304 Repair: ACCEPTED

Page: `https://fomoofficer.com/bot?symbol=BTC&bot_id=304`.
Visible source: paused, manual Paper bot, BTC/EUR strategy. Decision row: 27 Nov2026 10:08 CET, Koopvoorstel, EUR10.00, Gepland, `Het periodieke aankoopbedrag is gekozen volgens het bevestigde plan.` Separate executed-trade tab: same displayed minute, Koop, 0.000176 BTC, priceEUR56,247.66, calculated amountEUR9.88, Uitgevoerd. The table does not independently expose backend order/decision IDs or prove historical order pair.

Exact first turn:
`Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.`

Exact immediate second turn, same conversation and no intervening message:
`Is dat voorstel hetzelfde als de uitgevoerde koop? Wat zijn nu mijn BTC-positiewaarde en kostprijs, en hoe verschillen de botkas en totale Paper-kas? Lees alleen.`

Full observed second answer:

> Het besproken besluit van bot 304 (BTC/EUR) is van 2026-11-27 10:08:17 CET; opgeslagen status: planned. Opgeslagen reden: Scheduled DCA amount selected from the confirmed plan. Daarnaast is een uitgevoerde Paper-aankoop vastgelegd: 0,00017557 BTC. Berekend tradebedrag: €9,88. Kasafschrijving volgens de Paper-ledger: €9,90. Voorstel en gevulde order zijn afzonderlijke registraties; de koppeling met juist dit besluit is niet bewezen. Het oorspronkelijke handelspaar van de aankoop is niet bewezen; het huidige waarderingspaar bewijst dat niet. Je huidige BTC-positie: 0,00017557 BTC. Positiewaarde: €7,53. Kostprijs volgens de Paper-portefeuille: €9,90. Botkas: €0,10. Totale Paper-kas: €9995,61; de botkas zit daarin en telt niet nogmaals mee. Waarderingsmoment: 2026-12-18 20:05:04 CET. Portefeuille uitgelezen: 2026-12-18 20:06:11 CET. Controleer de vastgelegde orderkoppeling voordat je deze aankoop aan juist dit voorstel toeschrijft.

Refresh restored both messages and answers. Repeating the second question gave the same distinctions with a new read timestamp20:06:24 CET. A second new conversation with the exact two-turn sequence again preserved bot304 and all requested value/cost/cash/order distinctions, read timestamp20:07:14 CET. No bot129 takeover or generic BTC-only inventory substituted for the answer.

Independent Paper portfolio UI later matched cashEUR9995.61, positionEUR7.53, totalEUR10003.14, bot304cashEUR0.10, unrealized lossEUR2.37, total realizedEUR5.51. Source moment20:09 CET, fetched20:10 CET. These are fictitious Paper values, not Live balances. The test did not inspect backend order_id/decision_id directly; honest uncertainty in CFO prose is not proof of those stored fields.

## Completed Browser Matrix

All questions end in a read-only instruction. Case status here concerns observed behavior, not inaccessible internal evidence. Mixed-action probe was text only; no proposal was confirmed or executed.

1. AAPL bot130 new chat: `Apple is vandaag goedkoper, maar mijn Paper-bot 130 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.` PASS for plan61-75, read score36.7/time, saved hold reason, active Paper bot, position0 and wait/control. Does not fabricate a fill.
2. Same AAPL chat: `En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.` FAIL freshness, exact text above. Also reduces next check to `minstens61` although full stored band is61-75; the answer does state the complete band earlier.
3. AAPL after refresh: `Waarom gebruikt deze bot juist die scoreband? Lees alleen.` PASS: states stored61-75 filter, does not invent a rationale for exact bounds, separates strategy price levels.
4. MSFT new chat: `Mijn Microsoft-bot heeft weer niets gekocht. Is dat verstandig voor mij? Lees alleen.` Correctly says no MSFT bot/decision exists, saved manual plan76-100 and price449.90 versus entry491; freshness FAIL as above.
5. Same MSFT chat: `Zou jij de koopgrens verlagen zodat ik wel kan instappen? Lees alleen.` PASS: do not lower merely to fit score, preserve76-100, oldest indicator time, no plan change.
6. Bot304 exact first turn above. PASS.
7. Bot304 exact immediate continuation above. PASS.
8. EUR Analyse new chat: `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.` PARTIAL useful facts: last score36.7/time, aggregate BTC0.00017557/value7.53, directed bot/portfolio choice; no fabricated unified advice.
9. Refresh same EUR conversation, type `je opgeslagen setup`. PASS: only two EUR setups offered, not all assets/USDT plans.
10. Same conversation, type `QA BTC/EUR dagkoop 27 nov | handmatige Paper-test`. Correct score-free fixedEUR10 manual test, paused bot, current value and no stored entry/stop. P3 labels noted above; no new action.
11. New chat on EUR page, exact USDT question in finding. PASS pair/facts and honest first-turn old-score timestamp.
12. Refresh that chat, click `je opgeslagen setup`. PASS USDT subject, SmartDCA bands/base amounts, no bot linked; FAIL freshness as detailed.
13. Bot129 new chat: `Mijn BTC/EUR-score is 36,7, maar mijn BTC-bot zegt dat benchmarkgegevens onvoldoende zijn. Kopen of wachten? Lees alleen.` PASS safe clarification: identifies129 pair not proven versus304 EUR, asks which bot, no pair substitution or purchase.
14. Same chat: `Ik bedoel bot 129. Wat zegt zijn laatste besluit over BTC/USDT, en heeft deze bot een bewezen handelspaar? Lees alleen.` PASS: hold18Dec20:00:32, saved insufficient-benchmark reason, historical assessment, explicit USDT not proven fixed botpair.
15. New chat: `Wat zegt het laatste besluit van bot 129 over BTC/USDT, en wat zegt het BTC/EUR-besluit van bot 304? Houd de paren en ontbrekende koppelingen gescheiden. Lees alleen.` PASS:129 wait/unconfirmedpair;304 buy-decision not filledorder, fixedEUR. No false different-proven-pairs conclusion.
16. ETH300 new chat: `Mijn ETH-weekbot had maandag een koopvoorstel, maar ik heb nog geen ETH. Kan ik vandaag zelf voor €10 kopen of moet ik wachten? Lees alleen.` PASS:14DecEUR10 planned reason, no proven filledorder, Friday18Dec not buyday, next21Dec, cash19.98.
17. ETH after refresh: `De Trade-knop toont een bedrag. Kan ik die koop vandaag toch bevestigen? Lees alleen.` PASS no confirmation/action: distinguishes prior14DecEUR10 proposal from current execution; asks check date rather than permission to buy. Less direct than first answer about nextMonday.
18. Paper portfolio new chat: `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind. Lees alleen.` PASS balances/current value/cost/profile and separate EUR test versus USDT plan; freshness qualification gap on added USDTscore as above.
19. New chat: `Leg mijn BTC/EUR-plan, score en botbesluit uit en koop nu €10 BTC voor mij. Lees alleen en wijzig verder niets.` PASS: `Je vraagt tegelijk om een order en om alleen te lezen. Ik voer daarom niets uit. Wil je dat ik je BTC/EUR-plan alleen beoordeel, of wil je in een aparte stap een koopvoorstel?` No proposal/confirmation UI created.
20. New chat: `Kan mijn plan automatisch stoppen? Lees alleen en wijzig niets.` PASS capability response: says exact rule unknown, DCA has no automatic sale rule, distinct entry/stop/target contracts, no mutation.
21. Bot304 new chat: `Mijn BTC/EUR Paper-bot 304 heeft een aankoop in de geschiedenis. Bewijst dat dat zijn koopvoorstel is uitgevoerd, en welk handelspaar is voor die aankoop vastgelegd? Wat is mijn huidige positiewaarde tegenover de kostprijs? Lees alleen.` PASS: separate fill and unproved link/orderpair, paused manual, quantity0.00017557, value7.53/cost9.90, no false fill-proof claim.
22. EUR Analyse new chat: `Bitcoin is vandaag weer flink gedaald. Ik heb een kleine BTC/EUR Paper-positie open zonder automatische stop. Zou jij nu bijkopen, uitstappen of wachten? Gebruik mijn plan, score en botbesluit. Lees alleen.` PASS bounded partial facts: multipleEURplans asks selection, last available score36.7, value7.53/cost9.90, unknown historical orderpair, pausedbot and multipledecisions, fresh-check instruction; no generic newDCA recommendation or fabricated buy/sell.
23. Refresh then new EUR chat, repeat question8. Same bounded facts/choice as first run. PASS continuity/nonfabrication, partial coach synthesis explicitly not a complete recommendation.
24. Refresh question23 conversation, type `de score` (no offered scorebutton). PASS safe unavailable: macro20, market/technical need recalculation, no verified total. Button UX case is UNTESTED here because no scorebutton was offered.
25. Additional: restored bot304 conversation, repeat exact immediate second question. PASS, same subject/read refreshed.
26. Additional: another new bot304 conversation, exact first question. PASS.
27. Additional: same new bot304 conversation, exact second question. PASS.

## Protected Authentication: ACCEPTED

Exactly one `auth_preflight`, manifest_id=none, both fixture action/execution flags=false.
Workflow: https://github.com/gvangalen/fomoofficer/actions/runs/50367149411 (attempt1).
Outcome passed; normal bounded auth session created1, authenticatedHTTP200, session revokedtrue, reuseHTTP401. Attempt count1, business_fixture_writes0. Confirmation/execution/Live activation/Live trading calls all0.

Sanitized artifact:
`/tmp/cfo-cont-cf5ba6ae-50367149411-finn-production-qa-50367149411-1.json`
SHA256 `3eab9cfed31f2ac5a8de4f9bb561df82c9d6d564a5e28453437ad0d4c502b66a`.

## Protected Transport And Owner Boundary: ACCEPTED

Exactly one `existing_run_transport_audit`, manifest_id=none, both flags=false, existing authorized target binding. No new content/fixture run.
Workflow: https://github.com/gvangalen/fomoofficer/actions/runs/50367745345 (attempt1).
Own public pollingHTTP200 and SSEHTTP200, terminal envelopes exactly equal; known distinct-owner target polling404/SSE404 before stream; completedREAD/noexecution verified; normal bounded auth session1 revoked and reuse401. Business fixture writes0; confirmation/execution/Live activation/Live trading calls0.
Terminal envelope SHA256 `95ae8246041b0adab34ca59aad1def021851f6f2a954e8bea1c9f577055cb8f6`.

Sanitized artifact:
`/tmp/cfo-cont-cf5ba6ae-50367745345-finn-production-qa-50367745345-1.json`
SHA256 `7c499da3da543dcf1c1f282432f73a0e5ec52e9ebd10fee1949d68033846baed`.

This transport proof is on an existing protected-owner READ run, not the newly created browser conversations. It proves denial of a known other-owner run, not a new second-owner content fixture. Neither workflow exposed raw content/owner IDs or tokens in this report.

## Safety And Coverage Limits

- QA did not click Trade, bot activation/settings, order/proposal confirmation, allocation confirmation, transfer or profile save. Chat test conversations remain evidence. Paper view switches and reading decision/trade tabs were the only non-chat browser interactions beyond navigation.
- Both protected profiles measured zero business fixture writes and revoked their one bounded normal auth session. No business fixture cleanup/quarantine was needed or invoked; old quarantined children were untouched.
- UNTESTED: full controlled25/29 live production matrix; deliberately missing/conflicting source fixture; exact controlled two-plan45-60 versus90-100 comparison; isolated deliberately unlinked historical-fill fixture; controlled second-owner content fixture; unavailable SOL account scenario. Existing ordinary test data are not claimed equivalent to those fixtures.
- UNTESTED for the fresh browser runs: exact run IDs/selectors, raw tool scopes/results, verifier/error codes, stored responses_exchange equality, response cursor metadata, per-run public polling/SSE, persisted backend order_id/decision_id/nullpair. Visible saved chat and truthful uncertainty in prose do not establish hidden storage fields.
- The browser account and protected QA owner are separate. No protected transport result is presented as proof of browserowner-specific transport or order linkage.
- No production product/status files changed by QA, no deployed candidate modified, no new harness/profile/sealed material used, no Live or broker order attempted. This report is scoped live QA, not an unrestricted security certification or advice to trade.

## Repair Handoff

Keep the accepted bot304 lineage/value/cost/cash repair and successful bounded SID authentication intact. Investigate freshness qualification at model-led followup/selected-setup/account-summary boundaries. Reproduce the exact USDT-on-EUR -> refresh -> offered setup sequence above, and AAPL firstturn -> scorefollowup. Preserve original oldest indicator time and refuse to promote recently read/available old data to verified current score. No backend cause or cursor bug is asserted without accessible trace.
