# Architecture review — 5c1353a184cfed467f6277f977b65e68a13fb075

## Scope en basis

Read-only review van de schone commit `5c1353a184cfed467f6277f977b65e68a13fb075` tegenover `dd3ea8798e2583e1006df67b96fd10ef24340906` in `cfo-selected-name-current-proof`. Ik las de FrontDoor-delta, bestaande eigenaarresolver, ReadExecutor, gekozen-setup-renderer en gerichte tests. Geen productwijzigingen, gedeelde runtime, database, provider, protected QA of productieproef. De gemelde 1324 Build-tests zijn niet mijn meting.

## Oordeel: scoped source clearance

De root cause uit de dd3-diagnose is direct op de bestaande grens verholpen. FrontDoor verwijdert nog steeds de modelnaam als selector en bindt `setup_id` via `resolve_canonical_target`. Hij onthoudt binnen alleen deze tooluitvoering een keuze-ID als de resolver een unieke `explicit_name` voor de huidige eigenaar teruggeeft en het volledige gebruikersbericht exact de opgeslagen displaynaam is. Vlak vóór de read wordt gecontroleerd of de uiteindelijke call nog dezelfde `setup_id` heeft; alleen dan wordt `read_saved_setup_inventory` aan diezelfde `get_active_plan_and_strategy`-call toegevoegd. Een latere targetoverschrijving kan de extra naamlezing dus niet naar een ander plan laten wijzen. De variabele wordt per `execute` opnieuw gezet en lekt niet naar een volgende modeltoolcall.

De nieuwe inventaris blijft aanvullend ten opzichte van de oorspronkelijke setup-, strategie-, score- en botlezingen. ReadExecutor ontvangt haar via de bestaande `personal_context_reads`-grens en voert haar met selector `{}` en dezelfde eigenaar uit. De bestaande actuele complete eigenaarinventaris, ID/naam-uniciteit, instrument- en parentchecks in `render_selected_setup_read_recovery` blijven het eindbewijs; oude gesprekstekst of een modelnaam wordt geen bron. `_focus_source_reads` verwijdert deze inventaris niet voor dit tooltype. De FrontDoor- en ReadExecutor-tests dekken trigger, niet-trigger bij context-/foreign-/onjuist target, onveranderde primaire reads en ownerbrede selector.

## Grenzen en vervolg

De extra inventaris is een aanvullende read met kortere timeout. Als zij ontbreekt, blijft een gericht bron-/keuzeantwoord veilig, maar de UX kan nog steeds onvolledig zijn; dat is voor provider/QA te meten. Als een andere route de inventaris al als primaire gefilterde read aanbiedt, valt die buiten deze specifieke letterlijke-keuzepatch. Ik vond geen nieuwe eigenaar-, actie-, opslag- of handelsbevoegdheid. Dit is afgebakende bronarchitectuurvrijgave, geen volledige inhouds- of live acceptatie.
