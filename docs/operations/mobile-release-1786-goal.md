# Active mobile release goal: PR #1786

Release candidate main SHA: `79cdb2fa97f06e49de66c7a878207ece00ee339a`.
Independent live QA may start only after main CI, Auto Deploy and both public
identity endpoints verify that exact SHA.

The user explicitly requests production deployment of PR #1786 and installation
of the newest signed app on their connected iPhone. This is the active goal;
previous FINN coaching goals remain independent and are not accepted by it.

Build verifies unchanged main, exact-head CI and deployment compatibility,
merges the reviewed candidate, waits for the last main CI/Auto Deploy, and
records the actual merge/live SHA with public backend health and frontend
build-info. No protected fixture, sealed holdout, authenticated production
runtime matrix or Live-money action is a Build task. Existing FINN operation
and exact-market Live execution gates stay unchanged.

Build prepares a signed Release build using production API configuration,
verifies codesign, installs and launches it via the connected iPhone tools.
Personal Team's existing local entitlement override excludes native push; this
is a development-phone installation, not TestFlight/App Store or push acceptance.

Independent QA uses this existing QA task. After the exact live SHA is verified,
QA checks the deployed public identity and a bounded read-only release/native
scope: app launch/session retention and reachable Portfolio, Analyse and CFO
navigation/layout when remote device access permits. User-account writes,
orders, bot activation, allocation edits, exchange keys, imports, report
creation and new messages are outside this live QA scope. No official protected
runner or sealed matrix is requested by this goal. If existing-user phone UI
cannot be driven/read reliably, record that limitation; do not infer a pass.
Previously measured local Paper mutations and provider tests remain local
integration evidence, not production authenticated acceptance.

QA issues one bounded terminal verdict, records scope/gaps and does not change
code or start another release. Build keeps the deployment SHA fixed until that
verdict, then reports deployment, installation evidence and releases the slot.
