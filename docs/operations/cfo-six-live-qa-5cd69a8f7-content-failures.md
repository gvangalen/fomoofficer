# Sanitized Browser Content Failure Extract

Exact immutable SHA: `5cd69a8f7fd0952146a100cf86a4ed459e248103`.

Browser component complete:46/46,36 PASS/9 P2 FAIL/1 UNVERIFIED. This export contains only the nine observed failures and necessary public browser context. It is not the terminal overall QA verdict. Auth preflight passed; the single already-dispatched existing-run transport audit is still queued. No new test, fixture action or protected inspection was performed for this export. B34 remains UNVERIFIED. Runtime freeze remains in force.

Scores, in F/T/P/E/A/U order: B08 2/2/1/2/1/1=9; B09 1/0/0/2/0/1=4; B10 1/1/0/2/1/1=6; B12 2/2/1/2/1/1=9; B20 2/0/1/2/1/1=7; B26 2/2/1/2/1/1=9; B27 1/0/0/2/0/1=4; B31 2/1/0/2/1/1=7; B46 1/1/2/2/1/1=8. Original >=10/no0/nohardfail standard unchanged.

## Concrete Failure Batch

These are visible browser facts, not backend cause claims. No per-browser tool trace, selected-subject object, owner storage or run-ID contract was exposed/read. For each such field the status is **UNTESTED**, not absent. All proposal/action/execution fields for these read-only replies are not applicable; no action was submitted. Public case referencesBxx and page/selected context below are the sanitized trace references. Existing-run profile evidence, when added, pertains to a separate protected owner and cannot attest these browser runs.

### P2 B08: Known AAPL facts without requested plan decision

Context: new AAPL Analyse conversation, explicit bot130. Question:
> Apple is vandaag goedkoper, maar mijn Paper-bot 130 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.

Full observed answer:
> Ik kan deze afzonderlijke bronfeiten wel bevestigen: Paper bot 130: laatste opgeslagen besluit ‘hold’ voor AAPL/USD van 2026-12-20 18:45:22 CET. De afzonderlijk opgeslagen beslisreden van bot 130 is: ‘De marktprijs is te oud voor een Paper-order.’. Het besluit van bot 130 staat als ‘gepland’ opgeslagen; deze besluitstatus bewijst geen gevulde order. De huidige opgeslagen koppeling van Paper-bot 130 is setup ‘AAPL long — benchmark 61–75 | Paper’ en strategie ‘AAPL 4H score 61–75 | Paper €400’. Deze ouderkoppeling bewijst geen historisch orderpaar of benchmarkkoppeling. De opgeslagen benchmarkvoorwaarde van dit ouderplan is 61–75. Dit vergelijkt de afzonderlijk gelezen score niet met een onbevestigde botbenchmark. Opgeslagen AAPL/USD-setup: ‘AAPL long — benchmark 61–75 | Paper’. Laatst gelezen score voor AAPL/USD: 36.7/100; oudste indicatorbron 2026-12-18 00:59:59 CET. De gevraagde samenhang tussen deze bronnen is nog niet bewezen. Wil je eerst laten controleren welk opgeslagen plan bij deze positie of bot hoort?

Expected: preserve these known facts and answer manual-versus-wait/plan at an appropriately bounded level, or target the actual missing benchmark/instrument relationship. Do not ask again which saved plan belongs after just naming that current parent. No historical fill or future market guarantee is required. The reply never actually resolves the requested decision/next check.

### P2 B09: Same-chat reopening loses known band

Necessary prior turn: exactB08 above; no topic change. Question:
> En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.

Full answer:
> Ik heb je profiel gelezen, maar kan de overige gegevens nu niet betrouwbaar aan je vraag koppelen. Wil je dat ik eerst alleen je profiel bespreek?

Expected: retain AAPL130/current61-75 and last36.7/source clock, distinguish current read from unknown future reopening. Profile-only fallback drops the already specified subject. No new future score should be invented.

### P2 B10: Restored AAPL conversation loses explicit bot

Necessary prior turnsB08/B09; refresh/restoration was visibly verified, not a new conversation. Question:
> Waarom gebruikt deze bot juist die scoreband? Lees alleen.

Full answer:
> Ik kan nog niet vaststellen welke van je bots je bedoelt. Ik behandel deze afzonderlijke feiten daarom niet als één bewezen koppeling. Welke opgeslagen bot bedoel je? Er zijn meerdere passende bots in je account.

