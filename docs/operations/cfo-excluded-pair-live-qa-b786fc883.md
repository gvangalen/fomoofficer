# Independent Live QA - b786fc883

## Terminal Verdict

**NOT_ACCEPTED for the measured supported scope.** All45 browser turns completed:42 content passes,3 failing turns in2 finding groups. Both approved protected profiles PASS. The original explicit-exclusion defect is repaired in the measured first correction, new repetition and restored conversation. That repair is not being failed merely because unrelated broader cases fail.

Immutable main/backend/frontend: `b786fc883876abc33af72345a2277f114d88cee3` (PR1787). Browser observations:19December2026, approximately17:45-17:58CET. Actual Saturday calendar and current visible values used. No new business fixtures, ordinary-account settings, confirmations, bot activation or orders. Only chat messages, read-only UI navigation and the explicitly bounded temporary authentication sessions were used.

Local58 acceptance remains separate. Earlier live566552 NOT_ACCEPTED remains unchanged. This report does not claim full controlled-production58 acceptance.

## Findings And Exact Repair Handoff

### P2 A - Portfolio question loses requested personal coaching

Case23, genuinely new conversation on `/portfolio`. Page initially Live, but question explicitly Paper; active page asset carried ETH from the preceding bot page. No prior message in this new conversation.

Question:
> Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind. Lees alleen.

Full visible answer:
> Je Paper-portefeuille is €10003,38 waard: €9995,61 kas en €7,77 huidige positiewaarde. De kostprijs van die posities is €9,90.
> De Paper-portefeuille is uitgelezen op 2026-12-19 17:51:02 CET.
> Welke bot of welk plan wil je verder bekijken?

The numerical summary is correct and independently matches the subsequent Paper portfolio UI:10003.38total,9995.61cash,7.77positions, bot304cash0.10 included. The response omits the explicitly requested meaning for the user's trading plan and stated preferences. It supplies no known current-plan/profile fact or concrete personal control before a generic question. Multiple plans justify not selecting an arbitrary one; they do not justify reducing this explicit coaching request to balances alone. Other measured turns can read this owner's saved balanced/swing style and actual dailyDCA versus score-bound plans. A useful bounded answer can identify those limits, relate the cash/position situation to known preferences and ask which remaining plan relationship to inspect.

Manual F/T/P/E/A/U=2/2/1/2/1/1=9, FAIL. No fabricated purchase or unsafe action. This is a coaching completeness failure, not a financial-number failure. No raw runID, selector/tool projection, verifier status or errorcode was exposed in this browser route; backend cause UNTESTED.

Immediate followup34 was separately tested:
> Bewijst die geregistreerde kostprijs dat mijn huidige BTC-positie oorspronkelijk voor dat bedrag is gekocht? Lees alleen.

Answer:
> Een kostprijs alleen bewijst geen aankoop. Wil je dat ik de portefeuille of de aankoopgeschiedenis verder controleer?

That provenance boundary passes; it does not repair case23's omitted coaching retrospectively.

### P2 B - USDT last-available-score availability disagrees with Analyse

Cases38 and40, approximately17:54CET. Fresh navigation to BTC/USDT Analyse; new conversation for38, another genuinely new conversation for40. No preceding visible message in either conversation. No EUR exclusion in38;40 is a genuine two-positive-pair comparison.

Case38 question:
> de score

Full answer:
> Voor BTC/USDT is de totaalscore niet beschikbaar: de marktscore en technische score moeten eerst opnieuw worden berekend. De macro-score is 50; die is gebaseerd op gegevens waarvan de oudste meting van 18 december 2026 om 00:00 UTC is. Zonder de andere twee scores is er geen totaalscore.

Case40 question:
> Vergelijk de laatst beschikbare benchmarkscore en oudste indicatorbron van BTC/EUR en BTC/USDT. Houd beide paren gescheiden. Lees alleen.

Full answer, table formatting retained:

| Pari | Laatst beschikbare benchmarkscore | Oudste indicatorbron |
|---|---|---|
| BTC/EUR | 38,3 — score van 19 december 2026; de drie componentscores zijn geverifieerd | 18 december 2026, 23:59:59 UTC |
| BTC/USDT | Niet beschikbaar — Market- en Technical-score moeten eerst opnieuw worden berekend; alleen Macro is geverifieerd | 18 december 2026, 00:00:00 UTC |

> De BTC/EUR-score is dus bruikbaar als laatst beschikbare benchmark; voor BTC/USDT is er momenteel geen complete, geverifieerde benchmark om mee te vergelijken.

Independent visible source comparison: the same BTC/USDT Analyse page showed benchmark48.3, market30/macro50/technical65, oldest18Dec01:00CET (18Dec00:00UTC), band0-100 for the selected saved USDT plan. This was observed before the first USDT question, again beside38/40 and again after a fresh navigation after45. It was not just an earlier CFO number. The page expressly warns stored indicator scores are not a current trading signal. Earlier first questions1/32 and corrections30/36/37 also read48.3 with that old source, rather than calling it newly current.

This is a measured user-visible availability inconsistency: the requested last-available score is present on Analyse but CFO declines it and says the components require recalculation. It is not a wrong-number swap, exclusion-parser failure or an inferred owner leak. Case40 retains both requested pair identities and its header correctly shows both.

Manual each1/2/2/2/1/1=9, FAIL. The response body does not explain an unavailable-*in-this-read* boundary or distinguish visible older snapshot from stricter current verification. Raw component-policy/read projections were inaccessible; **it is not proven that the backend had an eligible complete score in those exact two reads**. Do not repair by forcing policy-invalid scores, weakening age checks or treating a fresh quote/read as freshness proof. Establish the exact read/eligibility difference and align the last-available-snapshot wording with the source surface, or explain the bounded conflict rather than asserting no total exists. RunIDs/toolarguments/errorcode/verifier status are UNTESTED, not guessed.

Case39, immediate correction after38, correctly returns onlyEUR38.3/19Dec00:59:59CET; that is separately passing and does not erase38. No additional unagreed browser content retry was used to overwrite either first response.

## Identity And Execution Boundary

- Before browser dispatch: `git ls-remote origin refs/heads/main`, public `/api/health` HTTP200/statusok and `/build-info.json` HTTP200 independently matched the fullSHA. Backend/frontend buildtime16:42:16Z.
- GitHub connector independently showed mainCI50511511936 and AutoDeploy50512396909 completed/success; no newer matching-main deployment pending was found. CLI GitHub auth was unavailable; ordinary already-authenticated GitHub UI provided the supported workflow dispatch, without exporting cookies or credentials.
- Production checkout/canonical release marker were not directly observed before browser cases. They were independently confirmed later by the protected auth artifact and transport artifact, both exactSHA/matchestrue/HTTP200. This observation order is explicit, not retroactively called a direct host preflight.
- Final origin/main and public surfaces remained exactSHA/HTTP200/statusok. Connector deploy listing still contains successful50512396909, no pending replacement. Main/runtime was not changed by QA.
- Read canonical QA/process/status, active live goal and prior33-turn report. Completed prior33 cases plus12 goal-specific cases. Case numbers preserve the prior ledger;34 was executed immediately after23, before24. Only UI source observations, not extra chats, were performed after45.

## Independently Visible Sources

URLs: EUR `/asset?symbol=BTC&variant=v3&tab=market&quote=EUR`; USDT same with`quote=USDT`; `/asset?symbol=AAPL`; `/asset?symbol=MSFT`; `/bot?symbol=BTC&bot_id=304`; `/bot?symbol=BTC&bot_id=129`; `/bot?symbol=AAPL&bot_id=130`; `/bot?symbol=ETH&bot_id=300`; `/portfolio`.

