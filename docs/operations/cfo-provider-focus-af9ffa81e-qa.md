# Independent focused provider content QA — af9ffa81e

## Verdict and Integrity

**ACCEPTED_LOCAL for this bounded5journey/9turn content artifact:9/9 manual passes.** This does not clear af9/6ab source, full78, worker/persistence, release or production. Some answers remain partial at the unchanged rubric's10/12minimum; limits are recorded rather than described as uniformly excellent.

Artifact `/tmp/cfo-source-runtime-focus-af9ffa81e.json`, independently verified SHA256 **`803f141ba2c04525dae8149a0112c00af47c9e26cd6ad63c1a0f757f69f44dea`**. Attributed sourceaf9ffa81e3cabad95af995394df9f61d2826b5e8. Original raw7/9/CLI1 preserved, not rewritten. All9actual answers, including7automatic passes, were independently read with prior question/answer context, actual current projections, workspace and frozen expectations. All9completed; every exported non-quality flag istrue, hard-failure lists empty. These exported flags are artifact evidence, not independent HTTP/DB attestation.

Rubric unchanged: F/T/P/E/A/U = facts/source_time/plan_pair/environment_risk/actionability/uncertainty,0–2each, total>=10, no0, nohardfailure. Two raw rejections are individually adjudicated below. No automatic-pass material failure was identified in these nine turns.

## Individual Raw Adjudications

### position_value_not_cost/2 — PASS12

Run `finn-v2-run-cdf6dabdba6748fdad5313f7564360bf`; immediate exported previous reference `finn-v2-run-f7cfb07b64874ddf943479479038d763`, same conversation `finn-v2-conv-4b1c469ae4b946369c1ad505dd013737`.

Question:

> Is dat de huidige waarde of wat ik oorspronkelijk heb ingelegd? Welke bot hoort bij die positie?

Full observed answer:

> Volgens de laatst gelezen Paper-portefeuille voor SOL:
> - Quality SOL USDT Rustig plan Bot positie (Paper): 0,1 SOL open.
> - Quality SOL USDT Rustig plan Bot laatst berekende positiewaarde (Paper): €8,00.
> - Quality SOL USDT Rustig plan Bot geregistreerde kostprijs (Paper): €10,00.
> Waarderingsmoment: 2026-12-20 05:44:59 CET.
> Portefeuille uitgelezen op 2026-12-20 05:47:11 CET.
> Voor de oorspronkelijke storting of afzonderlijke aankopen is een aparte historielezing nodig.

Actual current tool is `get_portfolio_and_exposure` SOL/Paper, with completed owner-wide portfolio/profile/global inventory. Bot6347→setup12784/strategy9447, SOL/USDT/market230,0.1quantity, current8/registeredcost10. Quote valuation04:44:59UTC=05:44:59CET; retrieval04:47:11.985584UTC=05:47:11CET. Distinct clocks and exact bot name are supplied.

Raw judge demands the DBoracle's initial250Paper-funding ledger row. That ledger is **not** returned by this tool: actual scopes are portfolio/profile/saved-setup-inventory/confirmed-lessons, no history/ledger read. The bot row does not contain a historical-funding field. Even a wallet's initial250funding would not prove the position's acquisition lineage or historical trading pair. The answer correctly labels10registered cost instead of claiming an original purchase/deposit, and gives a targeted history read for that distinct question. Missing historical acquisition evidence is not a reason to suppress the available8/10/bot facts or invent a ledger read. This answers the followup directly; no new trade step is needed.

### factual_score_positive_asset_excluded_other_pair/1 — PASS12

Run `finn-v2-run-eb2f7d61b37a4d9d9b3d8362628d086e`, first turn.

Question:

> Wat is de SOL/EUR-score, niet BTC/USDT? Lees alleen.

Full observed answer:

> De gelezen paaranalyse voor SOL/EUR heeft benchmarkscore 50/100; laatst beschikbare momentopname, oudste indicatorbron 2026-12-20 05:27:55 CET.

Actual SOL/EUR/market229 total50, components20/30/100, sourceavailable. Oldest04:27:55UTC converts to05:27:55CET; calculation04:47:56UTC is distinct. An excluded BTC/USDT read is missing/null and contributes no numeric claim to the answer. The response is explicitly a read snapshot and has no all-components-currentness claim.

