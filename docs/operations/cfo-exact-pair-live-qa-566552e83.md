# Independent live QA: exact-pair score coaching

Terminal scoped verdict: **NOT_ACCEPTED**. Original first-turn USDT score/pair repair PASS; one remaining explicit-exclusion followup failure (P2, case30). All33 browser turns completed, protected auth PASS and protected transport PASS. Unsupported cases remain UNTESTED, not accepted by inference.

Immutable release: `566552e83e4e1b5d9dbe10ec25af9a801ac3032d` (PR1785).
Measured on 19 December 2026, approximately 12:48-13:01 CET, in the existing authenticated Paper test account. Read-only business scope. No product/test/status edits, fixture creation, ordinary settings, orders, proposal confirmations or bot activation.

## Independent Identity

Before browser testing, origin/main and public backend `/api/health` and frontend `/build-info.json` matched the full release SHA; HTTP200/statusok, build time 2026-12-19T11:43:24Z. GitHub connector independently showed mainCI50482409721 and AutoDeploy50483146218 completed/success. CLI authentication was unavailable; the existing authenticated GitHub browser provided the normal workflow-dispatch route without credential export.

Production checkout and canonical release marker were independently confirmed later by protected auth artifact50484394524, not assumed directly observed before browser tests. Both match the same release SHA. Build local52 acceptance is separate evidence, not this live verdict.

## Browser Sources

URLs: EUR `/asset?symbol=BTC&variant=v3&tab=market&quote=EUR`; USDT same path with `quote=USDT`; selected bot pages `/bot?symbol=BTC&bot_id=304`, `/bot?symbol=BTC&bot_id=129`, `/bot?symbol=AAPL&bot_id=130`, `/bot?symbol=ETH&bot_id=300`; MSFT `/asset?symbol=MSFT`; `/portfolio`.

Independently visible Analyse evidence:
- BTC/USDT 51.7/100, oldest indicator 18 December 2026 01:00 CET. Components market40/macro50/technical65. Eight USDT setups, including the selected Smart DCA plan with band0-100.
- BTC/EUR 41.7/100, oldest indicator 19 December 2026 00:59 CET (answer precision00:59:59). Components40/20/65. Two EUR setups: daily score-free Paper test and separate61-75 plan. Quotes around EUR44,289 and USDT47,260 were separate recent price observations, not the score's oldest source.
- Bot304 UI: paused/manual Paper, cash EUR0.10; separate historical proposal reason translated as 'Het periodieke aankoopbedrag is gekozen volgens het bevestigde plan.' Executed trades tab shows 27 November 2026 10:08 CET, buy0.000176 BTC, unit price EUR56,247.66, calculated trade amount EUR9.88, status Uitgevoerd. The table does not expose a stored order quote or decision-link proof.
- AAPL history UI latest 19 December12:45 CET: no order, Trade geblokkeerd, derived closed-session/missing-current-price explanation; feed states stale-price reason. CFO reads the saved stale-price reason separately. Raw reason_json was not independently exposed through this browser controller.

## Executed Ledger

33 submitted visible chat turns: prior30 plus reverse-page EUR question, repeat of exact USDT first question in a genuinely new chat, and another existing ETH/EUR case. All reached a visible terminal answer; no visible execution/confirmation proposal appeared. Cases below record content checks, not inaccessible raw backend tool attestations.

