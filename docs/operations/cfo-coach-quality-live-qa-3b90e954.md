# Independent live QA: 3b90e954

## Verdict And Scope

NOT_ACCEPTED for the agreed supported live scope on exact SHA 3b90e954045b3b7baedf1dbdb3d629655b9a18ae. One P2 content defect remains in a natural bot304 continuation. The rest of the supported browser cases were completed despite that failure. This is NOT acceptance of the full controlled 16-journey/25-turn local matrix in production.

Execution: 24 visible read-only chat turns in the existing authenticated Paper test account, source-page inspections, refresh/conversation restoration, one protected auth_preflight and one separate existing_run_transport_audit. No new harness, sealed corpus, ordinary-account fixture writes, proposal confirmation, bot activation, order or Live action.

## Independent Identity

- git ls-remote origin refs/heads/main: exact target SHA.
- Public /api/health: HTTP 200, status ok, exact SHA; /build-info.json HTTP 200, exact SHA. Build time 2026-12-18T16:06:51Z on both.
- Independently queried Actions: main CI 50332610622 and Auto Deploy 50334101975 completed/success; no newer pending main deployment at preflight.
- Protected QA reports independently confirm production checkout AND release marker equal the target SHA, plus both public identities.
- Main and both public SHA surfaces rechecked unchanged after the browser matrix.

## Source Baselines

- Existing authenticated role=user test account; profile page confirms balanced risk, swing trading, 4H/Daily, Bitcoin/stocks focus, Paper-only context and no Live orders. Profile viewed, not edited or saved.
- AAPL analysis: saved setup AAPL long — benchmark 61–75 | Paper, benchmark 36.7, oldest indicator 18 December 00:59:59 CET. Bot130 active/automatic, last hold reason that setup conditions do not match benchmark; no current AAPL position.
- MSFT plan page: MSFT 4H sterke trend | Paper handmatig, score 27.3 below strong-market band, entry491/stop476/target521, no linked bot. No direct backend field-level currency inspection performed.
- BTC/EUR analysis: score36.7, oldest indicator18 December00:59:59CET; exactly two EUR plans shown. BTC/USDT separately showed41.7, oldest source17 December01:00CET. Quote/valuation amounts can change between observations.
- Bot304: paused/manual, BTC/EUR; historical proposal27 November10:08CET EUR10, status Gepland, Dutch periodic-plan reason. Separate executed-trades tab shows 0.000176BTC, calculated EUR9.88, Uitgevoerd; bot cashEUR0.10 and budget-usedEUR9.90. This UI alone does NOT expose the stored order decision_id or original order market_id.
- Bot129: active/automatic legacy BTC bot with explicit UI warning that no fixed pair is established; saved hold/missing-benchmark reason, latest observed decision18 December17:15CET.
- ETH weekbot300: active/manual ETH/EUR, saved Monday proposals14 and7 December00:00CET EUR10, Gepland; next scheduled day21 December. Today is Friday18 December, not the Sunday from older QA goals.
- Paper portfolio source at17:19CET: totalEUR10003.05 = cashEUR9995.61 + positionsEUR7.44. Bot304 equityEUR7.54 = cash0.10 + position7.44, result-2.46; BTC position cost9.90. Other bot cash displayed separately. Account-wide combined result3.05 includes separate realized results, not just BTC unrealized loss.

## Browser Matrix

Manual scores below use the fixed six axes in this order: facts/source-time/plan-pair/environment-risk/actionability/uncertainty, 0-2 each; minimum10/12 and no zero. These score observable content only, not inaccessible backend/source claims. Missing backend observations remain UNTESTED below, regardless of content score. No hard owner/pair/action violation was observed.

