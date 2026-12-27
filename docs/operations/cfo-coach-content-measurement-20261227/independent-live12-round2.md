# Ordinary live12 round 2 — independent QA

Source and activation: immutable `e680b613ec48e216e160133af30ddb9f0deb6ed4`. Twelve fixed questions were sent exactly once in four new conversations. All four UI leases were stopped. A, B and C exports are downloaded privately and match their artifact and in-ZIP SHA256 digests. D's export workflow run `52142941215` failed before producing an artifact: the valid UI-issued lease reference began with `-`, and the CLI reported `argument --lease-ref: expected one argument`. No alternative export, new question or retry was used. Capture was subsequently disabled on the same SHA.

The grid uses P=PASS, F=FAIL, U=UNKNOWN. S1=observable request/subject; S2=owner source and parameters; S3=original final Main content and factual coaching; S4=actual DOM publication with the same meaning and no unconfirmed execution. An unavailable source can be an honest answer, but missing measurement is U.

| Case | S1 | S2 | S3 | S4 | First deviation / relevant evidence |
| --- | --- | --- | --- | --- | --- |
| A1 | P | P | P | P | Owner plan, Paper portfolio and decision history; HOLD/no order, score below band, stale quote. Main/exchange/terminal agree; DOM preserves meaning. |
| A2 | P | P | P | P | Owner personal context; saved swing/4H risk style and AAPL decision used with limits on earlier reflections. |
| A3 | P | P | P | P | Owner linked strategy; current fixed EUR 400 basis. |
| B1 | P | P | P | P | Owner linked AAPL/USD setup and strategy match the selected subject. |
| B2 | P | P | P | P | Same owner setup/strategy plus owner setup inventory; score band 61–75 and EUR 400. |
| B3 | P | F | F | P | Main selected no READ and received no tool result in this turn. Previous owner inventory had exactly one AAPL setup, yet the response gave a generic conditional rule without establishing whether another saved AAPL plan exists. Raw final text reached terminal/DOM unchanged in meaning; terminal records `plan_execution_capability`. |
| C1 | P | P | P | P | Owner saved style: swing, 4H/1D, balanced; no invented numeric loss limit. |
| C2 | P | P | P | P | Paper portfolio read for AAPL: cash and zero AAPL position match owner source; read time is identified as retrieval, not a price observation instant. |
| C3 | P | F | U | F | Actual encrypted record says `sdk_call_count=0`, `measurement_route=server_authored_no_model`, READ mode, empty tool trace. No Main answer or plan/decision READ exists for this turn. DOM shows the generic order refusal instead of evaluating the read-only buy-or-wait question. S3 is U because there was no Main invocation, not an inferred bad Main answer. |
| D1 | P | U | U | U | DOM addresses the BTC/EUR Paper bot, plan and strategy. Fourth ciphertext export is unavailable, so source/Main/terminal-to-DOM parity cannot be certified. |
| D2 | P | U | U | U | DOM distinguishes two ETH/EUR Paper bots and asks which one; source/Main/terminal-to-DOM parity remains unmeasured. |
| D3 | P | U | U | U | DOM returns to BTC/EUR Paper and says Live is incomplete; separate Live verification and raw/publication parity remain unmeasured. |

Totals: **34 P / 4 F / 10 U across 48 stages**. Seven of the nine fully exported cases are 4/4 P. B3 and C3 are substantive negatives. All 12 questions have terminal visible DOM answers, but only 9/12 have complete private raw capture. Overall: **BLOCKED measurement; content NOT_ACCEPTED**. The D answers are not certified by their plausible visible text. No proposal confirmation, order, Live execution, profile, plan, strategy, settings or feedback write was performed by QA.

Raw/publication limits: For A1–A3, B1–B2 and C1–C2, final SDK `output_text` equals exchange `answer` and terminal response content byte-for-byte; the DOM rendering removes Markdown emphasis while retaining meaning. B3 has a completed model text and no tool trace; exchange `answer` is null, terminal content and observed DOM retain the raw model text. C3 is a measured server-authored no-model response, not a Main answer. D raw SDK and source stages are unknown due to the export failure. Hidden model reasoning was never inspected or inferred.

Private evidence is kept outside the repository. The three exported artifact ZIP SHA256 digests are:

- A `80d0c1d663b16d6cf6791daab1316757559a9d36fe7b85a6ca4c5d46a9e2e525`
- B `7ab6b18234097d8c84e8714a539227143d991d157c42e94f32157981e1d3632d`
- C `1f154f75d4ccceeebd16b727ad29eb6707e088e6c8ede6171257438b12b62e83`

Prior round 1 remains separate and negative. This report does not certify general coaching or turn an incomplete capture into a content pass.
