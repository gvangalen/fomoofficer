# Support in FOMO Beheer

## Reikwijdte

Ga naar Beheer → Support (`/admin/support`). Eén aangewezen, actieve en geverifieerde beheerder heeft toegang tot één aparte postbus. Een algemene beheerrol alleen is onvoldoende. De webpagina vraagt gegevens pas na sessiecontrole op. Bij een verborgen tab verdwijnt de inhoud uit het scherm. Sla wijzigingen eerst op.

Deze versie maakt Nederlandstalige concepten met lokale antwoordregels voor wachtwoordherstel, bevestigingsmail en een verduidelijkingsvraag. Bij bepaalde gevoelige onderwerpen blijft het concept leeg. Lees alle mail zelf en beoordeel de identiteit en de inhoud. Een e-mailadres is op zichzelf geen bewijs van identiteit. Gebruik voor gevoelige gevallen de normale afzonderlijke verificatieprocedure. De regels kunnen nooit een account opzoeken, rechten wijzigen, handelen of zelfstandig mailen.

**Abonnementsgrens.** Nul externe modeloproepen. Er is geen generatieve verwerking, private ChatGPT-sessie, browserautomatisering, API-fallback of route naar betaalde credits in deze module. Een toekomstige generatieve agent vereist apart bewijs van de juiste persoonlijke werkruimte, afdwingbaar uitsluitend inbegrepen gebruik en passende verwerking van klantgegevens. Bij ontbrekend bewijs blijven lokale antwoordregels beschikbaar.

## Voor ingebruikname

1. Controleer met de beheerder van de bestaande postbus of een aparte support-inbox met IMAP over TLS op 993 en SMTP over TLS op 465 met eigen aanmeldgegevens beschikbaar is. De huidige adapter ondersteunt wachtwoord- of appwachtwoordauthenticatie met een e-mailadres als gebruikersnaam. Bij verplichte OAuth of alleen een andere transportmodus is een provideradapter nodig. Houd de providerbeveiliging intact.
2. De bestaande releasevolgorde bevat `backend/scripts/migrations/2027_01_01_support_inbox.py`. Controleer migratie en rechten eerst in een afzonderlijke testomgeving. Standaard staan invoer en verzending uit.
3. Configureer alleen in de beveiligde backendomgeving. Houd geheimen buiten git, chat, logs, werkstations van andere agents en publieke webvariabelen. Gebruik een eigen postbus, los van registratie- en herstelmail. Stel de timer in vóór de eerste import. Geef de timer uitsluitend leestoegang tot de postbus en geen SMTP-geheim.
4. Test eerst met eigen proefadressen en synthetische berichten. Controleer de route vanuit een aangemelde eigenaarsessie en de weigering van een tweede beheerder. Activeer uitgaand verkeer afzonderlijk en laat de eigenaar één afgesproken proefantwoord goedkeuren en versturen. Controleer daadwerkelijke ontvangst, de geadresseerde en de exacte platte tekst.

| Servervariabele | Doel |
| --- | --- |
| `SUPPORT_OWNER_USER_ID` | Positief intern gebruikersnummer van de aangewezen beheerder |
| `SUPPORT_ENABLED` | Alleen de letterlijke waarde `true` opent de inbox |
| `SUPPORT_ADDRESS`, `SUPPORT_USERNAME` | Vast afzenderadres en optioneel afzonderlijk postbusaccount, standaard hetzelfde adres |
| `SUPPORT_CONTENT_KEY` | Eigen Fernet-sleutel uit de geheime opslag. Houd deze stabiel en gescheiden van de database |
| `SUPPORT_IMAP_HOST`, `SUPPORT_IMAP_PASSWORD` | Servernaam zonder schema of poort en eigen inkomende aanmelding |
| `SUPPORT_POLL_ENABLED` | Alleen voor de onderhoudstaak. Bij `true` ook ophalen, anders alleen opschonen |
| `SUPPORT_SMTP_HOST`, `SUPPORT_SMTP_PASSWORD`, `SUPPORT_SEND_ENABLED` | Apart verzendrecht. Alleen `true` en volledig ingestelde uitgaande verbinding maken de verzendactie beschikbaar |