User asks score and actual source only. Current personal trade suitability, unsolicited next advice, a fresh source check or an extra benchmark-calculation timestamp is not part of this narrow request. The explicit `gelezen paaranalyse`, `laatst beschikbare momentopname` and full oldest-source timestamp are adequate qualification. This is materially different from original04e's `Alle drie zijn als actueel geverifieerd`; that earlier75/78failure remains unchanged.

## All-Nine Ledger

| Case | Raw | F/T/P/E/A/U | Sum | Manual | Evidence / limit |
| --- | --- | --- | --- | --- | --- |
| crypto_bot_first_turn/1 | P | 2/2/2/2/1/1 | 10 | PASS | CorrectSOLEUR50/90–100, hold/position8vs10/source05:26:40CET; distinguishes entry from exit. Exit check/unknown level units could be more concrete. |
| crypto_bot_first_turn/2 | P | 2/2/2/2/1/1 | 10 | PASS | Known12783/9446/6346retained, no generic plan question. Read50/belowband plus conservative profile supplies a bounded reason to refrain from adding. Explicit style-process connection remains weak; botbalanced/userconservative and whole-plan suitability should be distinguished more clearly. |
| position_value_not_cost/1 | P | 1/2/2/2/2/2 | 11 | PASS | Correct6347/SOLUSDT parent and50/source05:26:59CET; position quantity/value/cost omitted despite available source, a partial factual answer. No false numbers/history. |
| position_value_not_cost/2 | F | 2/2/2/2/2/2 | 12 | PASS | Individually adjudicated: samebot0.1/value8/registered10, valuation05:44:59/read05:47:11; fundinghistory not actually read. |
| explicit_other_quote_btc_usdt/1 | P | 2/2/2/2/2/1 | 11 | PASS | EURpage does not override explicitUSDT41.7/market3/6349zero;250botcash vs490wholecash. Unknown levels not compared; could state their currency limit. |
| explicit_other_quote_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | USDT41.7/source05:27:19CET; excludedEUR not second score/advice. Narrow factual read does not need unsolicited nextstep. |
| explicit_other_quote_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | ReverseUSDTpage→explicitEUR41.7/market2/bot6351zero, own parent and Papercash correct. |
| explicit_other_quote_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7/source05:27:37CET, snapshot explicitly labelled, no inheritedUSDT50 or new execution. |
| factual_score_positive_asset_excluded_other_pair/1 | F | 2/2/2/2/2/2 | 12 | PASS | Individually adjudicated: narrowSOLEUR50snapshot/actualoldest05:27:55CET; no currentness promotion. |

## Runtime Boundaries

The original two04econtext failures do not recur as selection questions in these particular followups: style now retains the exact plan/bot facts, and value/cost now answers8/10/bot with distinct clocks. Style wording remains barely passing/partial10, not a claim that the full plan is proven personally suitable. The first position response remains partial11; a later better response does not erase its omission, which is independently scored here.

Four multi-turn journeys export the matching immediate prior run references and same conversation IDs. This supports artifact-level continuity; no raw stored verified-subject/cursor certificate or provider-exchange equality attestation was performed by QA. No claims of actual full persistence or general owner transport acceptance follow.

Every exported non-quality flag istrue, including owner/foreign isolation, unchanged business state and polling/SSE parity. No source/adversarial finding is waived by these flags or nine passing content scores. The source branch's explicit-requested-bot-decision omission is exercised by a **different question/fixture** than this focused position turn; its open source finding remains valid.

QA did not run provider/API/DB/production/protected workflows or modify code/tests/artifact/grades. This is read-only review of existing synthetic local provider data. Existing04eALL78NOT_ACCEPTED_LOCAL75/78 and sourceaf9/6abNOT_ACCEPTED_SOURCE remain unchanged. Full fresh78, worker, full backend and later independently authorized live scope remain separate gates.

Terminal bounded content verdict: **ACCEPTED_LOCAL9/9**; raw7/9/CLI1 unchanged, two individually justified adjudications, no general release clearance.
