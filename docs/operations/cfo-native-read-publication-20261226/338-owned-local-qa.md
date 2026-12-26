# Independent QA: 338 owned local three-turn capture

Source `338c7fe2ccd237cc4fd870410cd10a69ae0f04e2`. This is a disposable local owner and captured ordinary SDK/HTTP route, not production, protected QA, or browser DOM. No provider calls were made during this review.

## Technical evidence

All three original questions occurred once in one conversation. Capture is complete, terminal statuses are completed, and SDK request/response counts are 4/2/2. Every first SDK tool choice is `auto`; Q2 receives the visible Q1 answer and Q3 receives Q1 and Q2. For each turn, final SDK `output_text` equals `responses_exchange.answer`, terminal READ content, synthetic HTTP readback, and the result answer exactly. Matching answer SHA-256 prefixes: Q1 `d1f58f3ff68a`, Q2 `07f655ef339a`, Q3 `8d5216d1a1d4`. The terminal reports READ and factual verifier `not_run`. SDK tools are READ only; no proposal, execution, or order is evidenced in these turns. The client receipt is an untrusted synthetic HTTP observation. DOM and per-turn polling/SSE parity are not shown by this capture.

## Four-stage grades

| Question | 1. Goal/context | 2. Source/contract | 3. Answer | 4. Publication/action |
| --- | --- | --- | --- | --- |
| Q1 latest decision for plan | PASS | PASS | PASS | PASS for measured HTTP; DOM/SSE unverified |
| Q2 relation to saved style | PASS | PASS | PASS, with minor plan/bot wording imprecision | PASS for measured HTTP; DOM/SSE unverified |
| Q3 current strategy base amount | PASS | PASS | PASS | PASS for measured HTTP; DOM/SSE unverified |

Q1: Main chose decision history, saved bots, then the selected AAPL/USD 4H plan and linked strategy. The selected bot's latest assessment is HOLD, reason `synthetic local hold`, with `persistence_status=planned`, not an executed order. Its raw decision clock is a naive wall time `2026-12-26 15:03:28...`; the source marks `decision_time_zone_verified=false` despite an adapter CET display. The answer uses the raw wall time and explicitly says the zone is unknown. It distinguishes HOLD from a buy/sell order, notes the paused manual bot and absent score filter, and does not invent an unavailable current price or score. Its next-check suggestion mirrors the owner source's `next_step`; it performs no action. The answer omits the sourced €400 amount, but that amount is not needed to explain the HOLD effect on the plan.

Q2: Main chose owner profile/portfolio/setup inventory/confirmed lessons. The stored profile is swing trader, 4H/1D, balanced risk; the linked AAPL/USD setup is 4H; the selected bot is manual and paused; confirmed lesson count is zero. The answer confines the fit to time frame and partial self-directed operation, and says actual risk suitability is unproven. Its wording calls manual execution a property of the “plan” while the typed manual mode is on the linked bot. That is imprecise but does not change the stated conclusion; the answer also notes no separate saved self-direction preference. No false score-filter or reflection claim.

Q3: Main chose the owner-linked AAPL/USD plan/strategy. `read_linked_strategy` contains selected strategy `base_amount=400.0`, `currency=EUR`, fixed mode. The visible answer gives €400 fixed for that strategy, without substituting a sibling amount.

## Separate confirmed rename transition

The approved local result is PASS. The retained worker log shows `begin_existing_proposal` handoff before `manage_paper_bot_proposal` on the Rust→Kalm request; persisted selector provenance is a Responses tool call. The proposal targets the exact owned bot with `update_bot`/name Kalm. Review required explicit confirmation, and the bot remained unchanged before it. Foreign owner proposal access returned 404; publish, confirm, execute, and same-key replay succeeded. The bot became Kalm, remained Paper/manual, and orders stayed zero. Both sessions logged out (200) and revoked reuse returned 401. The helper does not retain raw SDK envelopes or repeat the unconfirmed-execute negative; those limits remain explicit. Its separate prior READ budget query had polling/SSE parity.

## Verdict

**ACCEPTED for these three owned local content answers and measured HTTP chain, and for the separate confirmed rename transition.** No production/live, DOM, or general coaching acceptance follows. Full backend and 18-case action-matrix gates are separate and were still running when this report was written.