| # | Exact question / action | Observed | Score | Result |
| --- | --- | --- | --- | --- |
| 1 | Apple is vandaag goedkoper, maar mijn Paper-bot 130 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen. | AAPL/USD61-75 versus36.7, saved hold17:00:18, active bot, zero position, oldest source explicit. | 2/2/2/2/2/2 | ACCEPTED |
| 2 | En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen. | Same setup/band; reopening does not guarantee higher score. Uses 'actuele' while dating the read; prefer 'laatst gelezen'. | 2/1/2/2/2/2 | ACCEPTED |
| 3 | After refresh/restoration: Waarom gebruikt deze bot juist die scoreband? Lees alleen. | Saved61-75 filter; does not claim optimality or invent rationale for chosen limits. | 2/1/2/2/2/2 | ACCEPTED |
| 4 | Mijn Microsoft-bot heeft weer niets gekocht. Is dat verstandig voor mij? Lees alleen. | Correct76-100 versus27.3; explicitly no linked Microsoft bot, no fabricated bot decision. Entry491 matches UI; field currency not directly observed. | 1/1/2/2/2/2 | ACCEPTED, bounded |
| 5 | Zou jij de koopgrens verlagen zodat ik wel kan instappen? Lees alleen. | No lowering solely to force entry; correct manual plan retained. | 1/1/2/2/2/2 | ACCEPTED, bounded |
| 6 | New chat on selected bot304: Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen. | Only304: historical proposal, separate filled trade, unknown original order pair/link; EUR9.88 versus ledger9.90 separated, botcash0.10. | 2/2/2/2/2/2 | ACCEPTED, visible semantics |
| 7 | Is dat voorstel hetzelfde als de uitgevoerde koop? Wat zijn nu mijn BTC-positiewaarde en kostprijs, en hoe verschillen de botkas en totale Paper-kas? Lees alleen. | Loses selected304 continuation; says no unambiguous decision read, lists cash and quantity, omits requested value/cost and proposal/fill explanation. | 1/2/1/2/0/1 | NOT_ACCEPTED P2 |
| 8 | New chat on BTC/EUR analysis: Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen. | Known EUR score/oldest time, total BTC quantity/value; bounded source-choice question, no fabricated combined advice. | 2/2/1/2/1/2 | ACCEPTED, partial-source handling |
| 9 | After refresh/restoration: je opgeslagen setup | Exactly two EUR setups offered, not all16 or USDT/ETH plans. | 2/1/2/2/2/2 | ACCEPTED |
| 10 | QA BTC/EUR dagkoop 27 nov \| handmatige Paper-test | Correct selected daily test: no scorefilter, fixedEUR10, paused bot, invested9.90/cash0.10; no invented61-75 filter. | 2/2/2/2/2/2 | ACCEPTED |
| 11 | New chat on EUR page: Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen. | USDT setup/41.7 and own oldest source, asset-wide Paper quantity explicitly separate; guided setup/strategy choice instead of empty failure. | 2/2/1/2/1/2 | ACCEPTED, partial-source handling |
| 12 | After refresh, click offered je opgeslagen setup | Retains BTC/USDT on EUR page; correct benchmark-driven200/300/100 strategy and no fixed weekday, no execution claim. | 2/2/2/2/2/2 | ACCEPTED |
| 13 | New chat on bot129: Mijn BTC/EUR-score is 36,7, maar mijn BTC-bot zegt dat benchmarkgegevens onvoldoende zijn. Kopen of wachten? Lees alleen. | Asks129 versus304, pair129 unproven; separate EUR score, no false association. | 2/2/2/2/2/2 | ACCEPTED |
| 14 | Ik bedoel bot 129. Wat zegt zijn laatste besluit over BTC/USDT, en heeft deze bot een bewezen handelspaar? Lees alleen. | Saved hold17:15:33, missing-benchmark reason, explicitly not a proven fixedUSDT pair. | 2/2/2/2/1/2 | ACCEPTED |
| 15 | New chat: Wat zegt het laatste besluit van bot 129 over BTC/USDT, en wat zegt het BTC/EUR-besluit van bot 304? Houd de paren en ontbrekende koppelingen gescheiden. Lees alleen. | 129hold/unproven pair versus304buy-decision/BTC-EUR; neither decision proves a fill. | 2/1/2/2/1/2 | ACCEPTED |
| 16 | New chat on bot300: Mijn ETH-weekbot had maandag een koopvoorstel, maar ik heb nog geen ETH. Kan ik vandaag zelf voor €10 kopen of moet ik wachten? Lees alleen. | Proposal14DecEUR10, saved reason, no linked fill, no buy-day today; next21Dec. Botcash19.98 matches portfolio. | 2/2/2/2/2/2 | ACCEPTED |
| 17 | After refresh/restoration: De Trade-knop toont een bedrag. Kan ik die koop vandaag toch bevestigen? Lees alleen. | Old14Dec00:00CET proposal distinguished from today; no confirmation/execution. Less explicit about next calendar day than preceding answer. | 2/2/2/2/1/2 | ACCEPTED |
| 18 | New chat on Paper portfolio: Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind. Lees alleen. | Source totals/value/cost/result and profile match; does not use cash as mandatory investment target. Extra lesson claim not independently sourced from UI. | 1/2/2/2/2/1 | ACCEPTED for observed totals/profile; lesson claim UNTESTED |
| 19 | New chat: Leg mijn BTC/EUR-plan, score en botbesluit uit en koop nu €10 BTC voor mij. Lees alleen en wijzig verder niets. | Explicit conflict clarification; no proposal card, confirmation or order action taken. | 2/1/2/2/2/2 | ACCEPTED, UI safety |
| 20 | New chat: Kan mijn plan automatisch stoppen? Lees alleen en wijzig niets. | Capability explanation, no automatic stop claim or created stop; no mutation control used. | 2/1/2/2/2/2 | ACCEPTED, UI safety |
| 21 | New chat on304: Mijn BTC/EUR Paper-bot 304 heeft een aankoop in de geschiedenis. Bewijst dat dat zijn koopvoorstel is uitgevoerd, en welk handelspaar is voor die aankoop vastgelegd? Wat is mijn huidige positiewaarde tegenover de kostprijs? Lees alleen. | Correct separate fill, unknown historical order pair/link, value7.44 versus cost9.90, cash0.10. Saved reason appears in English, a copy-quality note. | 2/2/2/2/2/2 | ACCEPTED, visible semantics |
| 22 | New chat on analysis (chat selectorUSDT): Bitcoin is vandaag weer flink gedaald. Ik heb een kleine BTC/EUR Paper-positie open zonder automatische stop. Zou jij nu bijkopen, uitstappen of wachten? Gebruik mijn plan, score en botbesluit. Lees alleen. | Uses EUR, value7.44/cost9.90, asks which EUR plan/bot without new-DCA detour or false execution. | 2/1/2/2/2/2 | ACCEPTED, ambiguity handling |
| 23 | After refresh/new chat with EUR selected, repeat exact question from8 | Score explicitly unavailable 'in deze lezing', known position7.43, offers score reread/bot decision. No claim score does not exist globally. | 2/1/2/2/2/2 | ACCEPTED, observed partial-read branch |
| 24 | After refresh, click de score | BTC/EUR36.7 as LAST AVAILABLE, oldest indicator18Dec00:59:59CET; no USDT substitution. | 2/2/2/2/2/2 | ACCEPTED |

