# Read-only Security/Architecture follow-up — final123b

Verdict: confirmed P1 QA-runner contract gap, no new implementation or official run.

The `ReadCoachEvidenceError` handler in `run_cases` records terminal-evidence failures as an error category and continues after checkpoint. The immediate-stop branch covers write/manual-read errors, not READ evidence failures. Thus the active goal's hard privacy/evidence stop rule was not enforced. The privacy predicate and private triggering content remain unknown. No disclosure is proven; the privacy guard prevented storage of the six affected plaintext answers.

Recommended generic correction: checkpoint the failed case, mark every remaining case not_run with a fixed prior-evidence-failure category, immediately return from run_cases, and retain the existing finally-path effect snapshot, SID revocation/reuse401 and failed report. Preserve the no-resume boundary and the privacy check. A synthetic regression must prove no second POST after first privacy failure, accurate remaining-case records, cleanup and overall failure. This is a read-only handoff, not a deployed fix or permission for another live run.

Official full18 result remains BLOCKED. No ordinary-user rollout, content acceptance, or claim about the unknown privacy trigger.