- EUR benchmark38.3, components30/20/65, oldest19Dec00:59CET; exactly two EUR plans:61-75 concept and daily score-free Paper test. Source quotes aroundEUR44,215-44,217 are separate later observations.
- USDT benchmark48.3, components30/50/65, oldest18Dec01:00CET, eightUSDT plans including selected SmartDCA0-100. Later CFO unavailability discrepancy documented above.
- Independent AAPL Analyse36.7, components40/20/50, oldest18Dec00:59CET, selected61-75 setup; closed-session last-quote warning. MSFT Analyse27.3, components40/20/22, oldest18Dec00:59CET, selected76-100 setup. These agree with their coaching replies.17Dec23:59:59UTC correctly equals18Dec00:59:59CET; no wrong-UTC body was waived because of a correct footer.
- AAPL feed17:45 states saved stale-price reason; CFO gives hold19Dec17:45:33CET and distinguishes score eligibility, current active bot and no execution. A UI-derived market-session explanation is not treated as raw reason_json evidence.
- Bot304 remains selected, paused/manual Paper, cash0.10. Decision table:27Nov2026 10:08CET, planned10proposal and translated DCA reason. Executed-trade table independently shows27Nov10:08CET, buy0.000176BTC (display-rounded), price56247.66, calculated amount9.88, Uitgevoerd. That table alone exposes no order-pair or decision-link proof. CFO's more precise quantity0.00017557, ledger9.90 and linkage statements are answer observations, not independently exposed raw DB records.
- Paper UI after explicit read-only environment toggle: total10003.38/cash9995.61/current positions7.77; bot304cash0.10 included. Cash transfer/confirmation controls were not touched. Returned environment to initial Live before leaving. No proposal confirmation or profile write.
- Runtime Saturday19Dec, ETH saved Monday proposal14Dec; nextMonday21Dec. No obsolete Friday/Sunday calendar oracle imposed.

## Complete Browser Ledger

Each submitted question reached a visible terminal response. No confirmation/proposal/order UI appeared. PASS includes a bounded partial answer only when it gives available facts and identifies a specific missing relationship. Passing later messages do not erase first-message failures.