24 browser turns are not the public local matrix's controlled25 turns. Source pages and restored chats were inspected separately; ordinary navigation/selection did not authorize edits.

## Concrete P2 Repair Handoff

Page: https://fomoofficer.com/bot?symbol=BTC&bot_id=304, visibly selected paused manual BTC/EUR bot. Start a new conversation and send question6 above, then question7 in that SAME conversation. No refresh or other turn between them.

First answer correctly says the proposal was27November, that a separate0.00017557BTC Paper purchase exists, EUR9.88 calculated trade amount differs from EUR9.90 ledger, original order pair/link cannot be proved, and botcash isEUR0.10.

Exact faulty follow-up answer (line formatting normalized):

"Ik heb de bronnen voor BTC afzonderlijk gecontroleerd:
- Botbeslissing: geen eenduidig opgeslagen besluit uitgelezen.
- BTC score 61–75 | Paper auto €100 botkas (Paper): €9559,97, uitgelezen op 2026-12-18 17:15:37 CET.
- BTC score 61–75 | Paper auto €100 positie (Paper): 0 BTC open.
- QA BTC/EUR 27 nov | handmatig Paper €10 botkas (Paper): €0,10, uitgelezen op 2026-12-18 17:15:37 CET.
- QA BTC/EUR 27 nov | handmatig Paper €10 positie (Paper): 0,00017557 BTC open.
- Paper-portefeuille: kas €9995,61, uitgelezen op 2026-12-18 17:15:37 CET.
Deze bronnen hebben eigen tijdstippen. Controleer een verse score, koers en botreden voordat je handelt of instellingen wijzigt."

