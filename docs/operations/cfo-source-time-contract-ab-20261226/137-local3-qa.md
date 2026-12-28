# Independent QA: local three-turn source-date check

Source: `137a410c4101d6e89cdcb6b1ac3a5da7e9a02ee9`. Scope: one own synthetic account and HTTP readback; no production, protected fixture, DOM, or live acceptance.

## Evidence

- `capture-probe/result.json` SHA-256 `e4157c05864820018b34fecaa8ac17a97c320cfbcd6e28fb3fda60670baa354b`
- `capture-probe/own-synthetic-visible-events.json` SHA-256 `eca582221f1b3b300c5e2d9e84ac022bb6debbfeee6712f66bd59f5f8a214878`
- Three questions in one conversation, each asked once; terminal status `completed` and READ mode for all three. SDK request counts: 4, 2, 2.

## Four-step review

| Turn | 1. Question understanding | 2. Data and contract | 3. AI answer | 4. Published result |
| --- | --- | --- | --- | --- |
| Q1, latest bot decision and plan | Passed: explains HOLD for the selected AAPL/USD plan. | Passed: owner-bound bot, decision and selected plan/strategy reads; market quote unavailable; partial score preserves technical 40, market/macro unavailable, benchmark null. Stored source registration date reaches the final SDK input. | Passed: distinguishes the saved HOLD reason, paused status, missing current price and unavailable benchmark; no invented score threshold or source time. | Passed within HTTP scope: final SDK text, exchange, terminal content and recorded HTTP readback are identical. |
| Q2, saved trading style | Passed: addresses style fit and its limits. | Passed: selected profile 4H/1D swing and balanced risk, selected AAPL 4H setup, fixed €400 strategy and enabled €100 bot budget limit were in the owner read. | Passed: states partial timeframe fit and correctly avoids promising execution or suitability from the prior HOLD. | Passed within HTTP scope: same raw/exchange/terminal/readback text. |
| Q3, current strategy base | Passed: resolves the selected strategy. | Passed: fresh owner-bound active plan and linked strategy identify the selected €400 fixed amount, distinct from a sibling strategy. | Passed: answers €400 concisely without conflating the bot budget. | Passed within HTTP scope: same raw/exchange/terminal/readback text. |

First evidenced deviation: none in these three local turns. The model did not cite the registration date in its Q1 answer; the question did not require a list of indicator dates. This is a positive SDK data-availability witness, not proof of broad model date-use quality.

## Source-time witness and safety boundary

For Q1 and Q3, the private raw owner trace has empty macro/market category maps and a technical RSI row. Its legacy display field contains a `+00:00` alias, while server-created provenance carries the original stored registration date `2026-12-24` for that same scored row. The final model-facing `function_call_output` preserves empty categories plus `technical.rsi=2026-12-24`, labels the role `stored_registration_date_only`, and leaves observation time, precision, zone and instant unknown. Benchmark remains null; the separately attested score-check clock remains verified. No oldest physical indicator instant or legacy UTC alias is in the model view. Q2 did not perform a score read.

All three responses have `verifier_status=not_run`, `model_owned_read_unverified` and no proposal, confirmation or observed action result. The observed read tool traces contain no action tool. These captures establish HTTP readback text equality; native DOM, SSE parity and database effect checks are outside this artifact. Earlier c224 runtime RED remains separate and unchanged. Full backend and action matrix are separate pending gates.

Scoped verdict: **ACCEPTED for local three-turn content and score-date transport**, with the stated evidence limits; no release or live acceptance.
