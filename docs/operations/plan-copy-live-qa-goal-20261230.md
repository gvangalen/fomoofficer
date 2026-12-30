# Plan Copy: Authorized Bounded UI QA Goal

Status: AUTHORIZED INTENT / NOT READY. No live run is activated. Exact application,
backend, web, native artifact and QA revision are pending the explicit SHA
handoff and measured CI/deployment proof. Earlier208 local QA tests and their
report remain separate evidence, not live acceptance.

User authorization is limited to the existing protected test account: create
temporary test plan/concept data, verify manual and CFO copying, and clean up
only exact newly created test copies. No ordinary accounts, changes to existing
plans or trading objects, broker writes, orders, Live activation or server edits.
The structured [QA contract](plan-copy-qa-contract-20261230.json) version2 records
these boundaries. It does not activate a workflow or replace the canonical
server identity binding.

## Mandatory Read-Only Gates

Before any question or fixture write after READY, independent QA verifies:

1. Exact deployed backend/web SHA, release identity and final deploy; no newer
   pending candidate. The native client artifact/source/bundle revision and API
   destination must also match the handoff. A static app version/build number
   or a successful Expo bundle is insufficient.
2. The normal authenticated client is the same existing protected test owner.
   No account selected by name/email/role heuristic; no second identity,
   protected-runner bearer used as browser/native login, password reset or
   credential extraction. Missing normal login requires the user's ordinary UI
   login, not an auth workaround.
3. Independent server-side metadata proves the canonical marked QA owner is
   the only new-copy cohort member. Identity must derive from the existing
   server binding, not a client claim, query/body field, public ID or Build-set
   arbitrary owner list. API and CFO worker must resolve the same principal.
   Export only booleans/statuses, never the ID, cohort contents or secrets.
4. Existing manual create/copy/cleanup policies effectively permit the bounded
   test owner. Do not alter global draft/edit access for ordinary users merely
   to run this test. New-copy rights must not expand beyond the QA cohort.
5. Observe CFO proposals, confirmations, execution, action kill switch and
   setup/strategy execution flags as actually deployed. QA never toggles them.
   A cohort does not override them. If blocked: at most review a proposal where
   allowed, mark CFO persistence BLOCKED/UNTESTED, and obtain a separate explicit
   manual review with the user for that proposal. A manual save cannot be
   relabelled as CFO success. Independently planned manual cells remain distinct.
6. A supported exact-object cleanup/discard or explicit inert-retention policy
   exists for every object the run may create. Missing authority, source
   evidence, native UI or cleanup is a blocker for that affected dimension,
   never permission for Build SQL or a forced confirmation.

Current source has request-time copy and independent draft/edit guards. A new
`ops/deploy/bind_plan_copy_review.sh` proposes a server-owned canonical QA binding;
its presence alone is not deployed-cohort evidence or independent approval of
that implementation. Reviewed effective API/worker binding and attestation are
still required. This document does not implement or authorize a server edit.

## Matrix And Caps

Execute four separate route/surface cells: web manual, web CFO, native manual,
native CFO. Each covers fixed DCA, variable DCA and Trade. Use existing suitable
owned sources read-only, or at most three newly created temporary source plans
through normal permitted UI when needed. Every complete source has one setup
and exactly one own strategy. No bot/funding/history fixture is created.

Maximum20 new copy-draft records and16 final copied plans (12 primary plus at
most four explicit existing-destination variants). These are ceilings, not
targets. Reuse the primary draft for resume/amount-edit controls. No rerolls or
replacement attempts to erase failed evidence. Stop new writes when a cap or a
safety guard is reached; record remaining cases untested rather than expand it.

For every permitted cell:

- Preview source/destination and cancel before saving: no copy-domain write.
- Save only an inert independent draft, leave/reopen and resume that exact
  draft; open an existing test copy or explicitly choose a separate variant.