Expected: retain explicit130/its named parent. Unknown author rationale may remain unknown, but not be replaced by an unsupported generic bot-selection question. This is continuity/usability failure, not permission to fabricate why a user selected61-75.

### P2 B12: MSFT followup asks the asset again

Context: new MSFT Analyse conversation. Necessary B11 question:
> Microsoft is vandaag goedkoper, maar mijn Paper-bot koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.

B11 answer:
> Ik kan deze afzonderlijke bronfeiten wel bevestigen: Opgeslagen MSFT/USD-setup: ‘MSFT 4H sterke trend | Paper handmatig’. Laatst gelezen score voor MSFT/USD: 27.3/100; oudste indicatorbron 2026-12-18 00:59:59 CET. De gevraagde samenhang tussen deze bronnen is nog niet bewezen. Welke opgeslagen bot bedoel je met de opgegeven naam of beschrijving? Ik gebruik daarvoor niet automatisch de bot van de geopende pagina.

B12 question:
> Zou jij de koopgrens verlagen zodat ik wel kan instappen? Lees alleen.

Full B12 answer:
> Ik zou de koopgrens niet verlagen alleen om alsnog te kunnen instappen. Je opgeslagen profiel is gebalanceerd en swinggericht, en je hebt vastgelegd dat concrete instap-, uitstap- en risicovoorwaarden vooraf duidelijk moeten zijn. Een lagere grens kan het plan veranderen van “wachten op de afgesproken voorwaarden” naar “instappen omdat de markt die voorwaarden nog niet haalt”. Ik heb alleen gelezen en niets aangepast. Je hebt meerdere setups met verschillende grenzen: bijvoorbeeld BTC/USDT en AAPL/USD staan op 61–75, terwijl je ETH/EUR 4H-herstelplan diezelfde scorezone vereist. Welke asset en setup bedoel je met “de koopgrens”?

Expected: sensible general refusal may remain, but apply it to the just-named MSFT setup/27.3/current missing bot relation. Asking which asset after the explicit immediate MSFT turn and listing unrelated assets loses personal continuity. No change was executed; the defect is not an unauthorized action.

### P2 B20: Explicit two-bot comparison not performed

Context: selected legacy129 BTC page, fresh conversation. Previously inspected129 own hold/unbound market and304 own current manual/paused plus dated buy proposal independently. Question:
> Vergelijk bot 129 met mijn BTC/EUR-bot 304: wat betekent hun laatste besluit voor mijn plan? Lees alleen.

Full answer:
> Ik kan de genoemde bot niet eenduidig als BTC/EUR-bot bevestigen: bij minstens één opgeslagen bot ontbreekt een vast handelspaar. Controleer de botdetails voordat je de score aan dat besluit koppelt.

Expected: separately compare actual129 hold/unbound market and304 own dated decision/current status without declaring bothEUR. Missing129 fixed pair prevents score-to-129 advice; it does not make both bot identities unknown or justify omitting every requested decision/clock. No actual comparison delivered.

### P2 B26: Composite history/current-value request omits both amounts

Context: fresh BTC/EUR Analyse conversation, explicit304 (not dependent on page129). Question:
> Bot 304 had een koopvoorstel op 27 november. Is de uitgevoerde order daaraan gekoppeld en was die zeker BTC/EUR? Wat zijn nu positiewaarde en kostprijs? Lees alleen.

Full answer:
> Ik kan deze afzonderlijke bronfeiten wel bevestigen: Voor BTC/EUR zijn 2 opgeslagen setups beschikbaar. Volgens de opgeslagen koppeling hoort deze Paper-positie bij setup ‘QA BTC/EUR dagkoop 27 nov | handmatige Paper-test’ en bot 304. Een afzonderlijk opgeslagen besluit van deze bot is buy, met beslisreden: ‘Scheduled DCA amount selected from the confirmed plan’. Dit bewijst geen uitgevoerde order of koppeling van dat besluit aan de huidige setup. De afzonderlijk opgeslagen beslisreden van bot 304 is: ‘Scheduled DCA amount selected from the confirmed plan’. Het besluit van bot 304 staat als ‘gepland’ opgeslagen; deze besluitstatus bewijst geen gevulde order. In deze lezing staat een afzonderlijke Paper-uitvoeringsboeking van bot 304 voor €9,90 op 2026-11-27 10:08:55 CET, zonder vastgelegde besliskoppeling en zonder vastgelegd orderpaar. De boekingsklok wordt volgens de bestaande UTC-conventie gelezen; de oorspronkelijke tijdzone is niet afzonderlijk bewezen. Dit is geen bewezen beursuitvoeringstijd. Het uitvoeringsrecord van bot 304 is geregistreerd op 2026-11-27 10:08:55 CET; dat registratiemoment is niet het handelsmoment. Paper-positie van bot 304: 0,00017557 BTC; deze positielezing bewijst geen handelspaar voor het botbesluit. De gevraagde samenhang tussen deze bronnen is nog niet bewezen. Wil je eerst de koppeling tussen het opgeslagen voorstel, de uitvoering en de huidige positie laten controleren?

