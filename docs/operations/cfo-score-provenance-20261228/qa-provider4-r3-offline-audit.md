# Independent QA: provider-score R3 offline audit

Scope: one completed local synthetic four-question attempt on clean source `9f8ba9b70630fb6e01127f4287f30cc3d2b7ff82`. Read-only offline decryption of the four R3 archives with that lab's own recipient. No new model, API, database, Redis, browser or production calls. This is not a DOM or ordinary LIVE12 verdict.

## Integrity and observed chain

- Four archived leases verified against the archive manifest's per-file and per-ciphertext SHA-256 bindings, source and recipient; decryption succeeded for all records. Four separate completed runs, one per conversation. No private key, owner ID, run reference or full frame is included here.
- Independently compared the original final SDK `output_text` to the server exchange answer, terminal response and synthetic receipt: equal in all 4/4. The existing capture reports complete for all 4/4. This verifies publication identity within the synthetic API path, not browser DOM.
- Existing probe result remains **RED** (`source_covered=false`, exit 1). The cleanup result records stopped leases, logout/reuse rejection, empty queue and stopped own resources; Root independently verified terminal resource cleanup. No action/order/Live behavior was tested by these read-only questions.

## Source gate: first observable deviations

| Case | Actual selected score evidence | Fixed `source_covered` check | Independent finding |
| --- | --- | --- | --- |
| Concept | Typed score source in actual SDK input, matching raw score certificate in server trace, same call and score identity | Pass | Current score treated as last available, not live. |
| History | Main selected decision history only. Stored latest Paper decision contains no score-source field; latest report was unavailable. No current score READ. | Fail, first deviation | The answer explicitly says it cannot establish that a score contributed to the saved decision. Requiring a current score READ for this historical attribution question would test a different fact. This is not proof of a product source error. |
| Buy/wait | Typed SDK source and matching raw certificate are present; same score identity and call ID. The **identical** function-call output occurs in two successive SDK request inputs while the server tool trace has one occurrence. | Fail | The helper rejects `len(sdk_rows)=2` versus `len(raw_rows)=1`. This is repeated SDK context, not two different score readings. De-duplicating identical call-ID/payload occurrences solely for measurement would bind the existing source; this audit did not edit or rerun that helper. |
| Components | Typed SDK score dates and same-call raw certificate match | Pass | Four returned scored indicator registration dates are available to Main as calendar dates with unknown physical zone/instant. |

For concept, buy/wait and components, the already recorded typed-source predicates are true: the score identity, four scored registration dates, oldest/newest range, date-only precision, unknown source zone and separate retrieval-check clock match the synthetic fixture and raw server certificate. Direct offline call-ID/identity comparison confirmed the same-call linkage in those three cases after accounting for the identical buy/wait context repeat. The original strict helper result remains false.

## Original answer relevance, limited to these four synthetic questions

| Case | Scoped content assessment | Evidence and limit |
| --- | --- | --- |
| Concept | PASS | Relates the stored plan/profile to the last available score, says this is not live measurement, and does not invent a current position or cash amount. The question did not require a list of source dates. |
| History | PASS | Attributes the saved Paper hold to its recorded reason, explicitly says no score source was named and a score's contribution cannot be established; marks the decision time zone unknown. The unavailable report and absent score-source field support that limit. |
| Buy/wait | PASS, narrow | Recommends waiting because the stored plan lacks an entry level/score threshold; cites the last available score with report date as context, does not call it a live trigger, and sends no order. It does not enumerate the oldest registration date, but the stated reason for waiting does not depend on score freshness. This is not a general trading-quality certification. |
| Components | PASS | Names the four returned indicator registration dates relative to the report date and states that their date-only values do not establish an observation instant or verified time zone. |

No concrete misleading source-clock or fabricated-score statement was found in the four original answers. The strict 4/4 source gate is **not accepted**: two checks remain negative for the distinct reasons above. This single local synthetic sample cannot prove broader coaching quality, DOM parity or live behavior. Historical e444 ordinary LIVE12 results and the R1/R2 non-executed status remain separate.

## Final three-part QA disposition

1. **Automated result: RED.** The original R3 `source_covered=false` / exit 1 remains an immutable failed helper result.
2. **Observed four-question evidence: complete for this scope.** The three questions using a current score have independently bound typed SDK facts and raw same-call source certificates. The historical question has a saved decision with no score-source field, unavailable report and an answer that states this limit. Original publication equality holds four times. No remaining product source defect or evidence gap is established within these four synthetic questions.
3. **Independent bounded verdict: SCOPED ACCEPTED / NO_BLOCKER** for local source availability where relevant, answer relevance, and API-path original publication. This disposition addresses the two concrete false-negative helper predicates from retained captures; it does not change the helper result or lower any source, privacy, safety or live release gate. It does not certify browser DOM, ordinary production LIVE12, or general coaching quality.
