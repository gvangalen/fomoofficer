# Security en structurele bronreview — 4ddb237fe326c22e880eb869a72372739662657d

**Oordeel: NOT CLEARED (scoped source P2).** Dit is een read-only review van de schone commit tegen 27421a3942a40acfe295f110a50ce79502e2c9f7. Geen provider-, HTTP-, DB-, productie- of beschermde QA-run uitgevoerd. Een bronreview is geen runtime- of live-acceptatie.

## Gemeten blocker: uitgesloten actor/paar blijft bron van getypeerde botfeiten

`unique_held_paper_read_subject` in `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py` controleert `positive_catalog_symbol_mentions(message)` en `positive_trading_pair_mentions(message)`, maar niet een directe uitsluiting van dezelfde geselecteerde asset of hetzelfde paar. Daardoor kan een unieke gehouden Paper-positie alsnog de actor worden bij een vraag die die positie expliciet uitsluit. De nieuwe fallback in `finn_v2_run_service.py` bouwt vervolgens een intern bot-ID/paar-subject en voegt diens kas, waarde en kostprijs toe.

Eigen in-memory publieke repro op `backend/tests/fixtures/cfo_provider100_multicall_public_reads.json`, case `selected_bot_history_followup_sol` tweede beurt:

- Originele vraag + `Niet SOL/USDT.`: helper retourneert nog `(SOL/USDT, bot 12438)`. De volledige `_minimal_read_answer` eindigt als `clarification_required`, maar noemt alsnog €240 botkas, €8 positiewaarde, €10 kostprijs en SOL/USDT-feiten.
- Originele vraag + `Niet SOL.`: helper retourneert eveneens de SOL/USDT-bot; de volledige controller toont SOL/USDT-bronfeiten.
- Originele vraag + `SOL/USDT, niet SOL/EUR.` is een passende positieve scopecontrole: de helper kiest SOL/USDT.

De reparatiegrens is klein: een direct uitgesloten geselecteerde asset of geselecteerd paar mag geen `unique_held_paper_read_subject`-certificaat afgeven. Een niet-uitgesloten positief ander paar mag niet worden vervangen door de gehouden bot. De ruwe owner-portfolio en inventaris mogen beschikbaar blijven voor onafhankelijke accountfeiten en gerichte verduidelijking. Geen verandering aan acties of historische fill-koppeling nodig.

## Overige beoordeelde grenzen

- `coherent_marked_actor_read_projection` bewaart de oorspronkelijke evidence en verlangt eerst `current_owner_source_conflicts == empty`. Een latere nauwe `unverified_workspace_bot`-view met `bots=[]` telt niet als eigenaarbrede afwezigheid; aanwezige same-bot rijen worden volledig vergeleken, inclusief kas, hoeveelheid, waarde, kost en waarderingsvelden. Een volledige view zonder actor blokkeert de typed completion. Herhaalde identieke markeringen zijn toegestaan, afwijkende owner/bot-markeringen niet.
- De selected-bot route gebruikt een servermarkering alleen om de actor aan te wijzen; de complete setup/bot/strategy-bronnen, scoredekking, bronmoment, bedrag/valuta, entiteit en turn-contract worden opnieuw gecontroleerd. De ruwe trace blijft in het eindantwoord. Geen nieuwe action- of auth-route gezien.
- De accountprojectie koppelt de afzonderlijke `read_setup_market_matches` uitsluitend via setup-ID, symbol/pair/quote/market, opgeslagen band, kandidaatstatus en oudste bronmoment; zij claimt daaruit geen botbesluit of uitgevoerde order. Een ontbrekende/afwijkende completed match geeft geen score50-claim.
- Kalender-DCA 0–100 wordt als niet-onderscheidende scoreband beschreven. Het eerdere geplande besluit blijft apart van de huidige koopdag; de datum komt uit de portefeuilleread, niet de systeemklok. De bestaande bron- en turnguards blijven gelden.

## Eigen validatie en limiet

`/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q backend/fomoofficer-backend/backend/tests/test_cfo_provider100_multicall_projection.py`: **17 passed** (bestaande waarschuwingen). Dit dekt de nieuwe publieke fixture, niet de volledige backend. Eigen drie in-memory vervolgvraagproeven hierboven zijn aanvullend; geen bestanden in de repository gewijzigd. De door Build gemelde 2458 CFO- en 1319 runtime-passes zijn niet door mij uitgevoerd. Finale volledige gates en onafhankelijke inhouds-QA blijven nodig na een nieuwe bronpin.
