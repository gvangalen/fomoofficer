# Explicit pair exclusion — retained development evidence

The deployed566552e83 first-turn BTC/USDT score swap passed independent live
testing, but the complete supported scope was NOT_ACCEPTED32/33: an explicit
“BTC/USDT, niet BTC/EUR” followup still emitted both correctly labelled score
analyses. Auth and protected existing-run transport passed separately. The
sanitized terminal report remains `cfo-exact-pair-live-qa-566552e83.md`.

Runtime/header correction e228d8e3e uses existing positive-pair semantics in
the source-only recovery and latest-question header. Three new two-turn
score-only correction journeys retain all original52 cases (58 total).
The focused provider run `/tmp/cfo-excluded-pair-focused-provider-e228d8e3e.json`
was raw3/6: all technical checks and all three correction-turn grades passed;
the initial short page-score questions lacked the actual submitted workspace
input in the grader's expected context. Raw answers/grades remain unchanged.

Harness76057d655 recorded that before-dispatch input at top level, causing
test metadata to contaminate the business-state digest. Its full run was
interrupted, preserving `/tmp/cfo-excluded-pair-quality-76057d655.json` and log.
Those false mutation booleans are not evidence of actual business writes.
Independent source QA identified the same issue. c06b77c87 stores the input
inside the existing excluded runtime metadata; the digest/exclusion list and
all thresholds remain unchanged. A new invariant checks metadata-only
differences and detection of a genuine order-row addition. The earlier e228
backend run was interrupted after harness edits and is not a final gate.

On c06b77c87 backend7738/10existing skips passed, provider58 had every
technical check true/raw55/58, frontend152commands/13proposals/typecheck/build/
audit0 passed. e02cebf7f adds only the required compiled frontend export; it
does not change backend/header source. Fresh canonical action18/18 plus
registry/migration/confirmedSmart+calendarDCA completed with exit0. These
technical successes did not waive content correctness.

Independent QA read all58 answers and rejected one raw pass:57/58 LOCAL
NOT_ACCEPTED. `stock_saved_reason_followup/1` said that the underlying
indicators were observed at12:56:51UTC and later correctly12:56:51CET, while
the actual source was11:56:51UTC. The exact report is retained as
`cfo-excluded-pair-qa-local-c06b77c87.md`; rawartifact SHA256
`b7227bf52bc401fe5fdb8a42841177fd7b9f81809928b9c0f041344d7aaa35f5`.
The three raw rejections were individually adjudicated, not blanket-waived;
the separate source-time zero prevents acceptance of the complete matrix.

The missing source alias was independently reproduced: two new bad-clock
regressions failed before the product change. Plain/underlying “indicatoren”
now share the existing source-clock/freshness checks. A modifier freshness
case initially failed and was corrected before the259-test focused slice
passed. The actual retained bad AAPL answer is rejected as
score_component_source_clock_mismatch and recovers useful exact-plan/score/
reason/position coaching with the correct12:56:51CET clock in an in-memory
replay, without provider or product writes. The replay is diagnostic evidence,
not a fresh provider or production gate. Subsequent complete gates and
independent QA must be assessed separately; earlier failed verdicts remain.
