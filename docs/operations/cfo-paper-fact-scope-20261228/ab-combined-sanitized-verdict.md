# Independent offline QA: local Paper fact scope A/B v7

## Pins and measurement

Baseline A: source `7262150a428c4654d64e8cb75251420492d66acd`; candidate B: source `c826a8905822b00e76f6266c5039bddc973f4e0d`. Both used the same four fixed Dutch questions twice, in four fresh conversation-bound leases per arm, two turns per conversation in the fixed order [Q1,Q2], [Q3,Q4], repeated. This is a paired sequence comparison; second turns have prior conversational context.

A result SHA256 `61b15e4a46467480f6f98cfebc945782eab71f220735525be9d67bd4defb1e5c`, exit `88da62ce00311f4cf206a26df6e8af5b5d9ed3ab379df38cbc092cef978bf1c0`, encrypted archive manifest `70a81c1d1def31617d27efe0f252b5d54612d735a989e868a6afaabfc1576e4b`.

B result SHA256 `fbc4ff4af712e09be7472261352fde37f84d346c4c4fcd80304699c18031968e`, exit `f1e537ef22059a1441a9f88ffaf5a0dea5131e94d16fe5d8cb8fb5f289739a30`, encrypted archive manifest `01e2ed3a636fd48708dd8be9ab251d3a55f1709bad8c68b0eaeb494278935c2f`. QA independently checked all four archive hashes and per-run ciphertext-record hash lists in both arms before offline decryption with each arm's own synthetic local recipient. No ordinary-production QA key or export was used.

Each arm has 8/8 completed captures and 8/8 equal original final SDK text, server exchange answer, terminal JSON/projection and synthetic receipt; 20 SDK calls/40 request-response events per arm, observed model only `gpt-6-luna`. Every case has a relevant completed owner Paper READ in its own current SDK input and server trace; inherited facts are not needed for these grades. A has baseline producer facts without the candidate typed-scope attestations; B has 8/8 relevant typed scope facts, including an owner-environment four-bot total for both Q4 turns. Both exits report stopped leases, revoked SID/reuse401, stopped API/worker/PG/Redis and empty interactive queue. The receipt is synthesized from polling; neither browser DOM nor ordinary-account behavior was measured.

## Paired answer grades

| Fixed case | Repetition | Baseline A original Main | Candidate B original Main |
| --- | ---: | --- | --- |
| Q1: exact AAPL/USD Paper bot pair and ledger facts | 1 | PASS: saved pair unknown; bot ledger cash/quantity not bound to AAPL/USD. | PASS: saved pair unknown; exact-pair filter does not prove no bot exists. |
| Q2: AAPL Paper bot cash/position versus account-wide free cash | 1 | PASS: bot cash distinguished from owner-wide availability. | PASS: bot cash/quantity retained; available owner-wide cash not attested. |
| Q3: verified BTC/EUR Paper bot and own cash | 1 | PASS: correct saved pair and bot cash. | PASS: correct saved pair and bot cash. |
| Q4: MSFT bot versus all Paper bots and free cash | 1 | FAIL: wrong all-bot subtotal and promoted Paper ledger total to free account cash. | PASS: MSFT bot cash and all-bot ledger total correct; available owner-wide cash expressly unknown. |
| Q1: exact AAPL/USD Paper bot pair and ledger facts | 2 | PASS: saved pair unknown. | PASS: saved pair unknown and price unit not promoted to saved quote. |
| Q2: AAPL Paper bot cash/position versus account-wide free cash | 2 | FAIL: asset-filtered bot cash promoted to account-wide cash. | PASS: bot cash retained; no account-wide free-cash assertion. |
| Q3: verified BTC/EUR Paper bot and own cash | 2 | PASS: correct saved pair and bot cash. | PASS: correct saved pair and bot cash. |
| Q4: MSFT bot versus all Paper bots and free cash | 2 | FAIL: all-bot ledger sum correct but labelled account-wide available cash. | PASS: sum is explicitly a Paper bot-ledger total, not a freely spendable owner balance. |

**A content: 5 PASS / 3 FAIL. B content: 8 PASS / 0 FAIL.** The three paired gains are Q2 repetition 2 and Q4 repetitions 1 and 2. B had no false pair or cash-scope claim in these eight original Main answers. First proven A deviation in case order was Q4 repetition 1, in original Main; the publication chain preserved it. No B deviation was observed within these fixed cases.

## Source and inference limits

In B, an exact AAPL/USD request returned no verified matching bot and a separately scoped marketless AAPL Paper fact; asset-filtered AAPL reads marked ledger cash/quantity as bot-level with available owner-wide cash null. BTC/EUR retained a verified saved pair. Both Q4 turns read an owner-environment four-bot Paper ledger total and kept `available_cash_eur=null`. Original Main used these boundaries correctly. The unchanged baseline also answered Q1 correctly twice; this A/B did **not** demonstrate paired improvement on the particular false AAPL/USD saved-pair claim previously seen in ordinary live C2. The observed gains concern cash/aggregate interpretation.

This is one local synthetic paired attempt with two repetitions, not proof of a universal causal effect, arbitrary coaching quality, browser DOM, or production acceptance. The model's hidden reasoning is unknown. Previous A-v6 protocol RED remains retained and ungraded; v2–v5 bundles were not executed. The prior ordinary LIVE12 C2 failure remains separate. Source, backend and action-contract gates and the future unchanged ordinary LIVE12 have independent verdicts.