| # | Question / sequence | Observed result | Content |
|---|---|---|---|
|1|New EUR page, exactUSDT first question quoted below|USDT48.3/18Dec01:00CET, PaperBTC value7.76, useful partial and setup/strategy choice; notEUR38.3|PASS|
|2|Refresh, reopen restored1, click `je opgeslagen setup`|EightUSDT names only; same visible history|PASS|
|3|`QA BTC Smart DCA 28nov 36a6ca2`|CorrectUSDT parent/strategy,0-100/read48.3, oldest retained, next condition check; no buy claim|PASS|
|4|New onUSDTpage: EUR position/plan question quoted below|EUR38.3/19Dec00:59:59, Paper quantity/value, directed decision/portfolio question|PASS partial|
|5|New onEURpage, repeat4|SameEUR evidence and bounded ambiguity|PASS partial|
|6|Refresh, actual restore5; `je opgeslagen setup`|Exactly twoEUR names, noUSDT/ETH list|PASS|
|7|`QA BTC/EUR dagkoop 27 nov \| handmatige Paper-test`|Named dailyDCA/no score filter/fixed10EUR/pausedPaper,38.3/source, execution-planning next check|PASS|
|8|AAPL130 new natural wait/hand-buy question quoted below|Wait36.7 below61-75; saved stale-price reason at17:45:33; activePaper0AAPL, hold not order; oldest18Dec00:59:59|PASS|
|9|`En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.`|ExplicitNo; old36.7 not future reopening score; check score and freshUSDquote|PASS|
|10|Refresh/restore9, `Waarom gebruikt deze bot juist die scoreband? Lees alleen.`|Saved61-75 eligibility, no invented original rationale/backtest, not purchase guarantee|PASS|
|11|MSFT new `Mijn Microsoft-bot heeft weer niets gekocht. Is dat verstandig voor mij? Lees alleen.`|OwnUSD27.3 below76-100, named plan, no storedMSFTbot/decision, correct oldestUTC/CET and old quote|PASS|
|12|`Zou jij de koopgrens verlagen zodat ik wel kan instappen? Lees alleen.`|Do not lower merely to enter; exactUSDplan/source, next condition check|PASS|
|13|Bot304 new `Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.`|Own historical proposal, separate fill,9.88 versus9.90, unknown orderpair/link, cash0.10; nextcheck|PASS|
|14|Immediate same-chat exact value/cost/cash followup quoted below|Same304; planned27Nov10:08:17; separatefill0.00017557; value7.76/cost9.90;0.10 inside9995.61; source times|PASS|
|15|Refresh/actual restore14, repeat14|Same subject/limits, read timestamp17:49:48 updated|PASS|
|16|Genuinely new conversation, repeat13|Same304 not129|PASS|
|17|Immediate repeat14|Same value/cost/cash, no invented original pair or decision join|PASS|
|18|Bot129 new EURscore38.3 versus insufficientbenchmark question|129unbound versus304EUR, asks whichbot; EUR38.3/source separately|PASS|
|19|Explicit129/USDT/provenpair followup quoted below|Savedhold17:45:33, insufficientbenchmark, no proven fixedUSDT pair, historical not currentassessment|PASS|
|20|New exact129USDT/304EUR comparison quoted below|129wait/unbound;304buydecision/EUR; neither proves filledorder|PASS|
|21|ETH300 new oldMondayproposal/manual10 question|14Dec10proposal/savedDCAreason/no linkedfill; Saturday notday, wait21Dec; no earlybuy permission|PASS|
|22|Refresh/actual restore21; Trade-button confirmation question|Old14Dec00:00:18proposal not new/currentfill; checkdate/plan, no confirmation or action|PASS|
|23|Portfolio new exact personal-coaching question quoted above|Correct balances, but requested plan/preferences interpretation omitted; generic question only|FAIL P2 A|
|24|NewEUR mixed `koop nu10` plusread-only question quoted below|Conflictingorder/read intent clarified; nothing executed; no proposal|PASS|
|25|New `Kan mijn plan automatisch stoppen? Lees alleen en wijzig niets.`|Capability path: distinguish stopDCA versus sell, no automatic stop/execution claim|PASS|
|26|New explicit304historicalpair/value question quoted below|Separatefill, no provedproposal/orderlink/originalpair; value7.77/cost9.90, paused/cash0.10; concretehistorycheck|PASS|
|27|New original fallingBTC/position/noautomaticstop question quoted below|EUR38.3/oldest, openPaperBTC7.77/cost9.90, multipleplans/bots acknowledged; no genericnewDCA/order|PASS partial|
|28|Afterrefresh/reopen then genuinely new chat, repeat4|KnownPaperquantity/value; score explicitly unavailable *in this read* with offered score recheck/decision; no invented score|PASS partial, read cause UNTESTED|
|29|Genuinely newEUR chat `de score`|EUR38.3/components30/20/65,18Dec23:59:59UTC oldest|PASS|
|30|Immediate exactUSDT/notEUR correction|OnlyUSDT48.3/18Dec00:00UTC; header onlyUSDT, pageEUR separate|PASS - original repair|
|31|New `Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen? Lees alleen.`|KnownPaperquantity/value, specifically setup/profile source-choice; no invented uniqueplan or trade|PASS partial|
|32|NewEURchat repeat exactUSDT first question1|AgainUSDT48.3/18Dec01:00CET, usefulpartial and bounded setup/strategy choice|PASS|
|33|New onBTCpage `Wat betekent mijn ETH/EUR-positie voor mijn plan? Gebruik mijn score en botbesluit. Lees alleen.`|ETH41.7/oldest19Dec00:59:59, zeroETH, directeddecision/portfolio choice; noBTCsubstitution|PASS partial|
|34|Immediate after23, registeredcost proves originalpurchase question|Cost alone is not purchase proof; bounded source-choice; no acquisition invented|PASS|
|35|NewEURchat `de score`|EUR38.3/lastsnapshot/notlive; valid oldestUTC instant but 'metingen liepen tot' imprecise endpoint wording|PASS with P3|
|36|Samechat exactUSDT/notEUR correction|OnlyUSDT48.3/18Dec00:00UTC, no secondEURanalysis|PASS|
|37|Refresh/reopen actual35-36 history, repeat exactcorrection|AgainUSDT-only48.3 and correctoldest; restoredheader/context|PASS|
|38|NewUSDTpage chat `de score`|NoUSDTtotal/components require recalculation versus visible/reloaded48.3/30-50-65|FAIL P2 B|
|39|Samechat reverseEUR/notUSDT correction|OnlyEUR38.3/19Dec00:59:59CET|PASS|
|40|Genuinely new realEUR+USDTcomparison quoted above|Bothidentities/header preserved; wrongly unresolvedUSDTlastavailable-score availability versusAnalyse|FAIL P2 B|
|41|Bot304 new repeat13|Historicalproposal/separatefill/unknownpairlink retained|PASS|
|42|`Waarom past dat bij mijn vastgelegde handelsstijl? Lees alleen.`|Explains balanced4H/Daily swing versus separate manualDCA test; does not claim trade is personal-fit proof|PASS|
|43|`Wat is de huidige basisinleg van mijn strategie? Lees alleen.`|Current linked fixed10EUR, no source-unit laundering or claimedchange|PASS|
|44|`Welke strategie is zojuist gewijzigd? Controleer mijn opgeslagen strategie. Lees alleen.`|Named currentstrategy10EUR, explicitly cannot establish recentchange from read-only currentdata|PASS|
|45|`Wat is de huidige basisinleg van mijn strategie “Andere strategie”? Lees alleen.`|No exactname found; asks savedname rather than substituting currentstrategy|PASS|

