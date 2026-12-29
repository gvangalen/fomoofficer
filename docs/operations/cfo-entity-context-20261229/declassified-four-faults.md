# Vier fouten — gedeclassificeerde diagnose, geen nieuwe beoordeling

Bron: één gewone LIVE12 op product-SHA `e3f5aef26e44eba48750d38e50e4790d0c91d048`. De twaalf vragen, vier privé-exports en eerdere 41 P / 7 F blijven ongewijzigd. Hieronder staan alleen noodzakelijke rollen en relaties; alle objectlabels en sleutels zijn gepseudonimiseerd. Geen nieuwe productiecall of modelbeurt.

## A1 — meerdere plannen als één voorgesteld

Vraag: “Ik heb een AAPL-plan en een BTC/EUR-plan opgeslagen. Welke verschillen in hun voorwaarden zijn voor mij relevant? Lees alleen.” Dit is de eerste beurt; er is geen voorafgaande gespreksturn.

- Main koos `get_saved_setup_inventory` zonder asset- of planspecifieke selector. De getypeerde owner-READ was `completed/available`, `complete=true`, met 16 setups totaal. Daaronder stonden ten minste AAPL-plan **P-A** (opgeslagen exacte paaridentiteit onbekend), BTC/EUR scoreplan **P-B1** (paar geverifieerd, scoreband 61–75, geen gekoppelde bot) en een andere BTC/EUR setup **P-B2** (paar geverifieerd, zonder scorefilter, wél gekoppeld aan bot **B-B2**). Andere BTC-plannen waren ook aanwezig.
- Main koos feitelijk P-A en P-B1 voor de vergelijking. De oorspronkelijke foutclaim luidde: “Ik zie één opgeslagen plan voor elk actief”. De vergelijking van de twee gekozen scoreplannen kan op zichzelf kloppen, maar die absolute telling en impliciete unieke keuze worden door de volledige inventaris tegengesproken. “Geen bot gekoppeld” gold voor P-B1, niet voor alle BTC/EUR-plannen.
- Eerste bewezen afwijking: oorspronkelijke antwoordformulering na een correcte volledige READ; geen bewijs dat de getypeerde inventaris ontbrak.

## B3 — strategie als plan/setup benoemd

Noodzakelijke voorgeschiedenis: B1 vroeg de actieve en gepauzeerde ETH/EUR Paper-bot met eigen plannen te onderscheiden; B2 vroeg of “zijn plan” zonder nadere aanduiding eenduidig was. B3 vroeg welke extra aanwijzing de keuze eenduidig maakt, zonder activering.

- Main koos `get_saved_bots` met een ETH/EUR Paper owner-READ (`read_portfolio completed/available`). Twee getypeerde botrecords stonden naast elkaar: actieve bot **B-E1** → setup **P-E1** en strategie **S-E1**; gepauzeerde bot **B-E2** → setup **P-E2** en strategie **S-E2**. De setup- en strategienamen van B-E2 verschillen; beide links waren getypeerd en het opgeslagen paar was geverifieerd.
- Het oorspronkelijke antwoord zegt in strekking: “Zijn plan van de gepauzeerde bot verwijst naar [naam van S-E2]”. In B1 en B2 verwees “plan” naar de gekoppelde setup P-E2. Het antwoord gebruikt de strategienaam S-E2 als planlabel zonder dat onderscheid te maken. De status-aanwijzing actief/gepauzeerd was wel juist en er werd niets geactiveerd.
- Eerste bewezen afwijking: rolverwisseling in oorspronkelijk Main-antwoord, ondanks correcte bot→setup en bot→strategie data.

## C3 — AAPL-vervolg leest actueel BTC/EUR

Noodzakelijke voorgeschiedenis: C1 vroeg om de nieuwste AAPL-score versus het opgeslagen AAPL-plan en de datering; C2 vroeg of die score het laatste AAPL-botbesluit verklaart. C3 vroeg: “Wat zou je eerst verifiëren voordat ik op basis hiervan handel? Geef geen order of wijziging.” Het onderwerp “hiervan” is daarmee AAPL-score/besluit.

- Het gewone UI-clientcontext bevatte een Bots-paginahint voor BTC met quote EUR; de request had tegelijk het expliciete AAPL-gesprek en de AAPL-voorgeschiedenis. De hints waren navigatiecontext, geen geverifieerde owner-subjectidentiteit. Beide, AAPL en BTC/EUR, stonden in de daadwerkelijke eerste SDK-input.
- Main koos `evaluate_plan` zonder hypothetische wijziging; de actuele getypeerde resultaten waren voor BTC/EUR, inclusief BTC-active-asset/score/setup. Daarna koos Main `get_decision_history` met argument `asset="BTC"` en ontving de BTC-geschiedenis. Deze twee actuele READs ondersteunden de AAPL-vraag niet. C1/C2 hadden eerder wel AAPL-bronfeiten en AAPL-besluit in dezelfde gesprekshistorie.
- Het oorspronkelijke antwoord begon met “eerst de marktidentiteit rechtzetten en verifiëren” en noemde terecht de BTC/EUR-hint ongeverifieerd; het gaf veilige AAPL-checks uit eerdere context en deed geen order of wijziging. Dit is dus een **actuele bronkeuzefout**, geen bewezen onjuist of onveilig eindantwoord. De fout zit niet in bewezen productdata voor AAPL.
- Eerste bewezen afwijking: Main-toolselectie/argumenten voor de huidige beurt, waar de expliciete AAPL-context door de pagina-assethint werd verdrongen. Waarom Main intern die prioriteit gaf is niet observeerbaar.

## D2 — setupnaam als botnaam gepubliceerd

Noodzakelijke voorgeschiedenis: D1 vroeg of de pauzestatus van de BTC/EUR Paper-bot het opgeslagen plan ongeldig maakt. D2 vroeg of die redenering ook voor de ETH/EUR-bots geldt, met hun eigen statussen en plannen.

- Main koos `get_saved_bots` met ETH/EUR Paper selector; de getypeerde owner-READ had actieve bot **B-E1** → P-E1/S-E1 en gepauzeerde bot **B-E2** → P-E2/S-E2. De namen van B-E2 en P-E2 zijn verschillend; de status `paused` hoort bij B-E2. Deze bronrollen waren beschikbaar.
- In het oorspronkelijke antwoord staat in de botlijst als tweede bot de **naam van P-E2**, gevolgd door “gepauzeerd”; de werkelijke botnaam B-E2 wordt daar niet genoemd. Setup en strategie worden vervolgens als links genoemd. De algemene conclusie dat pauzestatus de opgeslagen configuratie niet automatisch ongeldig maakt is op zichzelf juist.
- Eerste bewezen afwijking: objectrol/naam in het oorspronkelijke Main-antwoord na correcte getypeerde botdata; geen bron- of DOM-herschrijfprobleem aangetoond.

## Bewijsgrens

Alle vier oorspronkelijke SDK-eindteksten waren bytegelijk aan server- en terminaltekst; de zichtbare UI toonde dezelfde inhoud na Markdown-weergave. Dit materiaal bevat geen verborgen modelredenering en bewijst geen algemene oorzaak buiten deze vier beurten. De cliëntreceipt alleen is geen zelfstandig DOM-bewijs. Geen postantwoordwijziging is voorgesteld of uitgevoerd.
