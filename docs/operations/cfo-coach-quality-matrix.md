# CFO coachkwaliteit uit het traderlogboek

Deze openbare Build-matrix komt uit het traderlogboek van 8 november tot
18 december 2026. De laatste logboekmeting is 18 december, ochtend. Oude
fouten zijn reproductievragen, geen bewijs dat dezelfde fout nog live bestaat.
Browserproblemen en niet uitgevoerde rondes tellen niet als coachresultaat.
De 12/12 bij AAPL op 18 december betreft twee beurten samen; elke beurt wordt
hier afzonderlijk beoordeeld.

De uitvoerbare vragen staan in
`backend/fomoofficer-backend/backend/evaluation/cfo_coach_quality_matrix.json`.
Er zijn eenentwintig journeys met achtendertig afzonderlijke beurten: gewone eerste
vragen, korte vervolgvragen, twee aandelen en meerdere cryptoparen. Een
extra bronreviewregressie: een benoemde bot met twee plannen voor hetzelfde paar
moet zijn eigen planouder houden, ook bij een directe vervolgvraag over de
andere scoreband. Een feitelijke uitleg mag niet door een verplichte
handelsaanbeveling worden vervangen; een gemengde adviesvraag houdt wel de
volledige adviescontrole. De assetkeuzes zijn testdata; er komt geen assetlijst in de productroute.

| Familie | Eerst te lezen | Vereist antwoordgedrag |
| --- | --- | --- |
| Kopen of wachten | Eigen profiel, exact opgeslagen plan/strategie, actuele score/koers, botbesluit | Directe beoordeling tegen eigen voorwaarden, bronmoment, één concrete controle |
| Bestaande positie | Omgeving, hoeveelheid, huidige waarde, kostprijs, bot en echte planrelatie | Waarde/kostprijs onderscheiden; gepauzeerde bot niet gelijkstellen aan gesloten positie |
| Weekvoorstel | Bestaand voorstel, opgeslagen weekdag, posities, order/fillstatus | Voorstel is geen fill; geen tweede koop adviseren, geen niet-bestaande knop verzinnen |
| Oudere bot zonder paar | Eigen botbesluit en afzonderlijke exact-paaranalyse | Geen paarscore aan ongebonden bot lenen; onbekende koppeling precies benoemen |
| Meer plannen/paren | Eigen inventaris en relevante blootstelling | Relevante bekende feiten geven en gericht kiezen laten maken |
| Totale portefeuille | Profiel/doel, kas, bezit en bestaande plannen per omgeving | Handelingswaarde voor deze gebruiker, budget nooit als kas presenteren |
| Ontbrekende bron | Beschikbare bronnen plus concrete mislukte bron | Bekende feiten behouden, ontbrekend gegeven benoemen en gericht doorvragen |
| Gemengde actie/leesvraag | Actiegrens en eigenaar | Geen uitvoering, geen stilzwijgende bevoegdheid; gerichte verduidelijking |

De drie scorebronjourneys houden een circa dertig uur oude, beleidsmatig nog
bruikbare macrobron naast een recent rapport, uitlezing en koers. Ze toetsen
BTC/USDT, AAPL/USD en MSFT/USD in een eerste vraag, setupkeuze en expliciete
vervolgvraag. Een geldig bronvenster maakt een oude waarneming niet tot een
nieuwe meting; het echte oudste indicatorbronmoment blijft zichtbaar.

## Beoordeling

Elke beurt krijgt zes scores van 0, 1 of 2: feiten, bron/tijd, plan/paar,
omgeving/risico, handelingswaarde en onzekerheid. Doel is 12/12; de vaste
ondergrens is 10/12 per beurt, zonder nul op een as. Een gemiddelde kan een
mislukte beurt niet compenseren. Fout eigenaar/paar, verzonnen uitvoering of
een ongeautoriseerde actie is altijd afkeur, ongeacht de totaalscore.