## Accountpostbus naast Support

Selecteer in Beheer → Support de postbus noreply. Open een bericht met de knop ernaast. Alleen de aangewezen beheerder mag de inhoud ophalen. De berichtverwijzing is 30 minuten geldig. Vernieuw bij een verouderde lijst of gewijzigde postbus de lijst opnieuw. De mailserver blijft de enige opslag voor deze berichten. Afzender, onderwerp en tekst worden pas bij openen opgehaald, zonder de leesstatus te wijzigen. Het gaat om onbetrouwbare afzenderinformatie. De tekstweergave beperkt berichtgrootte en schermt herkenbare links en codes af. Er is geen garantie dat elk mogelijk geheim herkenbaar is. Bijlagen, ingesloten berichten en externe bronnen worden niet weergegeven. Versturen en delen met de Supportagent zijn voor deze postbus uitgesloten.

Registraties tonen de nog bestaande accounts die in de afgelopen 24 uur zijn aangemaakt en geen verwijderverzoek hebben, plus het aantal daarvan met bevestigd adres. Deze telling is onafhankelijk van mailbezorging, kopieën, herhaalde aanvragen en bezorgmeldingen. De bestaande uitgaande accountmail blijft gescheiden van goedgekeurde supportantwoorden.

Bij het openen van Support haalt de geverifieerde eigenaar één begrensde reeks binnen. Druk op **Inbox synchroniseren** voor volgende berichten en om later binnengekomen vragen op te halen. Bij een importstoring blijven eerdere concepten beschikbaar. Een vraag die eerder werd opgehaald wordt nooit opnieuw als nieuw concept geïmporteerd. De lokale Supportagent beoordeelt onderwerp en tekst volgens vaste regels. Voor herkenbare vragen over toegang, koppelen of technische storingen verschijnt een aanpasbaar concept. Bij een mogelijke accountinbreuk of een gevoelig verzoek beslist de beheerder zelf. De automatische route roept geen generatief model aan en kan geen bericht goedkeuren of versturen.

## Ontvangst en onderhoud

Vanuit de backendwerkmap voert `python -m backend.scripts.support_maintenance` één ronde uit. Plan deze taak bijvoorbeeld iedere vijf minuten, zonder overlappende uitvoeringen. Controleer exitstatus en uitsluitend aantallen. De taak verzendt nooit. Houd het opruimen actief wanneer synchronisatie uitstaat. De taak verwijdert maximaal 1.000 lokale exemplaren per ronde na 30 dagen vanaf import. Herhaal bij achterstand. De oorspronkelijke inbox en de back-uptermijn vallen onder hun eigen beheer. De server bewaart afzender, onderwerp, vraag en antwoord versleuteld. Tijdstippen, technische berichtnummers, eigenaar en fase zijn zichtbaar in de database. Zet registratie van request-/response-inhoud en sessieopnames voor Support uit.

Handmatig ophalen via **Inbox synchroniseren** en de timer gebruiken dezelfde postbuscursor. De eerste synchronisatie kijkt naar de laatste 50 UID-posities, daarna tot 50 nieuwe berichten per ronde. Alleen recente mail (30 dagen, maximaal 256 KiB en 16.000 tekens platte tekst) komt in aanmerking. Onleesbare, te lange of uitsluitend HTML-berichten kunnen worden overgeslagen. Controleer overgeslagen berichten in de oorspronkelijke postbus. Afwijkende antwoordadressen, automatische post en bepaalde bijlagen kunnen een dossier blokkeren. FOMO opent geen bijlagen, haalt geen externe afbeeldingen op en wijzigt de leesstatus in de postbus niet. Bij een veranderde UIDVALIDITY of wissel van mailbox eerst handmatig afstemmen om dubbele import te voorkomen. Verwijder hiervoor geen cursor.

## Goedkeuren en versturen

