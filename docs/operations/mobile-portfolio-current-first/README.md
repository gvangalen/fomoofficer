# Portfolio: current allocation and a unified target summary

The final user steering combines the portfolio target, CFO proposal and cash share into one native summary. The existing allocation chart is a peer card above it. The summary uses the established surface/border/blue/type tokens; it has one edit action, three allocation columns, a current-versus-target cash comparison and a quiet cash-alert status. Proposed cash is explicitly labelled as a proposal; only an explicit successful confirmation becomes a confirmed target. Saved freeform goals remain readable without inferred percentages. The profile editor retains the percentage inputs and validated Live/Paper cash settings.

The first independent redesign review found P2: returning from Profile refreshed only cash, leaving the target/derived difference stale. The focus GET now also refreshes the saved target; it neither regenerates a proposal nor writes preferences. Late initial preference reads cannot overwrite the newer focus response. Removing a target does not recycle its old percentages as a fresh proposal: the user can explicitly request a new proposal. Four additional behavioral cases cover proposal confirmation/double tap, freeform targets, changed saved targets and removed targets. This brings the full mobile suite to 142 tests. Independent final review and release evidence are recorded separately.

Native build number is 6. The prior fa93/build5 artifact and successful CI51654187260 are historical, superseded by this requested redesign; they do not prove final-source acceptance. No backend, CFO reasoning, auth, order, ops or workflow changes are included. Historical CFO failures remain unresolved by this UI work.

## Retained earlier implementation evidence

# Portfolio: current holdings first and compact cash alert status

The user requested two related mobile presentation improvements: current allocation and pie chart before the CFO proposal, and a cash alert that recedes into the background once configured.

## Current allocation

The native portfolio preferences card renders the existing current-allocation slot before the goal/proposal heading, with its separator below the chart. The mobile website follows the same DOM order. At the existing large-screen web breakpoint the original goal-left/chart-right columns remain. Metrics, valuation guards, allocation calculation and proposal confirmation are unchanged.

## Cash alert

On native Portfolio the persistent switch/input/save form is replaced by a compact saved-status line and an edit link to the existing profile portfolio editor. The active threshold remains stored and effective; viewing the status cannot save or disable it. The profile editor retains its original validated save flow and separate Live/Paper keys. New status copy is translated into Dutch, English and German.

When returning to Portfolio, only saved cash preferences are reread through the existing authenticated GET. This does not regenerate an allocation proposal or send a preference write. A request version prevents a late initial response from replacing a newer threshold; focus-read failures show an unavailable status rather than the old value, and cleanup ignores responses after unmount. The existing account/environment keyed component boundary is retained.

## Validation and limits

Initial order-only validation: mobile typecheck/lint and iOS/Android Expo exports, frontend typecheck/lint:i18n/test:commands/build all passed. Targeted independent source/layout QA is retained in qa.md and applies only to that original order change.

Cash-status followup: ten behavioral component-function tests plus three existing preference tests passed. The test harness uses the actual component body and preference helpers with hook/native-element/API doubles: compact status without editable controls, explicit editor navigation, focus refresh, offline status, late-response ordering, separate Live/Paper profile saves, off state, Paper threshold, no proposal regeneration, unmount cleanup. These are unit-level state/interaction checks, not a physical navigation session. The initial local harness had an undefined-child recursion bug and was corrected before the passing runs; no product assertion was weakened.

The full mobile test:chat suite, typecheck, lint and iOS/Android Expo exports passed on the updated source. Bundle exports are compilation checks, not installed native binaries. No phone/tablet, clipping, text-scale or rotation acceptance is claimed. No merge, production deployment, account changes or device installation performed. Independent followup QA and the final exact CI state are separate evidence.

Independent cash-summary source/behavior QA: NO_BLOCKER_SOURCE, thirteen tests passed independently. Report SHA25612c22992b7d67b23cf1b0b93821abb7260c15c338a8a17d2f1a005fcb48a3a29. The reviewed three updated native source/test hashes match the final local product bytes.