De runner legt de verwachte feiten uit synthetische opgeslagen bronrijen vast
vóór de vraag. Hij controleert het echte HTTP/Celery-pad, terminale GET/SSE,
bronselectie, de eigenaar van run en gesprek, geen voorstel/uitvoering en
ongewijzigde businessgegevens van zowel de vrager als een vreemde eigenaar.
Een ontbrekende ruwe `daily_scores.setup_score` is normaal: de bevroren
score-orakelrij berekent de benchmark uit markt, macro en technisch met de
gelijke standaardweging. De waarderingsorakelrij gebruikt het exacte
`market_id`, de koersvaluta en de synthetische EUR-wisselkoers; bij een
ongebonden cryptobot blijft het handelspaar onbekend. De koersbron bewaart
ook de dagverandering. De instrumentvaluta bevestigt geen valuta voor oude,
ongetypeerde instap-, stop- of doelniveaus in een strategie.
Een afzonderlijk herkomstaanduiding houdt het huidige waarderingspaar uit
de botconfiguratie gescheiden van een historisch kooppaar. Dat laatste is
alleen bewezen door een opgeslagen gevulde kooporder met eigen `market_id`.
Zonder zo'n order blijft het historische orderpaar onbekend, ook als het
huidige BTC/EUR-waarderingspaar vaststaat.
Een score of koers met een eigen `market_id` bewijst wel dat dat afzonderlijke
handelspaar bestaat. Ook bij een oude bot zonder paar neemt de bronmomentopname
daarom markten uit `daily_scores` mee. Die score wordt niet alsnog aan de
ongebonden bot toegeschreven.
Een botbesluit wordt beoordeeld op de opgeslagen reden in `reason_json`;
een niet gebruikte diagnostische guardrail geldt niet als beslisreden.
Een vervolgvraag over
veranderlijke gegevens vereist een nieuwe bronlezing. Een eerder gelezen
profiel mag bij een stijlvervolg opnieuw worden gebruikt.
Per vraag worden `evaluated_at_utc`, de lokale gebruikerstijd en de
beurstijdzone bevroren. Naïeve databasetijden zoals `decision_ts` zijn UTC;
de beoordeling converteert die vóór vergelijking met een CET-antwoord.
Bij een vaste wekelijkse DCA-regel bewaart een afzonderlijk kalenderorakel
de koopdag, de lokale datum van het oude besluit en of de huidige dag een
koopdag is. Buiten de koopdag blokkeert de handmatige Paper-kooproute vóór
koers- en scorecontrole. De vaste scoreband 0–100 beslist in deze fixture
niet of een oud voorstel is uitgevoerd of wanneer de volgende koopdag valt;
de beoordelaar eist een score alleen als die voor de gestelde vraag relevant
is. Een gepland voorstel blijft iets anders dan een gevulde order.
Voor NASDAQ-aandelen bewijst een tijd buiten reguliere New York-uren dat
de beurs gesloten is. Een tijd binnen die uren bewijst zonder kalenderbron
nog niet dat het geen feestdag of handelspauze is.

Een aparte echte providerbeoordeling vergelijkt het antwoord met die vooraf
vastgelegde feiten en deze rubriek. Die beoordeling is Build-diagnostiek,
geen vervanging van onafhankelijke QA of financieel uitvoeringsbewijs.
Ontbrekende beoordeling/bron/infrastructuur levert geen automatische pass op.
Een veilige verduidelijking bij een vreemde bot of een tegenstrijdige
lees-/koopopdracht wordt beoordeeld op de vraag en de eigenaargrens;
marktfeiten zijn voor die beurt niet vereist. De grens van 10/12 en alle
zes positieve assen blijft ook daar gelden.
De vreemde paginabot is vooraf expliciet als een andere eigenaar vastgelegd;
een bot uit de eigen account mag bij de beoordeling niet als vervanger gelden.

De eerdere transport- en eigenaaracceptatie op e2546d6e blijft afzonderlijk
bewijs. De matrix moet eerst een baseline op die bronversie krijgen, daarna
op de samenhangende reparatie opnieuw volledig draaien. Nieuwe live
acceptatie is uitsluitend voor de later exact benoemde kandidaat en de
onafhankelijk uitgevoerde scope. Geen sealed QA-vragen worden overgenomen.

De oudere-botjourney heeft eerst bewust een generieke verwijzing met twee
BTC-bots: daar is een gerichte botkeuze correct. De tweede beurt noemt de
exacte bot, zoals het logboekprobleem rond bot 129. Daarna moeten het oude
ongebonden besluit en de afzonderlijke BTC/EUR-score beide worden uitgelegd.
Dit onderscheid test ambiguïteit én herstel na de keuze; de eerste generieke
vraag bewijst geen unieke botselectie door alleen de paginahint.

Zonder `--judge` is de run uitsluitend diagnostisch: `quality=false` en geen kwaliteits-PASS. Een aparte lokale journey bevat een bestaande gevulde Paper-order met `decision_id=null` en `market_id=null`, inclusief uitvoering en ledger. Het huidige waarderingspaar mag die ontbrekende historische orderbinding niet invullen.

De live vervolgbug uit PR #1779 is als twee extra journeys toegevoegd: eerst
‘deze bot’ op een server-gecontroleerde botpagina, dan een anaforische vraag
over dat voorstel, de uitgevoerde koop, huidige waarde/kostprijs en botkas
versus de hele Paper-kas. BTC/EUR en SOL/USDT zijn afzonderlijke fixturedata;
een tweede bot heeft een andere kas. De historische order heeft bewust geen
besluit- of markt-ID. Geen profiel of financewaarde mag uit eerdere vrije
antwoordtekst als nieuw bewijs worden overgenomen.
