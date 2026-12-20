# Architecture diagnosis — literal setupkeuze na inventaris, dd3ea8798

## Scope en bewijs

Read-only diagnose op schone `dd3ea8798e2583e1006df67b96fd10ef24340906` in `cfo-score-freshness`. Ik las de publieke, lokale kwaliteitsartefactregel `score_free_setup_selection` (beurt 3), de FrontDoor-resolutie, ReadExecutor, gekozen-setup-renderer en eigenaarresolver. Geen bronwijziging, gedeelde runtime, database, provider, protected QA of productieproef. De onafhankelijke QA-einduitspraak over de hele matrix loopt afzonderlijk.

Beurt 2 biedt twee BTC/EUR-setups aan. In beurt 3 typt de gebruiker exact `Quality BTC EUR Dagkoop 27 nov`. De tooltrace bevat één `get_active_plan_and_strategy` met voltooide `read_active_setup`, `read_linked_strategy`, `read_asset_scores`, `read_market_snapshot`, `read_linked_bot` en `read_bot_status`, maar **geen** `read_saved_setup_inventory`. Het antwoord vraagt daardoor opnieuw welk plan tegen een scoreband moet worden getoetst, hoewel het gekozen plan geen scorefilter heeft.

## Oorzaak

De FrontDoor verwijdert na `resolve_canonical_target` bewust `setup_name` en `reference` uit de tool-input en bindt de actuele eigenaarsetup aan `setup_id` (`finn_v2_responses_front_door.py:7427` en de daaropvolgende resolved-target replacement). Dat is de juiste selectiegrens: een modelnaam mag niet als autoriteit doorstromen.

De bestaande aanvullende inventarislezing in `FinnV2ResponsesReadExecutor` wordt echter alleen geactiveerd wanneer `call.inputs.setup_name` nog aanwezig is (`finn_v2_responses_read_executor.py:170-180`). Die voorwaarde kan na de FrontDoor-binding niet meer waar zijn. `_selected_feed_setup_id` is een afzonderlijk feedkaartpad (`finn_v2_responses_front_door.py:7686-7697`) en is niet de selector in deze trace. Ook `inventory_target_id` is geen betrouwbare trigger voor deze reparatie: die wordt uit `read_context` van de **huidige** beurt afgeleid, terwijl deze beurt direct met één detailread begint. De eigenaarresolver kan de letterlijke naam wel zelfstandig als `source='explicit_name'` en uniek `entity_id` vastleggen (`finn_v2_entity_resolution_service.py:130-179`).

De bestaande `render_selected_setup_read_recovery` vereist terecht een **actuele, volledige en ongefilterde eigenaarinventaris** om te bewijzen dat de letterlijke naam uniek is (`finn_v2_coach_source_fallback.py:1810-1840`). Zonder die rij weigert hij de specifieke uitleg. Een oude inventaris uit het gesprek of het enkele modelresultaat mag dat bewijs niet vervangen.

## Kleinste coherente aanpassing

Laat FrontDoor na de bestaande eigenaargebonden resolver de huidige detailcall met `read_saved_setup_inventory` aanvullen wanneer alle onderstaande voorwaarden gelden:

- `get_active_plan_and_strategy`, read-only en geen actie/draft/feedkaart;
- `target.resolution_status == 'resolved'`, `target.source == 'explicit_name'`, `target.owner_id == self.user_id`, positief integer `target.entity_id`;
- het volledige huidige gebruikersbericht is gelijk aan `target.display_name` na dezelfde trim/casefold als de bestaande letterlijke renderer; geen extra vraag, gecorrigeerde of samengestelde selector;
- de originele, exact gebonden setup-, strategie-, score- en botlezingen houden hun bestaande selectors en primary contract.

Voer de toegevoegde inventaris uit met selector `{}` en de bestaande `user_id` van ReadExecutor; daarmee dekt zij alle eigenaarsetups, niet alleen het BTC/EUR-filter. De bestaande aanvullende leesroute kan worden hergebruikt. Houd `setup_name` uit de modeltool-input; geef geen nieuw ID of naam op basis van oude antwoordtekst door. De actuele inventaris moet daarna dezelfde ID/naam uniek bevestigen. De bestaande renderer en postchecks blijven beslissen of een volledig antwoord kan worden gegeven. Bij timeout, verdwenen of dubbele naam, afwijkende pair/market/parent of onvolledige collectie blijft een gerichte verduidelijking passend.

`_focus_source_reads` verwijdert inventaris niet voor `get_active_plan_and_strategy`. Latere coachbundling/contextverwerking kan deze inventaris als primary in plaats van supplemental classificeren; zij blijft wel in `read_tools`. Maak die status expliciet in de implementatietest zodat timeout/failgedrag voorspelbaar is.

## Regressies die de grens bewijzen

Test de werkelijke FrontDoor→ReadExecutor-call met de drie beurten: aangeboden twee setups, letterlijke unieke keuze, actuele globale inventaris plus exact gekozen setup, no-score-filter en bewaard botbesluit. Controleer dat inventory daadwerkelijk in dezelfde tooltrace zit, `setup_id` van de eigenaarresolver onveranderd blijft en het antwoord geen nieuwe planvraag of verzonnen scoregrens bevat. Negatieven: twee genormaliseerd gelijke namen, actuele inventory zonder gekozen ID, ander paar/market of parent, gefilterde/onvolledige inventory, onbekende letterlijke naam en een ID uit een andere eigenaar/conversatie. Behoud gewone vragen naar een plan, feedkaart en handelsacties op hun bestaande route.
