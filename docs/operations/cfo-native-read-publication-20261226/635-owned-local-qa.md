# Independent QA: 635 owned local three-turn capture

Source: `6351c198fcc4d14f3c2da32cc3f35b7a6d8dac19`. This is a disposable local owner, ordinary synthetic HTTP/SDK capture, not production, browser DOM, or protected QA. All three questions were asked once in one conversation. The archived result and decoded visible events were read without new provider calls.

## Technical chain

- Capture complete; terminal statuses completed/completed/completed; SDK request/response counts 5/3/2. All first SDK tool choices are `auto`. The first Q2 input includes the published Q1 answer; the first Q3 input includes published Q1 and Q2 answers plus the current question and unverified navigation hints.
- In each turn the final SDK-visible output text, `responses_exchange.answer`, terminal READ content, synthetic HTTP client readback, and result answer match exactly. SHA-256 prefixes of those matching texts: Q1 `fe2c30372738`, Q2 `1aa139533d95`, Q3 `59c17a249ec5`. Mode READ; factual verification `not_run`; no source-verification or action-authority claim. All selected SDK tools are READ tools and there is no proposal/execution in these three turns.
- The archived client receipt explicitly has scope `HTTP readback, not DOM`. This artifact does not separately prove polling/SSE parity for these three turns; mark that boundary unverified here.

## Four stages per question

| Turn | 1. Question/context | 2. Source/contract | 3. Answer | 4. Publication/action |
| --- | --- | --- | --- | --- |
| Q1 latest bot decision for plan | PASS | PASS | PASS | PASS for measured HTTP; DOM/SSE unverified |
| Q2 relation to saved trading style | PASS | PASS | PASS | PASS for measured HTTP; DOM/SSE unverified |
| Q3 current strategy base amount | PASS | PASS | PASS | PASS for measured HTTP; DOM/SSE unverified |

Q1: Main itself selected owner bot, decision history, linked plan/strategy, and profile/portfolio reads. The latest AAPL/USD bot assessment was HOLD with the local synthetic reason; the answer distinguishes this from an order, says the bot is paused/manual, identifies the linked 4H plan and €400 fixed strategy amount. The source clock is a naive recorded date/time with `source_zone=unknown`, `zone_verified=false`, and no instant. The answer gives the wall time without inventing UTC/CET. Current price/scores were unavailable, and the answer states that limitation. A historical Paper fill in the source is not mislabeled as the latest HOLD action.

Q2: Main selected the linked AAPL/USD plan/strategy and the saved risk profile. The profile states swing trader, 4H/1D, balanced risk; the linked plan is 4H. The answer limits its positive claim to that time-frame fit, cites the saved $100/$90/$120 strategy levels, and explicitly says actual risk suitability and a current market comparison are not established. No unsupported score/clock claim.

Q3: Main selected the current linked AAPL/USD plan/strategy. The strategy source says `base_amount=400.0`, `currency=EUR`, fixed mode. The answer names the selected strategy and gives €400, with no sibling BTC €100 substitution.

## Separate owned proposal transition

The approved local transition result is PASS on the same source. A prior READ budget query was unchanged and had polling/SSE parity in that *separate* run. For the rename, the persisted selector provenance is `responses_tool_call`, the observed tool trace is `manage_paper_bot_proposal` with `update_bot` and exact name Kalm, and the proposal target matches the owned Rust bot. This proves an observed Main tool handoff, though this transition helper did not save raw SDK request envelopes and cannot prove the first SDK call index. Review required confirmation; bot was unchanged before it. Foreign owner proposal access returned 404; publish, explicit confirm, execute and same-key replay succeeded; resulting bot was Kalm, still Paper/manual, zero orders. Both local sessions logged out and revoked reuse returned 401. The helper deliberately did not repeat unconfirmed execution; that negative remains in a separate retained blocked-receipt proof.

## Verdict

**ACCEPTED for this owned local three-question content and measured HTTP chain, and for the separate confirmed rename transition.** No production/live, DOM, or general coaching acceptance follows. Polling/SSE parity for these three captured questions and the exact first SDK request index in the separate transition are not established by these artifacts.
