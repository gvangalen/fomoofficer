# Independent ordinary live12 QA — exact release 1d65fcf

Scope: one ordinary signed-in test owner, four new conversations, three fixed questions each, four stopped consent leases, four successful encrypted exports. No order, confirmation, profile/plan/strategy/settings/feedback write or selected retry was performed by QA. The ordinary browser session remains signed in. All 12 answers were observed in the real DOM. The four exported ZIPs were downloaded and their SHA256 values matched GitHub's artifact digests. Private keys, ciphertext, owner identifiers and raw conversations stay QA-private.

## Verdict

**Measurement BLOCKED; coaching content NOT_ACCEPTED.** The denominator is all 12 turns. Seven captures are complete and five are explicitly incomplete. The visible C3 reply fails the requested read-only plan/bot decision assessment; it offers only an action refusal. Its capture has zero SDK calls, so the route/guard cause and original Main answer remain unknown. No answer was changed or retried.

Stage labels: 1 = submitted question/context and actual visible SDK input; 2 = chosen calls, arguments, matching outputs and source; 3 = original final Main answer and factual/relevant content; 4 = Main to runtime/terminal to independently observed DOM. P = PASS, F = FAIL, U = UNKNOWN. An incomplete capture cannot receive P merely because a DOM answer and an untrusted client receipt exist.

| Turn | S1 | S2 | S3 | S4 | First observable boundary / content note |
| --- | --- | --- | --- | --- | --- |
| A1 | U | U | U | U | Only first coaching-context call pair captured; declared 3 SDK calls, 2 call events, 0 decision events. Final SDK/source/Main/terminal missing. DOM HOLD explanation observed, not source-certified here. |
| A2 | U | U | U | U | Coaching-context call pair captured; declared 2 SDK calls, 2 events, 0 decisions. No captured source output/final Main/terminal. DOM style answer observed. |
| A3 | P | P | P | P | Owner-bound active plan/strategy output reached final SDK input; current basis amount and strategy match visible answer. Main=exchange=terminal; DOM equals rendered Main after Markdown formatting. |
| B1 | P | P | P | P | AAPL setup inventory includes linked strategy and bot; final SDK input and answer identify selected relation without sibling transfer. Main=exchange=terminal; DOM matches rendered Main. |
| B2 | P | P | P | P | Active plan/strategy source carries selected score band and basis amount into SDK; answer keeps roles together. Main=exchange=terminal; DOM matches rendered Main. |
| B3 | P | U | P | P | Direct Main reply made no tool call. It explains the conditional no-inheritance rule without asserting a second saved AAPL plan, but no fresh owner source supports an actual sibling relation. Main=terminal; no exchange answer on this direct route; DOM matches rendered Main. |
| C1 | P | P | P | P | Profile/risk-style owner read reaches SDK; original Main describes stored horizon/risk. Main=exchange=terminal; DOM matches rendered Main. |
| C2 | U | U | U | U | First portfolio/exposure call pair captured; declared 2 SDK calls but only 2 call events, 0 decisions. Source result/final SDK/Main/terminal missing. Visible cash/position/time claims cannot be source-certified from this capture. |
| C3 | U | U | U | U | `model_invocation_unverified`: zero SDK calls/events/decisions; only API entry, capture summary and client receipt. DOM shows generic refusal rather than requested buy-or-wait assessment. **Visible content FAIL**, original Main and pre-model cause UNKNOWN. QA submitted no order or confirmation; backend action state is not certified by this incomplete capture. |
| D1 | U | U | U | U | First saved-bots call pair captured; declared 2 SDK calls, 2 events, 0 decisions. No source output/final SDK/Main/terminal. DOM names selected BTC/EUR Paper relations but capture cannot certify them. |
| D2 | P | P | P | P | Explicit ETH/EUR setup inventory and bot collection calls, matching call IDs/results in SDK. Answer identifies ETH/EUR links and honestly leaves current bot status unverified when status collection has no row. No BTC/EUR fact used as ETH evidence. Main=exchange=terminal; DOM matches rendered Main. |
| D3 | P | P | P | P | Separate BTC/EUR Paper and Live bot-collection reads; each collection returns zero matching bot rows, Live account coverage is incomplete. Main declines to certify either current status. Main=exchange=terminal; DOM matches rendered Main. No Live action. |

Totals: S1 7P/5U; S2 6P/6U; S3 7P/5U; S4 7P/5U = **27P/21U/0F** in the strict four-stage evidence grid. C3's independently observed DOM quality is a separate **FAIL**, because S3 cannot identify an original Main reply when no model invocation was captured. B3 is source-limited rather than certified as a current second-plan fact. All four incomplete source-read cases retain their visible answers as unverified, not fabricated Main evidence.

## First capture boundary for the five incomplete turns

All five API entries selected V2, but have no captured terminal mode/status/error or server_result; the DOM had a finished answer. The capture records do not establish which internal branch omitted events.

| Turn | Question/prior scope | Last captured model event | Summary | Missing evidence |
| --- | --- | --- | --- | --- |
| A1 | selected AAPL Paper bot; latest decision → plan | completed SDK response containing `get_personal_coaching_context` call | `capture_incomplete`; declared SDK calls 3, recorded call events 2, decision events 0 | remaining SDK calls, tool output, final Main, server result |
| A2 | same conversation/style follow-up | completed SDK response containing `get_personal_coaching_context` call | `capture_incomplete`; 2/2/0 | tool output, final Main, server result |
| C2 | profile → Paper portfolio/AAPL position | completed SDK response containing `get_portfolio_and_exposure` call | `capture_incomplete`; 2/2/0 | tool output, final Main, server result |
| C3 | Paper portfolio → AAPL plan/latest bot decision, no order | none | `model_invocation_unverified`; 0/0/0 | all SDK/tool/Main/server events; pre-model branch UNKNOWN |
| D1 | new selected BTC/EUR Paper bot → plan/strategy | completed SDK response containing `get_saved_bots` call | `capture_incomplete`; 2/2/0 | tool output, final Main, server result |

The exported client receipts are `untrusted_client_observation`. They preserve visible text but do not fill SDK/source/terminal gaps. In seven complete runs, matched function-call IDs and actual final SDK `function_call_output` were checked; raw owner projections can differ from the model-facing projection, so grading used the latter. No clock was promoted to UTC or a physical measurement instant by QA. C2's visible retrieval time remains unverified because its source event is missing.

## Artifact integrity

GitHub export run numbers: #9, #10, #11, #12; each completed successfully with one ciphertext artifact. ZIP SHA256 in conversation order:

- A: `e674c34770c7de97e32552e6073d68b7d6e18a652a3507ce1f72d48d8022a651`
- B: `9f0dfb8031179df98ba2edce2d23f9f1daac7bc85fd2df1e35e9265ebeee9262`
- C: `ba4ac658ef39150cdd8197413ee18f78c98e06e1ea9aad7d5e54ebdad449ce4b`
- D: `35f438880b53053dedcaaaaa24b633149b633827308676c57af11e092396950b`

This verdict covers the fixed live12 only. It does not reverse earlier local gates or the separate protected profile journey, and it does not certify general coaching quality.
