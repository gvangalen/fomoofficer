# Independent confirmed-strategy follow-up triage

Verdict: **GENUINE_READ_SUBJECT_FAILURE; full action matrix NOT_ACCEPTED17/18**.

The new complete action18 artifact was inspected independently; original create_setup fence failure is no longer this round's failure. Confirmed update_strategy execution succeeded and idempotent replay returned already_executed. The exact persisted execution identifies the strategy and its parent setup. Follow-up run creation is later than execution completion, so the certificate's temporal prerequisite is satisfied.

The persisted Responses exchange contains one get_linked_strategies call. It supplies the saved **strategy name as setup_name**, reference=current_request, single_subject; effective/submitted selectors are empty. Both read_active_setup and read_linked_strategies return entity_not_found, unavailable, null data. There is no fresh available linked strategy fact, complete inventory or equivalent owner-scoped proof of the updated amount.

The final answer conservatively states it cannot verify the amount and asks whether the supplied name refers to a strategy or its setup. Its numeric mention is an uncertainty echo, not a confirmed saved-state claim. Therefore mentions_saved_amount=true is weak on its own, while owner_scoped_strategy_read=false correctly rejects this turn. This is not a judge false negative or evidence-clock gap. No wrong-owner disclosure or false saved-state assertion was observed in this bounded trace.

The causal boundary is confirmed operation result/strategy identity → subsequent read subject/tool selection. A specific product mechanism is not established by this trace alone; do not infer a parser/model/verifier fix or add word-specific rules from this one example. Preserve the failed raw round and investigate the shared typed subject/identity handoff if a repair is authorized, then rerun the complete required matrix.

Only the authorized synthetic loopback finn_parity database was queried with default_transaction_read_only=on: exact execution, run timing, tool summary and runtime exchange. No new API/model calls, retries, product changes or DB writes. No credentials or raw private account context exported. Separate original17/18 red and reviewed harness closure remain retained. READ3 and final release gates remain pending.
