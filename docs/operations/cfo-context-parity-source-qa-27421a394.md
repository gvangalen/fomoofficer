# Onafhankelijke bron-QA — 27421a3942a40acfe295f110a50ce79502e2c9f7

**NO_BLOCKER_SOURCE binnen deze lokale bronreview.** Worktree `cfo-provider100-page-bot-current-plan/fomoofficer` stond schoon op de genoemde SHA. Dit is geen herhaalde provider100-proef, runtime- of liveacceptatie.

## Meting

- Diff vanaf schone `03c7d7c775f0d973bc5419165a85285bc250a59e`: zes backenddiensten, twee aanvullende testmodules/fixtures. De oorspronkelijke 54 journeys/100 vragen, rubric, runner, 19 asserties en clienttrees zijn niet gewijzigd.
- Eigen pytest: nieuwe providercontract- en two-bot-verifierproeven plus legacy-parent, historische-week, bronmoment en prijsregressies: **125 geslaagd**, exit 0. De bekende Pydantic-waarschuwingen blijven aanwezig.
- Geen code of test gewijzigd; geen HTTP/DB/provider/worker/productie of beschermde QA-data aangeraakt.

## De vijf eerder mislukte beurten

1. **Geselecteerde BTC- en SOL-bot → huidig plan.** De publieke wrapper bewijst de open bot bij de eigenaar, bewaart de ruwe vraagintentie naast canonieke actorcontext en laat de normale readketen de huidige parent, strategie, score en botstatus opnieuw controleren. De nieuwe test doorloopt de wrapper, `_run`, de actuele readscopes en finalizer met echte productresponsklassen. Een USDT-paginahint verdringt de bewezen BTC/EUR-parent niet. Onvolledige parent- of strategiebronnen worden niet als volledig planadvies afgetekend. Dit sluit het gemeten gat waarbij de geverifieerde open bot eerder alleen een history-read kreeg op bronniveau.
2. **Twee eigen botbesluiten.** De servergetypeerde vergelijking wordt nu door de echte async `FinnResponsesAnswerVerifier` geverifieerd vóór de minimal-answerfase. Hij vereist exact de twee positief genoemde IDs, één passende `get_decision_history`-read, een voltooide history en een exact opnieuw uit de rijen gerenderde tekst. De positieve BTC/SOL-proeven behouden beide beslissingen en hun afzonderlijke paarstatus; forged tekst, ontbrekende bron en conflicterende actor worden geweigerd. Een voltooid besluit wordt niet tot gevulde order verheven.
3. **Rode BTC-kalender-DCA zonder scorefilter.** De bronrenderer geeft voor de bewezen eigen, gepauzeerde, handmatige Paper-bot met hold nu een directe tijdelijke keuze: wachten met handmatig bijkopen. Hij scheidt de latere score-uitlezing expliciet van het eerdere besluit en noemt de afzonderlijke risicoregels voor een bestaande positie. De negatieve test laat die richting wegvallen als de status niet dezelfde bot bewijst. De setup blijft zonder scoregrens; er wordt geen nieuwe koopvoorwaarde verzonnen.
4. **ETH/EUR-vervolg na BTC.** De expliciet geschreven nieuwe paarvraag wordt als nieuwe owner-plancheck behandeld. De getypeerde herstelroute vereist actuele, unieke ETH/EUR-inventory en onderling coherente directe setup-/strategie-/weekdaggegevens; zij erft geen BTC-score of BTC-parent. Een publieke ketentest met eerdere BTC-beurt eindigt met ETH/EUR-plan, band, score en 0 ETH. Zonder huidige inventory wordt het ontbrekende parentfeit niet als voltooid antwoord gepresenteerd.

## Behoud van grenzen en beperkingen

- De eerder geteste oorspronkelijke historische tijd-, bronmoment- en USD-prijsgrenzen blijven in de eigen regressies groen. De nieuwe scorebronfiltering beperkt een expliciete paarvraag tot dat paar; de bron/waarde wordt niet uit de vorige beurt of een ander paar gecertificeerd.
- Deze tests tonen de bedoelde source/consumerpaden met publieke synthetische rijen. Zij bewijzen geen nieuwe modelkwaliteit of bronbeschikbaarheid in de echte provider100-run. Het eerdere `03c7`-oordeel **NOT_ACCEPTED_LOCAL100** blijft gelden totdat een volledige nieuwe, onafhankelijke 100-beurtenproef op exact deze pin is afgerond.
- Geen concrete bronblokker gevonden in de gevraagde batch. Natuurlijke zinsvarianten buiten de geteste vraagvormen en productiegedrag blijven voor de volgende runtime-/provider-QA.
