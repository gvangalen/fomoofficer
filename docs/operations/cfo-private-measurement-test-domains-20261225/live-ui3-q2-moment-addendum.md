# Beurt 2: bronmomenten in reeds bewaard QA-bewijs

De serverterminal meldde `source_moment_conflicts_with_source`. De QA-export bevat de vaste reden, de zichtbare modeltekst en de bronresultaten, maar **geen** `rejection_details`, `source_moment_rule`, `source_moment_facts` of gevalideerde claim-bronmomentparing. De exacte regel en botsende velden zijn daardoor niet vast te stellen uit deze capture. Er is geen nieuwe call gedaan.

De modeltekst claimde een **laatst beschikbare** benchmarkscore van 40 en dat de koersbron verouderd was toen de bot een hold vastlegde. Die tekst noemde geen exacte kalenderdatum of tijd voor de score of koers. De gelezen bronrollen bevatten afzonderlijk:

- Score-reportdatum: `2026-12-25`; oudste indicatorbron: `2026-12-23T23:59:59+00:00` (24 dec 00:59:59 CET).
- Marktkoers opgeslagen bronmoment: `2026-12-24T18:00:00+00:00`, met `source_observed_zone_verified=false`. De oorspronkelijke leverancierstijdzone is hiermee niet bewezen.
- Botstatus laatste beslissing: `2026-12-25T11:00:33+00:00`; historisch beslisitem: `2026-12-25T11:00:33.697558+00:00`, met `legacy_naive_utc_convention` en `decision_time_zone_verified=false` voor dat item.

Dit zijn waargenomen bronvelden, geen bewezen conflictpaar. De servercode kan de eerdere antwoordcontext of huidige bronmomentclaims controleren; de export vermeldt niet welke tak of regel afwees. Daarom blijft het onderscheid tussen een terechte bronconflictweigering en een onjuiste verifierafwijzing **niet vast te stellen**. De ongerelateerde herstelvraag naar uitvoeringsdatum/ID als gepubliceerd antwoord blijft wél rechtstreeks bewezen.
