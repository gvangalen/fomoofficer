# Onafhankelijke bron-QA — CFO contextpariteit

**Exacte schone pin:** `a0ca513b4bd21c16c01aab73215f039df6cf1824`. **Oordeel:** `SOURCE_BLOCKED` na aanvullend Security-tegenvoorbeeld. Dit oordeel betreft broncode en lokale synthetische regressies, geen echte provider-, productie- of live-acceptatie.

## Herbeoordeling eerdere blokkades

- **B20 eigen beslissingstijd per bot:** de twee-botrenderer gebruikt de eigen `decision_at` van iedere eenduidige decisionrow. Bot-ID, actie en tijd blijven in dezelfde bronpropositie. Ontbrekende tijd wordt expliciet onbevestigd; tegenstrijdige rows voor een bot leveren geen geleende tijd. Een uur verschoven UTC-tijd wordt door de centrale bronverifier afgewezen. De oude historische twee-botassert is opnieuw groen en bewaakt nog steeds `referenced_bot_decisions` tegenover `latest_bot_decisions`.
- **B46 scorebasis in vorige antwoord:** een werkelijk zichtbare positieve score met het exacte oudste bronmoment, eventueel plus de bewezen eigen setupband of exact bewezen setupnaam, wordt in de geteste formulering `was van` als basis herkend. De even gewone formulering `was` zonder voorzetsel faalt alsnog; zie blokkade hieronder. Vrije plan- of stopzinnen worden niet meer als neutrale bronfeiten doorgelaten. Mijn publieke in-memory proeven geven `True/True` voor positieve score + juiste klok + eigen band, `False/False` voor inhoudelijke intrekking (`Je plan zegt dat dit niet zo is`), vrije stopzin en verkeerde klok. Bestaande tests dekken ook citaat, conditional, ander paar, verkeerde band, correctie en een ontoereikende datum. De vergelijking blijft owner-, gesprek-, instrument- en brongebonden.

## Overige zeven foutvormen en grenzen

De eerder beoordeelde bronregressies voor B08/B09/B10/B12/B26/B27/B31 blijven op de schone pin staan en slagen: actuele coachvraag houdt plan en eigen bot samen, korte vervolgen herlezen veranderlijke score/botfeiten, expliciete asset of bot gaat boven paginaselectie, historische uitvoering wordt niet gelijkgesteld aan voorstel of huidige kostprijs, en incidentele historie van andere bots verdringt niet het bewezen ouderplan van de actuele positie. Ontbrekende actuele waardering laat een afzonderlijk bekende geregistreerde kostprijs staan; onbekende historische fillkoppeling of stoporder wordt niet verzonnen. Tests dekken de negatieve eigenaar-/gespreks-/stale-continuïteitsgrenzen en conflicterende pair/decision-gegevens. Ik zag in deze opvolgdiff geen nieuwe bronblokkade voor deze zeven gevallen.

De kwaliteitsmatrix is byte-gelijk aan `5a165a882`: 54 journeys/100 vragen; de oorspronkelijke 45/84 staan vooraan ongewijzigd. Zes assen, vier harde fouten en minimum 10/12 zijn ongewijzigd. De negen lokale gedeelde-eigenaarfixtures blijven coherent volgens de reeds beoordeelde 9/9 PostgreSQL-fixturediagnostiek. Dat is fixturebewijs, geen antwoordacceptatie.

## Eigen meting en beperking

Ik heb zes relevante modules op deze pin uitgevoerd: **283 geslaagd, 0 mislukt**. Daarnaast heb ik de B46 positieve en drie negatieve gevallen en B20 twee-botklok rechtstreeks met publieke in-memory synthetische evidence gereproduceerd. De getoonde twee-botfallback is inhoudelijk juist maar de automatische Nederlandse zinsbouw is soms stroef (`... is wachten, op ... . dit besluit ...`); dit is een P3-copykwaliteitspunt voor de volledige provider-/browserbeoordeling, geen bronblokker.

Ik heb geen bronbestanden gewijzigd en geen provider, protected QA, productie of echte accountgegevens aangeraakt. De volledige backend-/frontendgates, 100 echte providerantwoorden, worker-contracten en onafhankelijke live browser-QA moeten afzonderlijk op exact deze kandidaat slagen voordat een release kan worden geaccepteerd.

## Aanvullende blocker na eerste bronreview — P2 B46

Security bracht de positieve formulering `De score was 50. De oudste indicatorbron was 2026-12-18 14:02:08 CET.` in. Ik heb die op dezelfde bevroren pin onafhankelijk met publieke synthetische owner-evidence getest. `current_source_moments_supported=True`, maar `visible_score_baseline_asserted=False`, `verified_score_read_comparison=None` en de eindcontroller geeft `clarification_required / score_comparison_prior_answer_missing`. De variant met `was van` geeft wel `True`, een vergelijking 50→25 en `completed / score_read_comparison`.

De toegelaten bronklok-parser vereist na `was` ook `van`, `uit` of `op`; de algemene bronmomentverifier accepteert de broncorrecte zin zonder dat voorzetsel. Dit is dezelfde positieve composite-baseline-eis als bij de vorige twee pins. Mijn eerdere in-memory positieve proef gebruikte alleen `is van` en miste deze variant. Daarom trek ik `NO_BLOCKER_SOURCE` voor deze pin in. De 283/283 groene tests blijven een juiste meting van de bestaande suite, maar de suite bevatte deze formulering niet. Een opvolgpin moet deze positieve variant toevoegen zonder intrekkingen of verkeerde klokken toe te laten.
