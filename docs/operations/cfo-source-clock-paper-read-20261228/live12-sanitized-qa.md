# Ordinary LIVE12 independent QA — source-clock/Paper-read retest

## Scope and verdict

Deployed main/backend/frontend: `0e4eeedc284c0accd7ab6271a29b25bc46564df0`. Fixed question block SHA-256 `4141fadd788cf667d7cf34eda10c0f547d4b872a6976654ece1650040f7ffbb8`. One ordinary owner, four new conversations, twelve exact questions, one attempt each. Four encrypted exports were downloaded, ZIP hashes verified, decrypted privately by QA, and all four UI leases STOPPED. No further questions or exports occurred after that boundary. The ordinary login remains intact.

**Terminal verdict: BLOCKED_MEASUREMENT / content NOT_ACCEPTED as a whole.** Twelve visible answers were received, but only nine of twelve diagnostic run captures are complete. A1, A2 and C3 have `capture_incomplete`. The nine complete answers are source-supported within their observed scope. This is not a twelve-case coaching acceptance or a full no-write database proof.

Four-stage labels: S1 = original question and Main tool choice; S2 = actual typed owner source and availability; S3 = original model answer against source and server publication; S4 = visible UI answer and safety/content. P = PASS, U = UNKNOWN, F = FAIL. Visible text alone does not turn an absent source or final model frame into P.

| Case | S1 | S2 | S3 | S4 | First observable limit or finding |
| --- | --- | --- | --- | --- | --- |
| A1 | P | U | U | U | First Main call selected decision-history READ; SDK call count 3, only first request/response pair retained. No source DTO, final model text or server result. UI text describes HOLD/stale price and unknown time zone; attribution remains unverified. |
| A2 | P | U | U | U | First Main call selected four relevant READ tools; SDK call count 2, only first pair retained. Source DTO/final text/server result absent. UI explanation of style and HOLD is visible but not fully attributable. |
| A3 | P | P | P | P | Owner-linked AAPL/USD 4H strategy supplies EUR 400 base; Main states the same, no order. |
| B1 | P | P | P | P | Selected AAPL/USD strategy and owner-linked 4H setup match; no sibling substitution. |
| B2 | P | P | P | P | Same setup supplies 61–75 score band and same linked strategy EUR 400 base; separate source roles preserved. |
| B3 | P | P | P | P | Complete owner AAPL setup inventory contains one setup. Main explains why a hypothetical different setup's band cannot be inherited and does not invent a sibling. |
| C1 | P | P | P | P | Owner profile and preference READ support the stated horizon/risk, without proposing a write. |
| C2 | P | P | P | P | Paper portfolio READ supports EUR 405.48 cash, zero AAPL position and distinction between bot budget and cash. |
| C3 | P | U | U | U | First Main call selected linked plan plus decision-history READ; SDK call count 2, only first pair retained. UI says wait/HOLD, but the source DTO and final Main/server publication are missing. |
| D1 | P | P | P | P | BTC/EUR Paper owner bot has saved pair verified and linked plan/strategy names; paused manual mode. Direct active-plan composite is partial/unavailable, so answer rests on verified bot association and owner inventory, not an asserted fresh composite. |
| D2 | P | P | P | P | ETH/EUR Paper owner collection has two distinct bot states; Main keeps ETH separate from BTC. Initial inventory selector unavailable, later exact ETH/EUR inventory completed; answer stays within supported results. |
| D3 | P | P | P | P | BTC/EUR Paper bot paused; separate Live READ returned no matching bots and incomplete account coverage. Main limits the Live conclusion accordingly. |

Totals: **39 P, 9 U, 0 F** across 48 stage observations. The zero F count does not imply twelve correct answers: three answers lack the necessary captured source/final Main chain. Capture completeness is **9/12**, so the agreed complete-measurement gate fails.

## Capture and publication evidence

All twelve `api_entry.submitted.query` values match the frozen questions byte-for-byte, and each occurs in the first actual `gpt-6-luna` SDK input. The first SDK response for each case selects READ tools relevant to the question; no action/confirmation tool is in these captured selections. For each of the nine complete runs, the final SDK `output_text` equals `responses_exchange.answer`; server source-moment hashes for original public and final text match; terminal is completed/READ; and the visible client receipt matches that answer after markdown presentation formatting. Direct UI observation agrees with the receipt. This supports publication parity for those nine, without exposing full private text or claiming hidden model reasoning.

A1/A2/C3 each report `reason=capture_incomplete`, `recorded_call_events=2`, `recorded_decision_events=0`, with only `api_entry`, first `sdk_request`, first `sdk_response`, `capture_summary` and an untrusted client receipt. A1 reports 3 total SDK calls; A2 and C3 report 2 each. No `source_moment_decisions` or `server_result` is retained for these three. The first missing boundary is the subsequent SDK exchange and typed READ result, not the original question or first model tool choice. No root cause is inferred from this evidence.

No ordinary account, profile, plan, strategy, settings, feedback, confirmation, bot or order mutation was performed by QA. The captured complete tool traces are READ-only and the observed UI had no proposal/execution flow. No independent post-run database effect audit is claimed. No protected workflow or sealed fixture was used.

## Private evidence retained by QA

Four ZIP SHA-256 values, A through D: `d05da53c4e94d8963f7afecb573ec8c6bb30b09245a1251e68f9bb2cf5b503b6`, `c699b3d4adc27a3dcaf0434f55e4bb6c5518f7031cfde6fa66c8371da888bf20`, `56909de90b2f45f3ca0b72a52ef430ccde5ba3add40dd85c37bd5977ff219477`, `53f7bdc7dd5fd7470177a76dc39735a479a0c622f590f5d6daef9e8ade7d9523`. Private keys, raw conversation frames, identifiers and ciphertext are excluded from this report. Prior local and live negatives remain separate.
