# Zelf beoordelen — lokale oplevering

Status: **lokaal gebouwd en onafhankelijk geaccepteerd binnen scope**. Geen PR, merge, publicatie of productieactie.

Applicatiebron: `be2d3cfe7bcba1dc7ba2c815c4af42b4e6254ca2`, op de geïsoleerde branch `codex/cfo-self-assessment-20261231`, vanaf definitieve basis `21a80d1fb01feb5fb279697d0084319db4c7db2e`.

## Gebouwd

Via **Beheer → CFO-kwaliteit → Zelf beoordelen** kunnen beheerders hun eigen expliciet aangewezen, voltooide READ-testuitvoering openen. De letterlijke vraag en het volledige beschikbare serverantwoord staan naast elkaar; een verwacht resultaat is optioneel. Ontbrekende tekst wordt niet gereconstrueerd.

Per uitvoering zijn vier afzonderlijke oordelen en toelichtingen te bewaren. Een gedeeltelijke beoordeling kan worden hervat; onbeoordeeld verschilt van onbekend. Eerdere versies blijven bij hetzelfde antwoord zichtbaar. Een nieuwe uitvoering begint leeg. Gelijktijdige wijzigingen overschrijven elkaar niet stilzwijgend; herhaalde verzoeken hebben een idempotent verzoek-ID.

Publicatie blijft onbeoordeeld of onbekend zolang oorspronkelijk model- en ontvangstbewijs ontbreekt. Dit scherm biedt servertekst, geen gefabriceerd SDK-/publicatiebewijs. Eigen oordelen veranderen de gepubliceerde QA-cijfers niet.

Alle routes vereisen bestaande adminrechten én eigendom van de bron. Andere gebruikers en beheerders kunnen het materiaal niet lezen of beoordelen. Aanwijzen vraagt expliciete toestemming. De tekst, het verwachte resultaat en alle historische toelichtingen volgen de bestaande bronbewaartermijn, met maximaal dertig dagen. Intrekken wist de gekopieerde tekst en toelichtingen; een bronwijziging of bronredactie wist kopieën in dezelfde schrijvertransactie. De oorspronkelijke chat wordt door intrekken niet gewijzigd.

## Gemeten lokale controles

- Eigen backendcontract/API/opslag: 121 geslaagd, geen skips; inclusief echte PostgreSQL-races en fysieke wiscontroles.
- Web: typecontrole en taalcontrole geslaagd; 229 functionele tests, 61 taaltests, 15 voorsteltests geslaagd; productiebuild van 37 pagina's geslaagd; productieafhankelijkhedenaudit: nul kwetsbaarheden.
- Onafhankelijke backend- en frontendbroncontrole: geen resterende blokkades binnen de beoordeelde scope.
- Mocked browserproef: negen van negen geslaagd op de eerdere UI-bron; echte integratieproef op de definitieve bron wordt afzonderlijk gerapporteerd.
- Volledige canonieke backend: **11.915 geslaagd, 0 fouten, 124 overgeslagen**, 419,78 seconden, exit 0. De 124 skips blijven een expliciete dekkingsgrens; er zijn geen tests weggefilterd of assertions versoepeld.
- Onafhankelijke echte lokale integratie: **6/6 API/auth/opslagchecks, 3/3 accountrollen en 2/2 instaproutes geslaagd**. Normaal aanmelden met server-sessies en CSRF; geen authmocks. Technische casus → Zelf beoordelen houdt hetzelfde document en selecteert alleen het ID; opslaan gebeurt pas na expliciete toestemming.
- Desktop 1440px en mobiel web 390px daadwerkelijk gecontroleerd. Dezelfde vraag met een nieuw antwoord krijgt een eigen lege beoordeling; bewaren, heropenen, geschiedenis, focus en intrekken slagen.
- In de definitieve proef alle zes uitgegeven testsessies normaal afgesloten en hergebruik geweigerd met HTTP 401. Drie eigen testaccounts gedeactiveerd, zes eigen testuitvoeringen geredigeerd; canonical bewaartermijnfunctie uitgevoerd. De directe cleanup-readback bewijst lege kopietekst; historische notitiewissing is daarnaast door de gerichte PostgreSQL-tests afgedekt.
- Onafhankelijke QA: `ACCEPTED_LOCAL_COMBINED_SCOPE`. Security/Architectuur: geen resterende blokkades binnen de lokale bron- en bewijsscope. Dit is geen productie-GO.

## Behouden negatieve proeven

De eerste volledige suite had achttien netwerkconflicten met haar eigen tijdelijke HTTP-servers en twee ontbrekende tabellen in een lege labdatabase. De tweede run sloot de ontbrekende tabellen, maar behield achttien netwerkfouten. Een echte eigen HTTP-proef wees uit dat macOS de gebruikte socketoptie niet ondersteunt. De uiteindelijke testhulp controleert aantoonbaar zelf gebonden en luisterende sockets, met een beperkte macOS-uitzondering en intrekken van de toestemming bij sluiten, shutdown of detach. Echte eigen HTTP/aiohttp-proeven en de volledige derde suite slagen. Productcode en bestaande assertions zijn hiervoor niet aangepast.

De eerste integratievoorbereiding gebruikte een verouderde enumwaarde; de tweede gebruikte een door het bestaande aanmeldschema geweigerd testmaildomein. De derde slaagde voor alle zes echte HTTP-checks en zes sessie-afsluitingen, maar plaatste een focusassertie na een klik op een al geselecteerde casus. Alle oorspronkelijke negatieve rapporten blijven behouden. De vierde proef bevestigde die focus, maar stopte op een niet-ondersteunde diagnostische Playwright-aanroep. De vijfde volledige matrix corrigeert uitsluitend die testaanroep en slaagt; alle eerdere negatieve proeven blijven behouden.

## Grenzen

Dit is een lokale webfunctie voor eigen aangewezen READ-tests; geen Mac/native oplevering, nieuwe provideruitvoering, permanente conversatie-inventaris, coachingaanpassing of productieacceptatie. De bestaande QA-importmarker en gepubliceerde QA-dataset zijn ongewijzigd. De afzonderlijke lokale testomgeving is afgesloten. Root heeft onafhankelijk de exacte eigen containeridentiteiten, labels en loopbackbindingen gecontroleerd: PostgreSQL en Redis staan uit, alle vier eigen poorten zijn vrij en gegevensvolumes zijn behouden. Geen andere containers, accounts, browservensters of sessies zijn gewijzigd.

## Bewijs en voorbeeld

- [Desktop met synthetische testgegevens](/Users/gvangalen/.codex/artifacts/cfo-self-assessment-20261231/actual-integration-r5/actual-ui-desktop-synthetic.png)
- [Mobiel web met synthetische testgegevens](/Users/gvangalen/.codex/artifacts/cfo-self-assessment-20261231/actual-integration-r5/actual-ui-mobile-synthetic.png)
- [Onafhankelijke API/browserbeoordeling](/Users/gvangalen/.codex/artifacts/cfo-self-assessment-20261231/independent-actual-local-final.md)
- [Onafhankelijke gecombineerde lokale beoordeling](/Users/gvangalen/.codex/artifacts/cfo-self-assessment-20261231/independent-local-combined-verdict.md)

Geteste applicatie: `be2d3cfe7bcba1dc7ba2c815c4af42b4e6254ca2`. Finale documentatieopvolger wijzigt uitsluitend deze opleverdocumenten; applicatiebytes blijven gelijk. CI, integratie met een latere main en live-QA zijn niet uitgevoerd. Een eventuele uitrol wordt afzonderlijk afgestemd.