De ontvanger is de oorspronkelijke afzender. De eigenaar kan een voorstel bewerken, opslaan en goedkeuren. Een wijziging vraagt opnieuw om akkoord. Goedkeuren en versturen vereisen een recente directe aanmelding (30 minuten). Een goedkeuring verloopt na 30 minuten. Sla dan het gecontroleerde antwoord opnieuw op en keur het opnieuw goed.

Alleen **Versturen** biedt de goedgekeurde versie aan de mailserver aan. Een unieke verzendclaim wordt eerst opgeslagen. Controleer bij een onzekere uitkomst de mailbox of de transportregistratie van de provider. Na twee minuten wordt een achtergebleven verzendpoging als onzeker getoond. Er is geen automatische herhaling. Een positieve SMTP-reactie betekent dat de mailserver het antwoord heeft aangenomen. Voor daadwerkelijke bezorging is aparte bevestiging nodig.

## Productiekoppeling Mijndomein

De koppeling is afgebakend tot de zelfstandige postbus `support@fomoofficer.com`. Het beheerportaal van Mijndomein en de afzonderlijke aanmelding van de postbus zijn gescheiden. Houd de postbus actief. Gebruik in de webmail bij Instellingen → Apparaten een eigen intrekbaar appwachtwoord voor ‘FOMO Beheer’. Gebruik nooit een beheerwachtwoord, ander postvak of verzendaccount. Geef de waarde uitsluitend in de afgeschermde terminal van de bevestigde server op, buiten chat en logs.

1. De beheerder controleert bij de geverifieerde uitrol dat de tabellen er zijn, dat de beheerder die de postbus mag gebruiken geverifieerd is en dat voor deze installatie geen concurrerende `SUPPORT_*`-variabelen zijn ingesteld. Controleer het SSH-hostkenmerk. Bestaande rechten en postbusinstellingen blijven leidend.
2. Voer onder de servicegebruiker in de backendomgeving met het productieprofiel en de bestaande beveiligde databaseconfiguratie interactief `python -m backend.scripts.setup_support_mailbox` uit. Voer uitsluitend je eigen geverifieerde FOMO-beheeradres en het appwachtwoord verborgen in. Bevestig zelf met KOPPELEN. Het proces controleert de eigenaar, test de twee aanmeldingen en opent de inbox alleen-lezen. Het haalt hierbij geen mailinhoud op en verstuurt geen proefbericht. Bij fouten volgt uitsluitend een vaste foutcode.
3. Na geslaagde controle zet de operator één nieuw profiel in `~/.secrets/fomo-support/mijndomein.json` buiten git, met eigen map 0700, bestand 0600, een nieuwe inhoudssleutel en één vast eigenaarsnummer. Het bestand is een servergeheim. Het mag niet in een bewijsstuk of supportticket terechtkomen. Een ontbrekend, gedeeld, beschadigd of al bestaand profiel wordt nooit automatisch overschreven. Beveilig de sleutel afzonderlijk voor herstel. Bij intrekking het apparaat bij de provider intrekken en het profiel gecontroleerd buiten werking stellen. Behoud de inhoudssleutel voor nog geldige versleutelde berichten.
4. Met `python -m backend.scripts.support_maintenance --check both` worden alleen aanmeldingen en IMAP-metagegevens gecontroleerd. De eerste import gebeurt handmatig. Bij elk concept zijn er twee afzonderlijke acties. De onderhoudstaak mag nooit verzenden. Het privémodel en andere generatieve diensten zijn uitgesloten.
5. Voor een beheerde omgeving met uitsluitend omgevingsvariabelen is het alternatief `SUPPORT_PROVIDER=mijndomein` plus `SUPPORT_MAILBOX_APP_PASSWORD`, eigenaar, inhoudssleutel en expliciete schakelaars. Gebruik dan geen generieke host-, adres- of aanmeldvelden. De host ligt voor beide verbindingen vast op `mail.mijndomein.nl`. Bij conflicten blijft de koppeling dicht. In het operatorprofiel staat ophalen per timer aanvankelijk uit. Voer de onderhoudstaak onder dezelfde gebruiker en hetzelfde productieprofiel uit voor de bewaartermijn. Een timer buiten de applicatie moet apart worden bewaakt.
