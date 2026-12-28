# Bot continuation and QA auth — local release evidence

Application source: `ff81ef05aa5161a35913415947e836bda5bcf32d`.
Local API and worker ran this checkout, using synthetic local owners and real
provider calls. This document does not establish production acceptance.

## Completed gates

- Full backend: 7,373 passed, 10 existing skips. Log `/tmp/cfo-cont-backend-ff81ef05a.log`.
- Frontend: typecheck, 151 command tests, 13 proposal tests, static build and
  high audit passed; audit reported zero vulnerabilities. Logs
  `/tmp/cfo-cont-frontend-ff81-final.log` and `/tmp/cfo-cont-frontend-audit.log`.
- New adversarial suites: 40 bot-continuity and 25 bounded-auth tests passed,
  also included in the full backend suite. Existing focused runtime/fact
  regressions: 1,305 passed; runner/workflow/matrix tests: 205 passed.
- Normal local API authentication: legacy SID-less access 401, bounded ordinary
  SID session 200, revoked reuse 401. One session, revoked, TTL at most five
  minutes. Artifact `cfo-qa-auth-local-ff81ef05a.json`. No production probe.
- Real-provider coach matrix: all 18 journeys / 29 turns executed. Raw automated
  score 26/29 (`passed=false`), preserved without changes. Independent QA
  manually adjudicated all 29 at the unchanged minimum 10/12, no zero or hard
  failure. Three grader false positives are explained in
  `cfo-continuation-qa-local-ff81ef05a.md`; the raw artifact remains
  `/tmp/cfo-cont-quality-ff81ef05a.json`, SHA-256
  `39f07b75fcf99c4435c49fde721121c7d714f8e17b7e141bdf4ad505a978b07d`.
  Both new explicit second turns scored 12/12. All runtime/source-owner,
  no-action/business-unchanged and polling/SSE checks passed locally.
- Worker action matrix: 18/18 passed. Artifact
  `.local-finn-parity-artifacts/full-action-matrix.json`, SHA-256
  `740f26bff4e599ffe0b504f92140faed3548df933a2dcbb49809cc69f2acb06f`.
  Action registry: 28 tests passed. Smart DCA schedule migration passed.
- Source CI: [50360688823](https://github.com/gvangalen/fomoofficer/actions/runs/50360688823)
  succeeded. A final documentation commit requires its own CI before merge.

## Additional runtime gate observation

The first confirmed Smart DCA runtime probe stopped on its second turn:
`setup_rule_coverage` timed out at the real provider and returned a safe
`setup_rule_not_captured` clarification. Architecture independently verified
that the prior guided draft and requested threshold slot were retained; this
was the existing coverage check, not the new read-only bot continuation.
The failed log is preserved at `/tmp/cfo-cont-actions-ff81ef05a.log`.
The unchanged full probe then passed: proposal, confirmation, save and replay.
Log `/tmp/cfo-cont-smart-retry-ff81.log`. The independent calendar DCA runtime
probe also passed: fixed Friday proposal, save and replay; log
`/tmp/cfo-cont-calendar-ff81.log`. No application change or weakened assertion
was made between the failed provider call and these measurements.

## Independent review and live scope

Security's source review is `cfo-continuation-security-ff81ef05a.md`, SHA-256
`8138d811791dcb7d9f52ec866df00bdbe7db34946cf2ac9471298ecd9410c063`.
It found no scoped Security blocker; it does not claim independent runtime
measurements. Architecture reviewed the subject/source boundaries and the
reported edge cases were fixed before this frozen source revision.

After exact main CI, Auto Deploy and public identity checks, independent QA
must test the bot304 reproduction, refresh/restoration, the supported browser
regressions, auth_preflight and existing-run transport/owner denial. Controlled
production fixtures outside the existing runner profiles remain UNTESTED.