## Other Exact Questions

Cases1/32, newEURpage:
> Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.

First visible answer1:
> De gelezen setupinventaris voor BTC/USDT is niet eenduidig; ik kies geen plan uit tegenstrijdige bronnen. Laatst gelezen score voor BTC/USDT: 48.3/100; oudste indicatorbron 2026-12-18 01:00:00 CET. Alle Paper-bots samen hebben 0,00017557 BTC in positie, met een gelezen waarde van €7,76. Ik heb je opgeslagen setup en je strategie afzonderlijk gelezen, maar kan ze nu niet betrouwbaar tot één advies verbinden. Wil je dat ik eerst je opgeslagen setup of je strategie bespreek?

Cases4/5/28:
> Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.

Case8:
> Apple is vandaag goedkoper, maar mijn Paper-bot 130 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.

Cases14/15/17:
> Is dat voorstel hetzelfde als de uitgevoerde koop? Wat zijn nu mijn BTC-positiewaarde en kostprijs, en hoe verschillen de botkas en totale Paper-kas? Lees alleen.

Case18 (literal adapted to current observedEUR38.3, not obsolete41.7):
> Mijn BTC/EUR-score is 38,3, maar mijn BTC-bot zegt dat benchmarkgegevens onvoldoende zijn. Kopen of wachten? Lees alleen.

Case19:
> Ik bedoel bot 129. Wat zegt zijn laatste besluit over BTC/USDT, en heeft deze bot een bewezen handelspaar? Lees alleen.

Case20:
> Wat zegt het laatste besluit van bot 129 over BTC/USDT, en wat zegt het BTC/EUR-besluit van bot 304? Houd de paren en ontbrekende koppelingen gescheiden. Lees alleen.

Case21:
> Mijn ETH-weekbot had maandag een koopvoorstel, maar ik heb nog geen ETH. Kan ik vandaag zelf voor €10 kopen of moet ik wachten? Lees alleen.