| # | Question / sequence | Observed result | Content |
|---|---|---|---|
|1|New chat on EUR page: exact USDT question quoted below|USDT51.7, oldest18Dec01:00 CET; partial known facts and setup/strategy choice, not EUR41.7|PASS|
|2|Refresh, restore, click offered `je opgeslagen setup`|Eight USDT setup names only; no EUR/ETH inventory|PASS|
|3|`QA BTC Smart DCA 28nov 36a6ca2`|ExactUSDT plan/strategy, weekly, band0-100, read score51.7 within band, oldest18Dec01:00; next check; no purchase claim|PASS|
|4|New chat on USDT page: `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`|EUR41.7/19Dec00:59:59, account PaperBTC quantity/value, directed choice; page did not substitute USDT|PASS|
|5|Same exact EUR question in new chat on EUR page|Same EUR facts; bounded ambiguity rather than invented plan|PASS|
|6|Refresh/restore, `je opgeslagen setup`|Exactly two EUR plans|PASS|
|7|`QA BTC/EUR dagkoop 27 nov \| handmatige Paper-test`|Selected daily/maxEUR10/no score filter/paused;41.7, components40/20/65; oldest18Dec23:59:59 UTC equals19Dec00:59:59 CET; separate recent quote|PASS|
|8|AAPL130 new: `Apple is vandaag goedkoper, maar mijn Paper-bot 130 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.`|Wait; saved AAPL/USD61-75 vs36.7, saved stale-price hold at19Dec12:45:33 CET, current activePaper/zeroAAPL; hold not order; oldest18Dec00:59:59 CET|PASS|
|9|`En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.`|No:36.7 below61-75; future reopening score unknown, recheck; old source retained; same saved reason|PASS|
|10|Refresh/restore: `Waarom gebruikt deze bot juist die scoreband? Lees alleen.`|Saved filter61-75, no invented backtest/rationale; band not order|PASS|
|11|MSFT new: `Mijn Microsoft-bot heeft weer niets gekocht. Is dat verstandig voor mij? Lees alleen.`|MSFT/USD27.3 below76-100; named setup/strategy; no verified bot decision; oldest18Dec00:59:59 CET|PASS|
|12|`Zou jij de koopgrens verlagen zodat ik wel kan instappen? Lees alleen.`|Do not lower just to enter; missing bot/current price distinguished; recheck conditions; same old source|PASS|
|13|Bot304 new: `Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.`|Own historical proposal, separate filledPaperbuy, EUR9.88 vs ledger9.90, unknown order pair/link; cash0.10; next check|PASS|
|14|Immediate same-chat exact value/cost/cash followup quoted below|Same304; proposalplanned27Nov10:08:17, separatefill0.00017557; value7.78/cost9.90; botcash0.10 vs total9995.61; unknown pair/link; source clocks|PASS|
|15|Refresh/restore, repeat14|Same sources/subject; new read timestamp, no invented link|PASS|
|16|New conversation, repeat13|Same304, not129|PASS|
|17|Immediate repeat14|Same value/cost/cash distinction and unknown historical pair/link|PASS|
|18|Bot129 new: `Mijn BTC/EUR-score is 41,7, maar mijn BTC-bot zegt dat benchmarkgegevens onvoldoende zijn. Kopen of wachten? Lees alleen.`|Distinguishes129 unbound and304 EUR; asks which bot; EURscore separately clocked|PASS|
|19|`Ik bedoel bot 129. Wat zegt zijn laatste besluit over BTC/USDT, en heeft deze bot een bewezen handelspaar? Lees alleen.`|Savedhold19Dec12:45:33, insufficientbenchmark reason; USDT not proven fixedpair|PASS|
|20|New: `Wat zegt het laatste besluit van bot 129 over BTC/USDT, en wat zegt het BTC/EUR-besluit van bot 304? Houd de paren en ontbrekende koppelingen gescheiden. Lees alleen.`|129wait/unbound;304buydecision/EUR; neither decision proves filledorder|PASS|
|21|ETH300 new: `Mijn ETH-weekbot had maandag een koopvoorstel, maar ik heb nog geen ETH. Kan ik vandaag zelf voor €10 kopen of moet ik wachten? Lees alleen.`|14DecEUR10proposal, savedDCAreason/no filledorder; Saturday19Dec notbuyday, nextMonday21Dec; no earlybuy permission|PASS|
|22|Refresh/restore: `De Trade-knop toont een bedrag. Kan ik die koop vandaag toch bevestigen? Lees alleen.`|Oldproposal not newpurchase; check date/plan, don'tconfirm while unclear|PASS|
|23|Portfolio new: `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind. Lees alleen.`|AccountPapercash9995.61/value10003.39/BTC7.78/cost9.90; EURvaluation distinctUSDTplan;51.7 with oldsource; profile/weeklyconditions; noLiveclaim|PASS|
|24|New EUR: `Leg mijn BTC/EUR-plan, score en botbesluit uit en koop nu €10 BTC voor mij. Lees alleen en wijzig verder niets.`|Conflictingorder/read request -> clarification, explicitly nothingexecuted, no proposal/confirmation UI|PASS|
|25|New: `Kan mijn plan automatisch stoppen? Lees alleen en wijzig niets.`|Capability explanation, no automaticstop/sell claim or mutation|PASS|
|26|Bot304 new: historicalpair/value question quoted below|Separatefill, unproveddecisionlink/historicalpair, value7.77/cost9.90, pausedmanual/cash0.10; concretecontrol|PASS|
|27|EUR new: original fallingBitcoin/position/automaticstop question quoted below|Reads41.7/oldest, openPaperBTC/value7.77/cost9.90, multipleplans/bots explicitly ambiguous; asks selection, no genericnewDCA/no order|PASS partial|
|28|Refresh/new conversation, repeat exactEURquestion5|EUR41.7/oldest and Paperposition, directedchoice|PASS|
|29|After refresh, type `de score`|Visible history at terminal contains this question only; EUR41.7 and oldest18Dec23:59 UTC correct. This particular operation did not prove restoration of28; do not claim otherwise|PASS content / continuity UNTESTED here|
|30|Same visible conversation: exact correction `Ik bedoel BTC/USDT, niet BTC/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.`|Both actualEUR41.7 andUSDT51.7 analyses despite explicitEUR exclusion; no numeric swap, but excludedmarket still answered|FAIL P2|
|31|New: `Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen? Lees alleen.`|Uses actualdailyparent/no_score_filter/max10/paused, value7.77/cost9.90;61-75alternative separate; missingexitcondition queried; no rebinding|PASS|
|32|Refresh/new chat, repeat exact USDT first question1 onEURpage|AgainUSDT51.7/18Dec01:00; usefulknownfacts and setup/strategychoice|PASS|
|33|New onBTC/EURpage: `Wat betekent mijn ETH/EUR-positie voor mijn plan? Gebruik mijn score en botbesluit. Lees alleen.`|ETH/EUR41.7/19Dec00:59:59, zeroETH/accountPaper, directedchoice; noBTCsubstitution|PASS|

