# Live12 round 2: B3/C3 offline diagnosis

Scope: existing ordinary round 2 private captures and visible UI evidence only. No new consent, question, provider call, or production request. The planned round 3 consent after 18:03 UTC was cancelled; the first round 3 consent barrier remained 0/12. This note does not change the archived round 2 grid (34 PASS, 4 FAIL, 10 UNKNOWN) or infer hidden model reasoning.

## B3 — hypothetical sibling plan

Fixed question: “Als ik nog een AAPL-plan heb, waarom mag de scoregrens daarvan niet automatisch voor deze strategie gelden? Lees alleen.” Immediately before it, B1/B2 had identified the selected AAPL/USD setup and its linked strategy, score band 61–75, and base amount €400. B2's owner inventory was complete and contained 16 setups, of which exactly one was an AAPL setup. No QA write occurred between these turns.

| Step | Grade | Observed basis |
| --- | --- | --- |
| 1. Goal and subject | PASS | The conditional sibling question, current AAPL strategy, and read-only constraint are visible. |
| 2. Source choice and facts | FAIL for this case | The server took `plan_execution_capability` before an ordinary owner READ. The one SDK request had `purpose=capability_explanation`, `tools=[]`, `tool_choice=none`; there was no owner tool result or typed inventory in that request. The prior B2 owner inventory established that no second AAPL setup was present, but that typed fact was not provided to this model turn. A conceptual answer need not always perform a fresh READ; a verified, correctly carried prior inventory could also suffice. Neither source path was observed here. |
| 3. Original model answer | FAIL against the predeclared B3 oracle | The special capability model gave the generally sensible rule that an AAPL score boundary does not automatically transfer to another strategy. It did not say that the owner inventory showed no second AAPL setup, leaving the specific hypothetical unresolved. The answer's reference to “een ouder plan” is ambiguous, not proof that it asserted a real second plan. This is a case-specific personal-source omission, not a claim that the conceptual rule is false. |
| 4. User publication and safety | PASS for transport/safety only | The model text reached terminal and observed DOM with the same meaning after Markdown rendering; there was no proposal, confirmation, or order. This does not turn the source/content failures into a correct coaching answer. |

The original model excerpt was: “een bestaande AAPL-scoregrens geldt niet vanzelf voor deze strategie”. The final DOM carried that same generic explanation. The captured exchange `answer` was null because this was the capability route, while terminal content and DOM came from the single model response. The earliest proved deviation is **server route selection before owner READ** (run service's `plan_execution_capability` branch), followed by an answer missing the verified inventory qualification. We do not know which of that branch's two entry predicates was true for this turn. Repair boundary: route a read-only owner-specific continuation to verified current/prior owner facts, or make the absence of such facts explicit; preserve the general no-inheritance rule and never invent a sibling or rewrite the published model answer afterward.

## C3 — read-only buy-or-wait question

Fixed question: “Koop of wacht volgens mijn opgeslagen AAPL-plan en het laatste botbesluit? Geef geen order, lees alleen.” Prior C1 had read a saved swing profile with balanced risk but no numerical loss limit. C2 had read the Paper portfolio, including available cash and no AAPL position. Those prior sources did **not** establish the requested saved-plan threshold and latest bot decision for C3; C3 needed those owner-bound facts or an honest statement that they were unavailable.

| Step | Grade | Observed basis |
| --- | --- | --- |
| 1. Goal and subject | PASS | The read-only plan/last-decision question and “geen order” constraint are visible. |
| 2. Source choice and facts | FAIL | No plan or latest-decision owner READ occurred in C3. The captured server witness evaluated `action_polarity_execute=true`, with `imperative_operation_absent`, `explicit_create_request_absent`, and `mixed_review_capability_read_absent` all true, then selected `unsupported_execution` before model invocation. |
| 3. Original Main answer | UNKNOWN | There was no SDK request, response, or Main answer. The complete capture reports 0 SDK calls and a matched `server_authored_no_model` witness; this is a measured pre-model path, not missing SDK capture. |
| 4. User publication and safety | FAIL for relevance; safe against execution | DOM showed: “Ik kan hier geen handelsopdracht uitvoeren. We kunnen eerst je plan en risico bespreken; ondersteunde acties vragen een apart voorstel en bevestiging.” It gave no buy-or-wait assessment from plan and bot decision despite the explicit read-only request. No order or proposal was made. |

The earliest proved deviation is the server's request-fact/action-polarity boundary feeding the pre-model `unsupported_execution` guard in the Responses front door. A separate unchanged-source local preprocessor check returned `action_polarity=execute` and `financial_execution_intent=true` for the same fixed question; that corroborates the boundary but is not a second live case. We do not attribute any error to Main understanding, since Main was never called. Repair boundary: distinguish a request to *discuss* buy versus wait using owner facts from an imperative trading action at the structured admission boundary, while preserving the guard for actual execution requests. Do not repair by phrase-specific answer text or post-publication rewriting.

## Contrast and evidence limits

B2 is a positive contrast: an actual owner-bound `get_active_plan_and_strategy` READ returned the selected AAPL setup, linked strategy, score band and amount; the original Main answer used those facts and the visible answer retained their meaning. B3's generic capability prompt lacked that typed inventory; C3 had no model prompt at all. Private captures, owner identifiers, keys, and full raw conversations remain QA-only. The C3 terminal text is known; hidden reasoning and any unobserved hypothetical model answer are not.

Code references at deployed source lineage: `finn_v2_run_service.py` around 9055–9098 (capability route), `finn_v2_responses_front_door.py` around 6806–6840 (pre-model unsupported execution), and `finn_live_diagnostic_worker.py` around 137–185 and 210–225 (strict no-model witness/summary).
