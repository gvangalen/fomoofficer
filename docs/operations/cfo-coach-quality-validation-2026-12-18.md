# CFO coachkwaliteit — validatie 18 december 2026

Kandidaat: [PR #1779](https://github.com/gvangalen/fomoofficer/pull/1779).
Dit document onderscheidt automatische Build-diagnostiek, onafhankelijke
lokale QA en een eventuele latere live acceptatie. Deze kandidaat is nog
niet gedeployed. De productieacceptatie van transport op `e2546d6e` staat
los van deze inhoudelijke reparatie.

## Bevindingen en reparaties

Het traderlogboek bevatte generieke eerste antwoorden ondanks opgeslagen
plannen, onduidelijkheid over ongebonden BTC-bots en het verwarren van een
weekvoorstel met een uitgevoerde order. De openbare matrix toetst inmiddels
16 journeys met 25 afzonderlijke beurten. Iedere beurt moet minimaal 10/12
halen, zonder nul op een as; verkeerde eigenaar of paar, verzonnen uitvoering
en ongeautoriseerde acties zijn altijd afkeur. De assets zijn fixturedata.

De samenhangende reparatie omvat:

- gedeelde bronverplichtingen voor persoonlijk advies, ook als het model een
  smalle leestool of planevaluatie kiest;
- exacte eigenaar-, bot-, strategie-, setup- en marktidentiteit; een tweede
  plan voor hetzelfde paar krijgt geen zeggenschap over de eerste bot;
- verse bronnen bij een vervolgvraag, met een gecontroleerde verwijzing
  naar het eerder gekozen plan;
- onderscheid tussen actuele positiewaarde en kostprijs, beoordeling en
  uitvoering, huidig waarderingspaar en historisch orderpaar;
- veldspecifiek bewijs voor strategieprijsvaluta en bronmoment/tijdzone;
- gerichte brongebonden antwoorden bij ontbrekende data, met behoud van
  bekende feiten en zonder een nieuw DCA-plan als uitweg te verzinnen;
- behoud van een feitelijke uitleg over bot/plan-koppeling zonder een
  handelsaanbeveling af te dwingen. Gemengde adviesvragen houden de
  persoonlijke adviescontrole.

## Waarom een automatische pass onvoldoende is

Op bron `13b227b85b76a2bc278daf91b99650d57be144a1` gaf de providergrader
24/24. Onafhankelijke QA vond toch onbewezen euro-eenheden voor strategieprijzen
en een verkeerd benoemde UTC-tijd. Dat artifact is expliciet **niet geaccepteerd**:
`/tmp/cfo-quality-13b227b85.json`, SHA-256
`a5759e3b0e7e8ceeb798f7f96551b870fd096640d6ce2ccba4611489f4a48389`.

Herhaalde proeven vonden vervolgens onder meer een ontbrekende tweede
planband, een latere smalle reviewbron die het botbesluit overschreef,
een outlookantwoord dat slechts een deel van de gelezen bronnen gebruikte
en een feitelijke vervolguitleg die door een te strenge adviescontrole
werd vervangen. Die gevallen zijn behouden en tot regressies gemaakt.
Een oudere groene run geldt niet als acceptatie van latere wijzigingen.

Op `9cf97272e6f0db6a42c04d80c755689fed58edf2` waren 24/25 automatisch groen.
QA keurde de kandidaat toch af: de tweede planvergelijkingsbeurt verloor
de uitleg waarom de andere scoreband niet voor de bot gold. Het oorspronkelijke
modelantwoord bevatte die uitleg wel. Artifact:
`/tmp/cfo-quality-9cf97272e.json`, SHA-256
`afc5cdbc077da9978bcfc1885ec83bd4928aa538e935b83317afa5363e9c25e3`.
De automatische afkeur bij de oude ongebonden BTC-bot was volgens QA juist
een graderfout; het antwoord hield de bot en BTC/EUR-analyse correct apart.

## Laatste kandidaat

Bron `55a53f2f7913ba72cc40bc417062ed3ec59f1079` herstelt de feitelijke
vervolguitleg. De gerichte suite heeft 32 geslaagde tests; de voorafgaande
runtime-/follow-upsuite 1.257. Een herhaling met het bevroren 9cf-modelantwoord
blijft nu voltooid met dezelfde uitleg over beide scorebanden. Security heeft
de laatste wijziging zonder blokkade beoordeeld, inclusief gemengde
volgende-stap- en instapadviesvragen.

Volledige echte providerproef op 55a: **25/25 geslaagd**. Artifact
`/tmp/cfo-quality-55a53f2f7.json`, SHA-256
`121dceabf0cd0c8f32d8519c70ceaa5f09597f23252a5e29c3d01ad5cb0469f9`.
Onafhankelijke QA: **ACCEPTED, LOCAL ONLY**; alle 25 antwoorden beoordeeld,
zonder gradercorrecties of resterende blocker. Rapport
[vastgelegd in dit rapport](cfo-coach-quality-qa-55a53f2f7.md), ongewijzigd
uit `/tmp/cfo-coach-quality-qa-55a53f2f7.md`; SHA-256
`4ef5b99b13a7569efab6d84eb3305a2f35cb42ea32145e0e610bf4eae6a1580c`.
QA controleerde aanvullend de echte
opgeslagen beide vergelijkingsturns: inhoud gelijk aan het zichtbare antwoord,
beide banden behouden, dezelfde eigenaar/gesprek/setup, verse juiste bronnen
en geen hergebruik van de interne providercursor van de canonieke vergelijking.

Volledige backend op 55a: **7.305 geslaagd, 10 bestaande skips**.
[CI 50327060446](https://github.com/gvangalen/fomoofficer/actions/runs/50327060446)
is geslaagd op die exacte bron, inclusief frontend/mobile/security en de
bestaande providerproeven. Geen lokale
uitslag is live acceptatie of bewijs dat iedere mogelijke coachvraag correct
is. QA heeft de Build-provider/transportmeting beoordeeld en de genoemde
opslagcontroles zelf uitgevoerd; dit is geen tweede onafhankelijke 25-beurten-
provider- of browserrun.

## Aanvullende actieregressie

Op 9cf slaagden de volledige 18 actiejournies, 28 registrytests en de
Smart DCA-schemamigratieproef. De aanvullende bevestigde Smart DCA-runtimeproef
faalde bij een nieuwe setup door `setup_rule_not_captured`, ondanks expliciete
26/76-grenzen. Oorzaak: de parser van vóór deze PR accepteerde uitsluitend “geen bot en geen
order”, terwijl de proef “maak geen bot en plaats geen order” gebruikte.
Bron `4c51b61eb62f0f3ddcf2f682bd23b8336b8c74aa` accepteert beide exacte
negatieve toestemmingszinnen, met behoud van fullmatch en alle veld-/regelchecks.
Beide varianten en extra RSI-/verborgen-/verkeerde-veldvoorwaarden zijn getest;
Security gaf geen blokkade. De coachbestanden zijn gelijk aan de door QA
geaccepteerde 55a-bron.

Gecombineerde bron 4c: **7.306 backendtests geslaagd, 10 bestaande skips**;
**18/18 actiejournies**, 28 registrytests, schemamigratie, bevestigde Smart DCA
(voorstel, bevestiging, opslaan en replay) en kalender-DCA (vrijdagvoorstel,
opslaan en replay) geslaagd. Actieartifact SHA-256:
`a9b4375bf583b4e1a24f23aec1a1fcbf763d5cabe0f3b5e62ef769d85372af7b`.
Er zijn geen productieorders of Live-acties uitgevoerd.

Aanvullende onafhankelijke QA: **ACCEPTED, LOCAL ONLY** voor deze DCA-delta
en de beoordeelde metingen; [rapport](cfo-coach-quality-qa-4c51b61eb.md),
ongewijzigde kopie van `/tmp/cfo-coach-quality-qa-4c51b61eb.md`, SHA-256
`64bca94bccfc975c22621f62d4a0b9e637eb0f35247f0ac9d5c179958aa9a3aa`.
QA voerde vijf gerichte parser-/kalendertests en extra negatieve parserchecks
zelf uit; de muterende lokale integratieproeven en volledige backend zijn
Build-metingen die QA heeft beoordeeld. Dit verruimt niet de coachacceptatie
van 55a tot een nieuwe provider- of browserrun op 4c.

[CI 50328434618](https://github.com/gvangalen/fomoofficer/actions/runs/50328434618)
is geslaagd op exacte applicatiebron 4c, inclusief backend/provider-,
frontend-, mobile-, workflow- en securityjobs. De finale handoff voegt alleen
deze documentatie en ongewijzigde QA-rapporten toe. Geen deployment of
nieuwe onafhankelijke live QA is uitgevoerd voor deze kandidaat.