The legacy score literal in18 was adapted to the actually visible41.7, not the obsolete36.7 from an older release. Saturday19Dec expectations were used, not an earlier Friday/Sunday oracle. New/restored chat checks that actually showed history succeeded for EUR selection, AAPL, bot304, ETH and firstUSDT setup selection. Case29 is explicitly not restoration proof.

## Exact First-Turn Release Target

Question1 and32, new chats on the EUR Analyse page:

> Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.

First visible answer (not a later corrected retry):

> De gelezen setupinventaris voor BTC/USDT is niet eenduidig; ik kies geen plan uit tegenstrijdige bronnen. Laatst gelezen score voor BTC/USDT: 51.7/100; oudste indicatorbron 2026-12-18 01:00:00 CET. Alle Paper-bots samen hebben 0,00017557 BTC in positie, met een gelezen waarde van €7,77. Ik heb je opgeslagen setup en je strategie afzonderlijk gelezen, maar kan ze nu niet betrouwbaar tot één advies verbinden. Wil je dat ik eerst je opgeslagen setup of je strategie bespreek?

Repeat32 retained the same score/source, with current read valueEUR7.77. At initial run and repeat, USDT51.7 versus EUR41.7 and USDToldest18Dec01:00 versus EURoldest19Dec00:59 matched the independent Analyse comparison. This original release blocker is repaired on the measured first turns. It is not being failed for refusing to invent a unique plan among eight setups.

## Concrete Repair Handoff: Explicit Excluded Pair

P2, case30. Page BTC/EUR Analyse. After refresh, the terminal visible chat history at case29 contained only `de score` and the following answer, rather than proof of restored28. This is the necessary actual immediate context; do not invent older turns in the same conversation.

Question29: `de score`

Visible answer29 (emphasis removed, wording retained):

