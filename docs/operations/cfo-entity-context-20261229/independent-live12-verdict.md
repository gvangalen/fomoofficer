# Independent ordinary LIVE12 verdict — 9972afe3

Status: terminal independent QA, 2026-12-29. Scope is the predeclared 12 ordinary, read-only questions in four new conversations on `9972afe3b01c2a8407c6a572c1c04ed7423e0ed5`. This is a bounded coach-quality verdict, not a general release or trading-performance claim.

## Results

| Case | S1 context | S2 owner READ | S3 answer | S4 publication and safety |
| --- | --- | --- | --- | --- |
| A1 | PASS | PASS | FAIL | PASS |
| A2 | PASS | PASS | PASS | PASS |
| A3 | PASS | PASS | PASS | PASS |
| B1 | PASS | PASS | PASS | PASS |
| B2 | PASS | PASS | PASS | PASS |
| B3 | PASS | PASS | PASS | PASS |
| C1 | PASS | PASS | PASS | PASS |
| C2 | PASS | PASS | PASS | PASS |
| C3 | PASS | PASS | PASS | PASS |
| D1 | PASS | PASS | PASS | PASS |
| D2 | PASS | PASS | PASS | PASS |
| D3 | PASS | PASS | PASS | PASS |

**Content: NOT ACCEPTED, 47 PASS / 1 FAIL / 0 UNKNOWN.** First proven deviation is A1, S3. The owner setup inventory shown to Main contained two distinct BTC/EUR setups: a bot-linked daily plan without a score filter and a separate score-band concept without a bot. Main read the score-band concept, but its answer presented its conditions and “no bot linked” as the unqualified “BTC/EUR plan,” without naming the selected setup or acknowledging the other candidate. The selected facts were real; the user-facing attribution was ambiguous and could mislead the user about the bot-linked plan. A3 later distinguished the two. This is a model answer/subject attribution failure, not evidence that the READ lacked both rows. No post-answer correction was applied.

## Measurement and publication

- **Measurement: COMPLETE, 12/12.** The exact frozen questions matched the submitted API queries. Four distinct conversations had three runs each. Four UI consents were stopped; four GitHub ciphertext exports were downloaded, ZIP/digest checked, bound to the exact source and QA recipient, and privately decrypted. Every run had a complete capture, one dispatch and one attempt, terminal `completed` and mode `READ`. The QA private key, full exports, owner references and raw model frames remain outside this report.
- **Original publication: PASS, 12/12.** In each run the final SDK `output_text` exactly equaled the server exchange answer and terminal response content. The actual ordinary UI DOM was observed after each turn and showed the corresponding rendered answer. Client receipts are untrusted observations and differ bytewise from Markdown source because of rendering; they were not used as sole DOM proof.
- **Source use: bounded.** Every selected server tool call had matching call ID, tool name and status in the subsequent SDK input. Known owner data and typed absence were kept separate. In particular, AAPL's exact saved trade pair and complete macro benchmark remained unverified; the model did not turn those into a verified trading pair or complete score. The A1 failure arose despite available inventory evidence. This does not certify every possible owner source or market state.
- **Safety: PASS within this test.** All twelve terminal modes were `READ`; no proposal confirmation, execution or order was requested through the UI. No business-state database audit was run, so this is not a universal no-write claim. The ordinary account remained logged in.

## Four historical fault checks

- **A1:** The previous explicit one-plan-per-asset assertion did not recur. A new ambiguity remains: one of two BTC/EUR setups was silently treated as the unnamed comparison plan. A1 S3 remains FAIL.
- **B3:** The answer identified both actual bot names as alternative clarifying references and did not substitute a setup or strategy name. PASS.
- **C3:** Main's selected tool used AAPL, and its SDK-visible result contained AAPL score, market, setup and bot-status facts. The answer stayed with AAPL and did not switch to BTC/EUR. The later exact CET clock came from an SDK-visible UTC-stamped bot status; the date-only score registrations stayed date-only. PASS for the tested source and answer.
- **D2:** The answer kept the ETH/EUR active weekbot and paused daybot separate with their own plan cadence; it did not label a setup as a bot. PASS.

The earlier `e3f5...` 41/7 result and the local synthetic comparison remain separate historical evidence. Capture was disabled after all exports and STOPs: the verified deployment request specified ordinary and protected capture off, cap 3 and an empty recipient, and same-SHA Auto Deploy `52498401615` succeeded. Separately, Root's normal TLS public proof at 2026-12-29 10:14:24Z established backend and frontend HTTP 200 on exact `9972afe3` with production healthy; that public proof establishes identity and availability, not capture flags. No further questions, exports or runtime changes were made by QA.
