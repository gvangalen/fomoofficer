# QA-bronreview consent-foutcodes

**Scope: CLEAR voor exact `f990bcb73fea895b7698d7a875e75ee048bfd34d`; geen liveacceptatie of oorzaakclaim.** Base `32185f0db83076e3bdbe48ca9ebf2f7961e3463d`.

## Bevindingen

Geen blocker in de beoordeelde delta. Consent houdt de bestaande CSRF-, normale SID-, `session_active`-, `eligible_owner`- en `start_lease`-grenzen aan. Alleen na een afwijzing door `session_active` leest `consent_denial_reason` de eigen persistente SID/owner-rij en retourneert een vaste enum; een diagnostische fout valt gesloten terug op `SESSION_UNAVAILABLE`. De extra lezing kan geen lease of toelating verlenen. Positieve consent doet deze lezing niet. Stop en receipt blijven op de oude foutbody en route. Geen privé-SID, e-mail, token of exceptiontekst wordt aan de consentfout toegevoegd.

De nieuwe reden is een **classificatie van de weigering**, geen bewijs voor de eerdere productie-403. De reeds gemeten livepoging op oude bron blijft BLOCKED / UNTESTED; de exacte subvoorwaarde was toen niet zichtbaar.

## Validatie

- Exacte commit en drie gewijzigde bestanden gecontroleerd; `git diff --check` schoon.
- `test_finn_live_diagnostic_contract.py` met bestaande Pydantic2-validation-venv: **20 passed, 0 failed**. De tests dekken de oude non-consent foutbody, positieve route zonder diagnostische query, geweigerde eigenaar/SID/configvolgorde en vaste fallback zonder privéfouttekst.
- Geen productiecall, protected runner, providercall, andere test of bronwijziging door QA.

## Grenzen

Gerichte synthetische tests tonen de codegrens; ze bewijzen geen live Ops-binding, geen specifieke oorzaak van de oude HTTP403 en geen volledige releasekwaliteit. De apart door Root gemelde lokale PostgreSQL/HTTP-negatieven zijn niet door deze QA-run uitgevoerd en tellen niet mee als onafhankelijk QA-resultaat.
