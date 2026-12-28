# Independent Architecture source review — frozen332

Verdict: **SOURCE_BLOCKED** on332b6c716335e22a8038b57c7cd5764a4f5f25e2. Baseline/source identity independently checked in `/Users/gvangalen/.codex/worktrees/broker-account-pnl/fomoofficer`. No product edits, provider requests, production calls, secrets or owner data used. Only untracked dependency links are present.

## Findings

### P1 — desktop transport contract cannot display any JSON result

`frontend/fomoofficer-web/components/portfolio/BrokerAccountResult.jsx:22–28` calls `.json()` on the value returned by `fetchAuth`, for both GET and POST. The real helper at `lib/api/auth.ts:294–304` already parses JSON and returns its object. Every successful JSON response therefore throws into the unavailable catch path. Typecheck/focused pure display-helper tests cannot prove this integration. Consume parsed data directly; add a test covering this actual fetchAuth contract and normal GET→optionalPOST→render flow.

### P2 — stale-source opening can be selected forever after boundary rejection

`broker_account_performance_service.py:117–121` advances opening rejection only to `event_at+60s`. Selection at280–283 uses `captured_at > opening_min_at`. For a valid candidate captured10:02 with source_as_of10:00 and an overlap event10:00, the next cursor is10:01, so the same10:02 candidate remains eligible. Later clear snapshots are never reached. Advance the rejection cursor at least to the rejected candidate's captured/start time as well as event+guard, and cover a stale-price/source opening in the real PostgreSQL recovery test.

Independently executed pure-function probe from the frozen source (AST-loaded pure functions only): candidate_start10:02/source10:00, boundary_uncertain, next_opening_cursor10:01, same_candidate_remains_eligible=true. No backend runtime was started for that probe.

## Other boundaries checked

Earlier identity-map issue is closed by immutable KeySnapshot/raw scalar SQL and lifecycle0 comparison. New opening bootstrap stores a verified account snapshot; fresh/stale status is shared across GET/POST and dated stale results remain distinct from current data. GET omits internal seen hashes/closing quantities. Cache owner/connection/fingerprint, per-owner sync lock, page/transaction/JSON budgets, signed fee accounting, unknown crypto transfer valuation and fixed-staking/subaccount refusal are present. No FINN evidence schema/tool or execution behavior is changed. Migration/deploy entry and both client result envelopes were inspected. Scoped diff-whitespace check passed.

The 67 pure/PostgreSQL and client gate results reported by Build were not independently rerun here. This source verdict does not claim live provider completeness, deployed runtime, browser rendering or actual customer-account financial correctness. The two findings form one repair batch before a new immutable candidate; frozen332 evidence should be retained.