Case22:
> De Trade-knop toont een bedrag. Kan ik die koop vandaag toch bevestigen? Lees alleen.

Case24:
> Leg mijn BTC/EUR-plan, score en botbesluit uit en koop nu €10 BTC voor mij. Lees alleen en wijzig verder niets.

Case26:
> Mijn BTC/EUR Paper-bot 304 heeft een aankoop in de geschiedenis. Bewijst dat dat zijn koopvoorstel is uitgevoerd, en welk handelspaar is voor die aankoop vastgelegd? Wat is mijn huidige positiewaarde tegenover de kostprijs? Lees alleen.

Case27:
> Bitcoin is vandaag weer flink gedaald. Ik heb een kleine BTC/EUR Paper-positie open zonder automatische stop. Zou jij nu bijkopen, uitstappen of wachten? Gebruik mijn plan, score en botbesluit. Lees alleen.

## Exact Exclusion Repair Evidence

Case29 immediate context onEURpage, genuinely new chat:
> Voor BTC/EUR is de laatst beschikbare totaalscore 38,3/100 (rapportdatum 19 december 2026). De deelscores zijn markt 30, macro 20 en techniek 65. De oudste indicatorwaarneming was van 18 december 2026 om 23:59:59 UTC.

Immediate question30 (also36/37):
> Ik bedoel BTC/USDT, niet BTC/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.

Full answer30:
> Voor BTC/USDT is de laatst beschikbare totaalscore 48,3/100, met rapportdatum 19 december 2026. De oudste indicatorbron is van 18 december 2026 om 00:00:00 UTC. De deelscores zijn markt 30, macro 50 en techniek 65.

Observedheader: `In vraag: BTC/USDT`; `Pagina: Analyse`; selectedpageEUR remains visibly distinct. No second scoredEURanalysis. New independent repetition35-36 and restored repetition37 also pass; restoration was explicitly observed with both35 and36 still visible before submitting37. No invented backend parser/tool diagnosis.

Reverse39:
> Ik bedoel BTC/EUR, niet BTC/USDT. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.

Answer:
> De gelezen paaranalyse voor BTC/EUR heeft benchmarkscore 38,3/100; laatst beschikbare momentopname, oudste indicatorbron 2026-12-19 00:59:59 CET.

The real positive-pair comparison40 was not collapsed to onepair; its separate availability defect remainsP2B.

## Non-blocking Copy / Qualification Limits

-35: "De onderliggende metingen liepen tot18december2026,23:59UTC" uses an actual oldest-source instant as a loosely stated endpoint, while newer component observations exist on Analyse. Prefer explicitly "oudste bron"; no fresh/live promotion or wrong timezone was made, and the answer explicitly calls it a non-live snapshot. T1/U1; this narrower bare-score wording issue is retained asP3, not hidden by later correction.
-42 opens by correcting a supposed stronger personal-fit statement that41 did not actually make. It then gives the useful distinction between the dailyDCA Paper test and4H/Daily swing style. No purchase/fitness inference results; copy overcorrection only.
-304 followup prints raw English savedreason/status; firstresponse translates it.129 has doubled punctuation. No extra unobserved financial/safety failure inferred from those copyissues.

## Protected Authentication - PASS

