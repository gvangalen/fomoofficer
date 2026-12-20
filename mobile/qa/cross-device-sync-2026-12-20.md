# Cross-device saved-data synchronization

Application source: `db490a4c310279f86d0e40d23e6c0da86e9d5707` (client-only; no backend/action contract change).

## Behavior

Visible screens read shared owner-scoped backend data every four seconds, and immediately on foreground/focus. Reads serialize, pause in background, and back off on failures. Mobile read responses are gated by owner, fetcher/selection and request generation. Desktop portfolio snapshots also carry owner and environment; bot polling retires when an existing read/action begins. Watchlist consumers share inflight reads; mutations invalidate earlier GETs before their mandatory reread.

An open idle chat reads only its selected conversation. A verified full transcript prefix permits appending the server suffix while preserving existing rich message objects. Remote history never changes the chosen conversation automatically, unsent input, order intent, or pending action reviews. A divergent transcript or an unseen pending/guided remote proposal requires explicit conversation reopening; it is not silently reconciled into local authority. Conversation lists refresh for explicit handoff between devices.

Portfolio, bot status and trade views refresh through existing GET routes. Trade-head refresh merges immutable IDs into already loaded pages, preserving >100 loaded records and pagination offset. An unsent order form and Live acknowledgment remain local; synchronization never places or confirms an order.

## Build evidence on application source

- Mobile typecheck: PASS. Mobile tests: 123/123 PASS, including native/web append reconciliation, repeated identical turns, >100 retained trades, no concurrent focus reads, hidden pause, retirement and error backoff, and historical-versus-unseen reviews.
- Mobile lint: 0 errors, 80 warnings (one intentional callback-scope dependency warning; existing warnings remain).
- Explicit local API18001 mobile web export: PASS. iOS and Android platform bundles: PASS; these are not Android native/device evidence.
- Desktop typecheck/build/lint:i18n: PASS. Commands 152/152, proposals13/13 PASS.
- Desktop i18n first run60/61: stale prior-UI branding assertion expected the product name in a compact internal report title. Test-only correction keeps product branding in the existing eyebrow/shell, explicitly checks compact titles in all three locales and the current localized chat entry. Repeat61/61 PASS; no application change.
- Signed physical iOS Release and strict codesign verification: PASS. Native JS SHA256 `4abbc2037bb4c24727dec12ac4d7ee5571b85de4908bb4c145a76481a1c25931`.
- Independent exact-source Architecture and Security: NO_BLOCKER_SOURCE after pagination, hidden-feed, mutation epoch and owner-tag corrections.

## Independent runtime evidence

First measured client source475: actual API18001/PG55434/Redis56381, two normally authenticated disposable accounts, no core GET mocks. Watchlist additions/removals propagate mobile↔desktop without refresh: measured about1.1s,3.3s and4.2s. A harmless same-conversation chat roundtrip desktop→mobile completed on the backend in1.106s and reached the open overlay; the reverse open-detail question appeared on desktop in4.346s with backend answer ready in2.178s, preserving the exact unsent desktop draft. Explicit recent-conversation handoff also works.

Exactly two allowed Paper orders were submitted: mobile buy (€10) and desktop sell (0.0001BTC), both filled and duplicate=false. Owner status GETs find both fills; another ordinary owner finds neither. Mobile Paper view reflects cash€44.40 and position value€5.57 after sell. The sell latency assertion initially expected€44.39, a test typo; the screenshot/backend match is evidence, not the erroneous negative latency. Quotes were explicitly synthetic local persisted fixtures; this proves synchronization through real backend persistence, not current market data or Live execution. Initial legacy-market/onboarding fixture corrections and one failed chat from a stale local worker are retained as development evidence, not product waivers. A fresh worker completed the real chat test.

Sanitized first-stage artifact `/tmp/mobileqa-sync-475-evidence.json`, SHA256 `bed482faeb1dce0129051c0472d99a052c1999e97b08579b27c33d7fb836ca05`.

Final independent runtime verdict: **ACCEPTED_LOCAL_WEB_SCOPE** on clientdb490 with current-main backend. Local API+interactive worker were safely retargeted to isolated integrationb8582205ebe41054c00d8f38ae2e40ba8d2b142c; health HTTP200 and buildSHA measured. Backend tree`7a71678714ac1e5c0fe12442098d9f19b539828e` exactly matches production/main5cd. Integration candidate`716985ae17408cbd0ccc6db3ac921caf50025955` preserves those backend/ops bytes and the clientdb490 modules; only production export integration differs.

New same-open-conversation chat M→D appeared in1.664s (assistant backend1.662s); D→M appeared in4.354s (assistant1.684s). Receiving drafts remained exact. A historical guided fixture allowed later plain turns to arrive (desktop3.968s); an unseen new guided review was not imported after5s on either client. The three synthetic guided test-run clones were exactly removed, retaining real harmless chats and the two Paper fills. Current exports read both watchlist assets and both Paper order statuses/values; other owner remains isolated. Independent targeted tests:20/20.

[Sanitized terminal report](evidence/cross-device-sync-db490-2026-12-20.json), SHA256`244a26b6933fe3ffc01fea7e4fd7b0e0884718af03a92ee5fa8d586a77901b75`. Exact-head CI50671699114 and main CI50673052744 passed all five jobs; Auto Deploy50674194515 succeeded. No third order, protected FINN fixture, production business write or Live order was used.

Native install and launch on the connected iPhone both returned success after strict signature verification; bundle hash is recorded above. Actual native typing/background/screen behavior remains separate from this local web/API acceptance. Headless Chromium retained visible state when changing tabs, so OS hidden/focus timing is not claimed; deterministic read-loop tests cover pause/resume/retirement/backoff.


Production is live as main/backend/frontend92c730c4454d61335b174d824a382472a23cad3d, public HTTP200/statusok proof measured2026-12-20T20:15:15.248038+00:00. Independent bounded read-only production QA is now **ACCEPTED** on that exact92c SHA: official auth_preflight50674789651 and existing_run_transport_audit50674948785 PASS, checkout/marker/public identity exact,35/35 public route chunks byte-identical, own poll/SSE200 with equal terminal envelopes and other-owner404 before streaming. Both temporary audit SIDs revoked, reuse401; businessfixture/confirm/execute/Live writes0. [Sanitized terminal live report](evidence/cross-device-sync-live-92c-2026-12-20.json), SHA256`949abe5fd326eb169b0aaaabc2ddd7e17155ada0b4b350fd437ef992f9e7412b`. This uses a protected existing READ run, not new production chat or businesswrite evidence. Local bidirectional testing and native installation remain separately scoped. General CFO answer-quality acceptance is outside this client synchronization scope; earlier backend QA findings remain separate.


Repository-documentation mismatch: qa.md still says mobile automated tests are undefined; the actual package.json/CI define `test:chat`. The real 123-test entrypoint was verified and used; no missing script or alternative command was invented.