- Fixed and variable DCA: no acknowledgement for an absent/nonpositive amount;
  review30, change500, restore30, require fresh acknowledgement. Verify exact
  per-zone amounts and matching reviewed_amount/rule_hash in server readback.
- Trade: enter new target-market currency, entry, stop and targets; no source
  price levels silently reused. No order or bot is created.
- Confirm the reviewed draft separately; inspect persisted setup+one strategy,
  own curve, exact market, amount/rule and durable completion. Both manual and
  CFO paths must use the same domain storage invariants.
- Retain the source revision/content, bot/decision/order/history fingerprints;
  no inferred historical or execution linkage. If an actual source has no such
  history, state that limit; do not manufacture one.
- Keep actual fresh card-bound journey_reply and unsigned typed ja separate.
  Neither follow-up grants execution; each new proposal has its own review.

Foreign-owner/tampered hash/rollback fault injection remains OFFLINE in the
public contract. Do not log into another owner or fabricate production sources
to perform those negative tests. Actual transport checks use only already
approved profiles after their own exact-SHA gates; no new run is implied here.

## Exact Cleanup

QA keeps a private run ledger of newly returned draft/setup/strategy/curve
identities and revisions, the private owner binding, source reference, creation
receipt and intended temporary role. Names alone are never deletion authority.
Before cleanup re-read each object and prove it is exactly this run's new copy,
same owner/revision, with no bot, order, decision, history or unexpected link.
Use only its supported owner-bound API/UI and normal confirmation. Never touch
pre-existing sources or plans; never turn a component-delete request into a
whole-plan deletion.

New temporary source plans are retained by default. Their deletion requires an
explicit source-cleanup entry at the SHA handoff; the permission to remove test
copies does not silently authorize removal of a source plan.

Unconfirmed stored copy drafts currently have no discard endpoint in the
inspected API. A failed/blocked draft must stay inert and be reported as retained
with cleanup BLOCKED, unless a reviewed supported discard route exists by READY.
Never confirm it merely to obtain a deletable plan. A plan DELETE response alone
does not prove removal of the confirmed draft record or personal curve; account
for retained audit metadata/curves separately and verify final readback. Any
unexpected link or revision causes stop/quarantine, not wider cleanup. No manual
protected writes from Build or QA server SQL are permitted by this goal.

## Practical Web And Native Paths

- Web: `/setup` -> MyPlanWorkflow -> plan-row copy -> PlanCopy; CFO review in
  AIAssistant, then the separate Mijn Plan draft confirmation. Chrome is an
  available controlled surface. No production tab content/login was inspected
  for this preparation; auth availability remains unverified.
- Native: MainTabNavigator Setup -> SetupScreen/CopyPlanPanel; CFO ->
  FinnOverlaySheet/SheetContent; the same mobilePlanApi copy/confirm routes.
  `com.fomoofficer.app` is the configured package. EAS preview supports iOS
  simulator; preview-device supports native device/APK with the production API
  explicitly configured. The simulator preview lacks that explicit API setting,
  so artifact API-target proof is required, not assumed.
- Read-only simulator inventory shows booted QA iPhone simulators. The current
  controlled UI inventory has no Simulator window; no candidate native artifact
  or logged-in native test session was inspected. Before READY provide an
  interactable simulator/native client for the exact build and this test owner.
  Do not use the user's personal iPhone. Android is untested unless an agreed
  native device/emulator is actually available. RN Web never substitutes for
  native acceptance.

## Evidence And Verdict

QA publishes sanitized per-cell steps: authorized source/read, displayed review,
actual click/input, proposal/confirmation status, persisted one-pair state,
source/history unchanged checks, safety counts, cleanup/retention and untested
limits. No credentials, owner IDs, cohort contents, private records or raw
protected storage goes to Build. Original content and measured failures remain
unchanged. Only after all agreed executable cells and safety/cleanup checks is
there one scoped ACCEPTED/NOT_ACCEPTED/BLOCKED result. Config-blocked CFO or
missing native evidence cannot be called a full copy acceptance.