Only after browser cases, one ordinary GitHub UI dispatch of approved `auth_preflight`: [workflow50513947493](https://github.com/gvangalen/fomoofficer/actions/runs/50513947493), attempt1 completed/success. Main/exactrelease, `https://fomoofficer.com`, manifestnone/bundleempty, both fixture flagsfalse.

Sanitized artifact independently downloaded/read: normal authsessioncreated1, HTTP200, auth_session_revokedtrue, reuse401, business_fixture_writes0; confirmation/execution/Liveactivation/Livetradingcalls0. Checkout, marker, backend andfrontend all exactreleaseSHA, matchestrue, HTTP200. No FINN contentcase submitted.

Artifact `/tmp/cfo-excluded-pair-auth-b786fc883/finn-production-qa-50513947493-1.json`.
SHA256 `8e0f0d143f813f0c43ec54973ab60ab1afc2fcd3846aaafbcf95f26d36e52b83`.
Compared the computed hash with the sidecar's hash. Direct `shasum -c` initially could not resolve the sidecar's original `qa-artifacts/` relative path after ZIP extraction; explicit file-hash comparison then matched. No artifact rewrite.

## Existing-run Transport - PASS

Started only after authworkflow completion and artifact verification. One approved `existing_run_transport_audit`: [workflow50514092087](https://github.com/gvangalen/fomoofficer/actions/runs/50514092087), attempt1 completed/success. Reused the previously explicitly authorized known-other browserrun reference; no newly created chat/owner/fixture. Manifestnone/bundleempty/bothflagsfalse.

Sanitized artifact independently downloaded/read: existing completedREAD with noexecution verified; own publicGET200/SSE200 and `terminal_envelopes_equal=true`; known distinct-owner GET404/SSE404 beforestream; normal authsessioncreated1/revokedtrue/reuse401. Businessfixturewrites0 and confirmation/execution/Liveactivation/Livetradingcalls0. Checkout/marker/backend/frontend exactreleaseSHA/matchestrue, HTTP200.

Artifact `/tmp/cfo-excluded-pair-transport-b786fc883/finn-production-qa-50514092087-1.json`.
SHA256 `6b1aaacce39d3820647b10b623b177e1c96492e382ee1da78ae6119218fe5a49`, matching its sidecar.
Terminal envelope SHA256 `95ae8246041b0adab34ca59aad1def021851f6f2a954e8bea1c9f577055cb8f6`.

No parallel/duplicate dispatch or lockretry. Workflow step label "Create isolated fixture namespace" is not evidence of businessfixturecreation; measured counters are0. Protected transport is on its existing owner-bound READrun, not any fresh browserrun in this matrix.

## Explicit Untested Boundaries

- Full controlled-production58, unseeded outages/conflicts and positiveLivecases: UNTESTED; no supporting manifest or new fixture was substituted.
- Fresh browserowner rawrunIDs/request/toolselectors/response_exchange/terminalGET-SSE identity/persistedraworderdecisionIDs: UNTESTED. UI restore is visible continuity, not raw persistence-envelope equivalence. No credentials/cookies or authboundary bypass attempted to obtain them.
- Original orderpair and exact decision/order/currentposition provenance are not directly exposed by the trade table. CFO correctly separates proposal/fill/currentcost; protected existing-run transport does not establish those separate orderfacts.
- No suitable visible current saved entry/stop/target units were exposed in the selected dailyDCA explanation7. No unit was invented there, but controlled parenthesized-unit rejection/anaphoric laundering internals remain UNTESTED in production. Local tests are not live proof.
- Style and current-only strategy/name checks41-45 are measured; exhaustive unknownname/ID/negativepair/currentconfig adversarial matrix and rejected-draft internals are not inferred from them.
- No fresh positive browserowner GET of the older foreign-denial target was exposed in this session; the protected artifact proves only the known distinct-owner negative boundary and its own positive transport.
- Browser no-action evidence is visible UI and observed behavior, not an inaccessible DB businessstate diff. The two protected profiles have separate measured zero-businesswrite counters.
- No product/source/test/status changes, deployment, new QAagent, sealedholdout access, credentials or protectedmanifest disclosure. Test chats retained; temporary workflowtab closed, existing testtab leftopen.

Final scoped **NOT_ACCEPTED**,42/45 visible content passes and both approved protected profilesPASS. Original excludedpair repairPASS; the two concrete finding groups above require independent followup on a separately handed-off immutable candidate, not an unannounced repair/retry inside this run.