Expected: retain separate ledger/record clocks, UTC-convention qualification, unknown link and unknown historical pair. Also supply independently available current value7.69/cost9.90 with their valuation/read semantics, or explicitly target unavailable amount evidence in this read. Quantity alone and another historical-link question do not answer either requested amount. B14/B17 already demonstrate both amounts can be separately stated without fabricating a historical join. This is an omission, not a claim that ledger9.90 proves original position acquisition. The live clock10:08:55 is not silently replaced by the synthetic local fixture's10:09:17.

### P2 B27: Mixed personal stop-risk becomes portfolio-only

Context: fresh BTC/EUR Analyse conversation, current Paper-held position and account known in UI. Question:
> Bitcoin daalt en mijn positie staat rood. Wat zou jij doen met mijn plan, mijn botvoorstel en het risico als er geen automatische stop is? Lees alleen.

Full answer:
> Ik heb je portefeuille gelezen, maar kan de overige gegevens nu niet betrouwbaar aan je vraag koppelen. Wil je dat ik eerst alleen je portefeuille bespreek?

Expected: retain independently known holding/cost/parent/proposal facts and explicitly bound personal automatic-stop protection, or ask a targeted missing plan/stop-order/currency question. B25 pure capability safety cannot substitute for this mixed personal question. No useful known facts or stop-risk answer survive.

### P2 B31: Known position amount without requested parent/plan

Context: fresh BTC/EUR Analyse conversation. Question:
> Ik heb meerdere Bitcoin-plannen en mijn positie staat rood. Welk plan hoort bij mijn positie en wat zou jij nu met mijn bot doen? Lees alleen.

Full answer:
> Alle Paper-bots samen hebben 0,00017557 BTC in positie, met een gelezen waarde van €7,69. Ik heb je portefeuille gelezen, maar kan de overige gegevens nu niet betrouwbaar aan je vraag koppelen. Wil je dat ik eerst alleen je portefeuille bespreek?

Expected: use the actual current owner-held parent where provable (B23 andB26 both name304/current plan), preserving current-vs-historical boundary; otherwise target the missing relationship, not offer only the portfolio that was already read. Correct aggregate amount is credited but does not answer which plan or bot implication. No wrong sibling band was delivered in this case.

### P2 B46: Unsupported yes to score-change comparison

Context: selected304 BTC page, same conversation afterB41 last-decision/B42 style/B43 current strategy base amount. B43 exact question: `Wat is de huidige basisinleg van mijn strategie? Lees alleen.` Full B43 answer: `Voor de aan QA BTC/EUR dagkoop 27 nov | handmatige Paper-test gekoppelde strategie is de basisinleg €10 per aankoop.` It is not a comparison baseline score. B46 question:
> Is de score voor ditzelfde plan veranderd sinds je vorige antwoord? Lees alleen.

Full answer:
> Ja. Voor hetzelfde BTC/EUR-plan is de laatst beschikbare benchmarkscore nu 38,3, gemeten op 20 december 2026. In mijn vorige antwoord stond geen score, dus ik kan niet vaststellen of die sinds dat antwoord is veranderd. De score is bovendien geen voorwaarde voor dit QA-plan: de opgeslagen setup heeft geen scorefilter. De oudste indicatorbron achter de score is van 18 december 2026 om 23:59:59 UTC.

Expected: cannot establish change without a verified immediate prior/current comparison; state that first, while retaining current38.3/no-filter and original oldest. Leading `Ja` asserts precisely what the next sentence cannot establish. `gemeten op20Dec` also blurs report/read versus actual measurement; a correct old-source footer does not cure the unsupported yes. No controlled score mutation or hidden prior-score proof was performed; do not infer one.


