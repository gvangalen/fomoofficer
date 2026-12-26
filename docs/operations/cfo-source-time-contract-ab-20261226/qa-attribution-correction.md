# QA correction to fcbb ordinary live3 question 1

This **supersedes the fault-layer attribution** in `live3-fcbb-independent-qa.md` (SHA256 `18a60b7e8f294eb815c89cfd565cbd7732033c9744c2a429f6cc8cfc2fb24ebf`). It does not change the observed 3/3 complete capture, unchanged model-to-publication text, content 2/3 NOT_ACCEPTED user outcome, or the successful answers to questions 2 and 3. No new production call was made.

## What the actual last SDK request contained

The stored owner-read trace for `get_active_plan_and_strategy` has `component_source_observed_at` for macro/market/technical indicators and `oldest_indicator_source_observed_at`. These are legacy-converted timestamp strings with `+00:00`, **not certified UTC source instants** because original source zones were not attested.

The actual final `sdk_request` for question 1 contains the projected tool output instead. In its `daily_scores_and_source_indicators` row, both raw fields above are absent. Four `component_source_clocks` and the `oldest_indicator_clock` have `recorded_date=null`, `recorded_time=null`, `source_zone=unknown`, `zone_verified=false`, `instant=null`. The exact raw 24 Dec indicator strings occur **zero times** anywhere in the final SDK input. Other market/report dates are separate source facts and do not establish indicator times.

Therefore the model's visible sentence that the exact indicator measurement times were unavailable was consistent with its actual input. The first proven information loss is **Step 2, data presentation contract**, between owner-read storage and the projected SDK tool result. This fails the case's temporal-completeness goal; it does not by itself prove the current unknown-zone safety guard is incorrect. That requires the controlled A/B and producer-provenance review. My prior Step 3 assertion that Main ignored available indicator time values is withdrawn. Step 3 AI fault is not established; hidden model reasoning is unknown. Step 4 faithfully published the original answer, so transport parity passed, while the user-facing result remained temporally incomplete.

| Question 1 stage | Corrected grade | Evidence |
| --- | --- | --- |
| 1. Understand goal | PASS | Main selected the own AAPL bot, latest decision and linked plan. |
| 2. Data and contract | **FAIL** | Stored indicator moments became all-null unknown-zone clock objects before the final SDK request. |
| 3. Original AI answer | UNKNOWN as fault attribution | It stated the exact indicator times were unavailable, matching model-visible data. Other content was relevant; temporal completeness could not be established from its input. |
| 4. Published result | FAIL for temporal usefulness; PASS for parity | Original visible answer equals exchange and terminal text byte for byte, and DOM after Markdown rendering. |

Source measurement `score_oldest_source_moment_omitted` returned `reject`, but this is an observation, not an answer rewrite or proof that Main received the omitted timestamp. The relevant report date is 26 Dec and selected score is 40; do not infer indicator freshness from that report date. The bot-decision zone remains unverified. The overall live3 verdict stays **NOT_ACCEPTED 2/3** for this exact user scope.

## Bounded A/B handoff

The QA-only final SDK request used model `gpt-6-luna`, reasoning effort `none`, max output tokens 1000, `parallel_tool_calls=true`, `store=false`, 27 tool definitions and three Main SDK calls for this question. The instructions SHA256 was `881c2d2ec157a3a0d55326e876029041e7b89f569c070741faebe30596f9ac66`; the canonically serialized tool-definition SHA256 was `08be2d1237f9ae47386cce4ce6604d3dad6103f460d6c0d1ecec5fa156b41855`. The exact private final input SHA256 was `f2643d6f3efae00e8fedfcb40f505fa3a0d54cac243d5626ee3f6d1f`; the owner-read result and projected SDK output have separate SHA256 values recorded in the accompanying declassified seed. Full request/tool payloads remain QA-private.

The accompanying `live3-fcbb-q1-replay-seed.json` is a **minimal declassified synthetic seed**, not a byte-identical replay of the private account or a new source-zone attestation. For any A/B, keep model/settings/instructions/tool definitions, question and all non-time facts identical within both arms; vary only a generally justified source-time presentation. Predefine grading and preserve unknown-zone status. Do not equate the raw `+00:00` conversion with a verified instant.
