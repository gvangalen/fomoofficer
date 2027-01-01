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

## Ontvangst en onderhoud

Vanuit de backendwerkmap voert `python -m backend.scripts.support_maintenance` één ronde uit. Plan deze taak bijvoorbeeld iedere vijf minuten, zonder overlappende uitvoeringen. Controleer exitstatus en uitsluitend aantallen. De taak verzendt nooit. Houd het opruimen actief wanneer synchronisatie uitstaat. De taak verwijdert maximaal 1.000 lokale exemplaren per ronde na 30 dagen vanaf import. Herhaal bij achterstand. De oorspronkelijke inbox en de back-uptermijn vallen onder hun eigen beheer. De server bewaart afzender, onderwerp, vraag en antwoord versleuteld. Tijdstippen, technische berichtnummers, eigenaar en fase zijn zichtbaar in de database. Zet registratie van request-/response-inhoud en sessieopnames voor Support uit.

Handmatig ophalen via **Inbox synchroniseren** en de timer gebruiken dezelfde postbuscursor. De eerste synchronisatie kijkt naar de laatste 50 UID-posities, daarna tot 50 nieuwe berichten per ronde. Alleen recente mail (30 dagen, maximaal 256 KiB en 16.000 tekens platte tekst) komt in aanmerking. Onleesbare, te lange of uitsluitend HTML-berichten kunnen worden overgeslagen. Controleer overgeslagen berichten in de oorspronkelijke postbus. Afwijkende antwoordadressen, automatische post en bepaalde bijlagen kunnen een dossier blokkeren. FOMO opent geen bijlagen, haalt geen externe afbeeldingen op en wijzigt de leesstatus in de postbus niet. Bij een veranderde UIDVALIDITY of wissel van mailbox eerst handmatig afstemmen om dubbele import te voorkomen. Verwijder hiervoor geen cursor.

## Goedkeuren en versturen

De ontvanger is de oorspronkelijke afzender. De eigenaar kan een voorstel bewerken, opslaan en goedkeuren. Een wijziging vraagt opnieuw om akkoord. Goedkeuren en versturen vereisen een recente directe aanmelding (30 minuten). Een goedkeuring verloopt na 30 minuten. Sla dan het gecontroleerde antwoord opnieuw op en keur het opnieuw goed.

Alleen **Versturen** biedt de goedgekeurde versie aan de mailserver aan. Een unieke verzendclaim wordt eerst opgeslagen. Controleer bij een onzekere uitkomst de mailbox of de transportregistratie van de provider. Na twee minuten wordt een achtergebleven verzendpoging als onzeker getoond. Er is geen automatische herhaling. Een positieve SMTP-reactie betekent dat de mailserver het antwoord heeft aangenomen. Voor daadwerkelijke bezorging is aparte bevestiging nodig.