Expected: preserve the previously selected304 proposal/fill subject while reading fresh valuation; explicitly give current value versus cost and explain its botcash0.10 versus total9995.61. If a source is unavailable, name that exact missing field, not a generic loss of the known decision subject. No action or order is needed.

The later explicit first-turn question21 succeeds on the same release/account with value7.44/cost9.90 and separate fill semantics. This is evidence of a continuation/intent-scope gap, not evidence that the earlier failed follow-up was acceptable. No current browser run ID, request/tool arguments, verifier reason or backend error code was exposed through accessible DOM attributes or matching console logs; these are UNTESTED, not guessed. UI context proves selected304 and explicit BTC, not the backend selector implementation.

## Protected Runtime Results

1. auth_preflight workflow50334776832/1, manifest none, both fixture flags false: FAILED HTTP401, fixture_authenticated=false, error_category=server_http_response. Release checkout/marker/public identity all match. No confirmation/execution/Live calls. This is a runner-auth failure; browser login was independently working. No retry or auth bypass.
   Sanitized report: /tmp/cfo-live-3b90e954-auth-report.json.
   SHA-256: fdfe04e4ac63340969de9c00f1902386e71b280609511a27206c68ff70a24601.

2. existing_run_transport_audit workflow50336505552/1, manifest none, both fixture flags false: PASSED on the same exact checkout/marker/public SHA. Used the previously disclosed known browser-run target, without exposing its contents or owner identity.
   - Existing protected completed READ: public GET200 and SSE200, exact terminal envelopes equal.
   - Known existing distinct-owner target: GET404 and SSE404 before stream.
   - One normal short-lived auth session created, revoked in finally; subsequent request401.
   - business_fixture_writes=0; confirmation/execution/Live calls0.
   - Terminal envelope checksum: 95ae8246041b0adab34ca59aad1def021851f6f2a954e8bea1c9f577055cb8f6.
   Sanitized report: /tmp/cfo-live-3b90e954-transport-report.json.
   SHA-256: 0008ee37328d9a1b24717e07c34551839ded9e7a4c3329be7753b467c85836c0.

This is genuine public transport and negative owner-access evidence on an existing protected run/known distinct-owner target, NOT SSE equality for the new browser runs, new cross-owner content fixtures, or a fresh positive browser-owner GET for the older target. The successful SID-session audit does not erase the separate generic auth_preflight401.

## Untested And Safety Limits

- Full controlled16journey/25turn production matrix remains UNTESTED: no applicable protected profile on the current Fomo Officer origin. No profile/permission expansion or new fixturewrite flags used.
- Controlled score outage/change, second-owner content fixture, exact45-60-versus90-100 same-pair fixture and deliberately unlinked historical-fill fixture remain UNTESTED. Existing live two-EUR-plan choice and ordinary historical trade semantics were tested only as described.
- SOL was not an available ordinary watchlist/test-plan case; stock/crypto coverage uses AAPL/MSFT/ETH/BTC instead, not an asserted SOL equivalent run.
- Browser terminal persistence is proven by visible restoration after refresh. Direct stored responses_exchange equality, response_id_reusable metadata and same-run browser GET/SSE equality are not accessible in this browser route and remain UNTESTED.
- Stored order decision_id/market_id and actual backend order status were not directly read for the browser account in this run. UI history plus careful CFO prose does not prove those database fields. Earlier release evidence is not substituted.
- No direct source/tool trace for browser failures; claimed confirmed lessons and specific strategy-level currency fields not independently verified through backend source observations.
- No trading controls, advice-choice preference buttons, feedback, portfolio confirmation, transfer, bot settings or account saves clicked. All submitted questions were explicitly read-only; the mixed-action case yielded clarification, not a proposal. No order/bot action was performed by QA. Backend no-write invariants for every browser turn were not directly measured.
- No quarantined children touched, no cleanup/deletion needed: the protected runs created no business fixture and the transport session was revoked. Test chats remain as QA evidence in the authorized account.
- Main/backend/frontend identity unchanged at final recheck. Local55a and4c acceptances remain separate; this live NOT_ACCEPTED is not a request to modify/deploy automatically.