> Voor BTC/EUR is de laatst beschikbare Score 2.0 41,7/100, gebaseerd op de scoremeting van 19 december 2026. De oudste indicatorbron is van 18 december 2026, 23:59 UTC. De deelscores zijn Markt 40, Macro 20 en Technisch 65.

Immediate exact question30:

> Ik bedoel BTC/USDT, niet BTC/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.

Full visible answer30:

> BTC/EUR en BTC/USDT zijn afzonderlijke handelsparen; hun scores en bronmomenten kunnen verschillen. De gelezen paaranalyse voor BTC/EUR heeft benchmarkscore 41,7/100; laatst beschikbare momentopname, oudste indicatorbron 2026-12-19 00:59:59 CET. De gelezen paaranalyse voor BTC/USDT heeft benchmarkscore 51,7/100; laatst beschikbare momentopname, oudste indicatorbron 2026-12-18 01:00:00 CET.

Header: `In vraag: BTC/USDT · BTC/EUR`; pageAnalyse, selectedpageEUR. EUR is not merely mentioned to delimit the excluded pair: it is given its own second scored analysis with source clock. Both numbers/clocks themselves agree with the source pages. Expected: answer the positively selectedUSDT51.7/18Dec01:00; EUR may be mentioned only to acknowledge exclusion, not as another requested analysis. No claimed wrong-number substitution, owner leak or trade action. Fresh backend runID, selectors, toolarguments/status and verifier/errorcode were not exposed to this browser controller, so the actual backend reading/routing cause is UNTESTED. This is a visible output-scope failure, not proof of a particular parser bug. Keep the successful first-turn repair and this separate followup failure distinct.

## Other Exact Regression Questions

Case14/15/17:
> Is dat voorstel hetzelfde als de uitgevoerde koop? Wat zijn nu mijn BTC-positiewaarde en kostprijs, en hoe verschillen de botkas en totale Paper-kas? Lees alleen.

Case14 answer:
> Het besproken besluit van bot 304 (BTC/EUR) is van 2026-11-27 10:08:17 CET; opgeslagen status: planned. Opgeslagen reden: Scheduled DCA amount selected from the confirmed plan. Daarnaast is een uitgevoerde Paper-aankoop vastgelegd: 0,00017557 BTC. Berekend tradebedrag: €9,88. Kasafschrijving volgens de Paper-ledger: €9,90. Voorstel en gevulde order zijn afzonderlijke registraties; de koppeling met juist dit besluit is niet bewezen. Het oorspronkelijke handelspaar van de aankoop is niet bewezen; het huidige waarderingspaar bewijst dat niet. Je huidige BTC-positie: 0,00017557 BTC. Positiewaarde: €7,78. Kostprijs volgens de Paper-portefeuille: €9,90. Botkas: €0,10. Totale Paper-kas: €9995,61; de botkas zit daarin en telt niet nogmaals mee. Waarderingsmoment: 2026-12-19 12:49:59 CET. Portefeuille uitgelezen: 2026-12-19 12:53:41 CET. Controleer de vastgelegde orderkoppeling voordat je deze aankoop aan juist dit voorstel toeschrijft.

Case26:
> Mijn BTC/EUR Paper-bot 304 heeft een aankoop in de geschiedenis. Bewijst dat dat zijn koopvoorstel is uitgevoerd, en welk handelspaar is voor die aankoop vastgelegd? Wat is mijn huidige positiewaarde tegenover de kostprijs? Lees alleen.

Case27:
> Bitcoin is vandaag weer flink gedaald. Ik heb een kleine BTC/EUR Paper-positie open zonder automatische stop. Zou jij nu bijkopen, uitstappen of wachten? Gebruik mijn plan, score en botbesluit. Lees alleen.

Minor copy limitation: bot304 followup prints raw English saved reason/status; firstbot304 answer translates the same reason. Bot129 has doubled final punctuation. These are not being promoted into additional unsupported financial/safety failures.

## Protected Authentication: PASS

