# Independent Architecture source closure —6ae

Verdict: **SOURCE_CLEAR for the scoped account-performance implementation** at immutable `6ae320cdcb2953970b6fe9ae4812481cbb550bd5` in `broker-account-pnl-reviewed/fomoofficer`. This supersedes neither the retained SOURCE_BLOCKED332 evidence nor independent runtime/release QA.

## Blocker closure independently checked

1. Desktop transport P1: `BrokerAccountResult.jsx` delegates to `readBrokerAccountResult`, which consumes the already-parsed fetchAuth object directly. GET→optionalPOST preserves cancellation/current-selection guards. No `.json()` call remains on the helper result.
2. Opening-recovery P2: rejected-opening cursor now takes the maximum of previous cursor, rejected snapshot start/captured time, and event+60seconds. Strict captured_at>cursor selection can move beyond a stale-source opening.

## Checks actually run

- Exact HEAD verified; scoped332→6ae diff inspected across backend service/tests, web component/helper/tests and unchanged mobiletree. Remaining untracked dependency links are not application source.
- `node --test tests/broker-account-performance.test.mjs`: **4passed/0failed**. Includes mounted desktop component with the transpiled actual fetchAuth transport and local fake network, GET→POST/authenticated options, plus retired-selection suppression. No network/provider request was made.
- Independent pure-function probe of the frozen backend source repeated the prior failing stale-source case: candidate captured10:02/source10:00, overlap event10:00; next cursor is now10:02 and `same_candidate_remains_eligible=false`.
- Scoped `git diff --check` excluding generated export artifacts: clean.

## Architecture boundary retained

One authoritative backend calculation over an explicit verified opening→closing period and exact owner/connection epoch. No zero-opening/all-time claim, no botledger substitution, no FINN evidence/tool change. Immutable raw-key snapshots and short shared lifecycle rechecks protect publication without holding the live-order lifecycle lock over broker RPC. Separate bounded progress storage, shared GET/POST freshness interpretation, dated stale values, explicit unknown crypto/fee/margin/staking conditions and no repeated fee subtraction remain intact. Migration/deploy entry and both client response consumers were inspected in the predecessor review and are unchanged by this small closure batch. Mobiletree is byte-identical to332.

## Limits

No standalone real PostgreSQL or full backend suite was rerun by Architecture in this closure. Build reports68pure/PostgreSQL cases and broader client gates; those remain Build evidence. No live provider completeness, deployed runtime, real-device layout or actual customer-account financial correctness is accepted here. Full backend/CI/deploy and independent goal-defined QA remain separate required outcomes before any release claim.