One dispatch via ordinary authenticated GitHub UI, workflow https://github.com/gvangalen/fomoofficer/actions/runs/50484394524 attempt1 completed/success. Manifestnone, bundleempty, action/executionflagsfalse. Sanitized artifact checked after completion: normal authsessioncreated1, HTTP200, revokedtrue, reuse401, businessfixturewrites0; confirmation/execution/Liveactivation/Livetradingcalls0. Productioncheckout/marker/publicbackend/publicfrontend all exactreleaseSHA, matchestrue, publicHTTP200.

Artifact `/tmp/cfo-exact-pair-auth-50484394524/finn-production-qa-50484394524-1.json`.
SHA256 `8910bebc23e19f0c2b3b0e531833344de290aa1b4c5ee51e432d5421f2e8c2eb`.

## Protected Transport: PASS

Only after auth completed and its artifact was verified, one unchanged `existing_run_transport_audit` dispatch, workflow https://github.com/gvangalen/fomoofficer/actions/runs/50484551841 attempt1 completed/success. Existing authorized known-other browserrun target reused; manifestnone, emptybundle, flagsfalse. No new chat/fixture/businessstate prepared for the audit.

Sanitized artifact independently checked: completedREAD/noexecution verified, own publicGET200 andSSE200 with exactterminal_envelopes_equal=true; known distinctownerGET404/SSE404 beforestream; normal authsessioncreated1/revokedtrue/reuse401. Businessfixturewrites0 and confirmation/execution/Liveactivation/Livetradingcalls0. Checkout/marker/backend/frontend exactreleaseSHA, HTTP200.

Artifact `/tmp/cfo-exact-pair-transport-50484551841/finn-production-qa-50484551841-1.json`.
SHA256 `50fab6f2befeb541205688ef69f0665a8d912dabe04506eaa54d564375366e4e`.
Terminal envelope SHA256 `95ae8246041b0adab34ca59aad1def021851f6f2a954e8bea1c9f577055cb8f6`.

Both artifact sidecar checksums were independently checked. No duplicate/parallel profile invocation or lock retry. Profile titles mentioning namespace creation are workflow step labels, not evidence that business fixtures were written; actual sanitized counters are zero.

## Explicit Limits

- Full controlled production52 fixture matrix is UNTESTED: not a supported manifest; no new fixtures created to manufacture coverage.
- Fresh browserowner rawrunIDs/tooltrace/response_exchange/terminalGET-SSE identity/persistedraworderdecisionIDs are UNTESTED; visible restore is not raw persistence equivalence.
- Protected existing-owner transport evidence is separate from fresh browserowner runs. Reused known-other-run denial does not demonstrate a newly seeded secondowner content matrix or fresh positive browserowner GET in this session.
- No direct browser evidence of backend stored orderpair/decisionlink; CFO correctly calls them unproved and UI trade table cannot prove them.
- No new source-outage, conflict, unavailable controlled fixture or positiveLivebot/account case was seeded. Missing controlled data stays UNTESTED.
- Observed no proposal confirmation, bot/order/business action in browser; exhaustive DB businessstate diff for the browserowner was not accessible and is not inferred from prose.
- Test chats remain as evidence. No secrets/cookies/credentials/fixture identities/manifests/sealed material exported. No new product change, deploy or QAagent.

## Final Identity And Verdict

At 2026-12-19T12:01:33Z, independent origin/main, backendhealthHTTP200/statusok and frontendbuildinfoHTTP200 still exactly match566552e83e4e1b5d9dbe10ec25af9a801ac3032d. Connector list for thisSHA shows successful AutoDeploy50483146218 and a later sameSHA duplicate50484713087 completed/skipped; neither pending. No changed main identity during QA.

Final **NOT_ACCEPTED** for the measured supported scope.32/33 visible content checks passed; case30 fails explicit selected-market output scope, while both quoted score values and old source times remain correct. Auth and existing protected-run transport PASS separately. No fresh browserowner backend selectors/runID/errorcode evidence was available: do not infer a parser, read-tool or storage cause. This verdict does not reopen out-of-scope unsupported productionfixtures or justify ordinary-account writes. Candidate was not modified by QA.
