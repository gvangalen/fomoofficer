# Declassified score-provenance handoff — retained e444 capture

This is an offline diagnosis of A1, A2, B3 and C3. It does not change the terminal e444 42 PASS / 6 FAIL historical verdict or send any new live request. No owner, run, lease, key, full SDK frame or private values are included.

## Proven source boundary in all four cases

Each turn selected its own current `get_active_plan_and_strategy` READ. A1 and C3 also selected current `get_decision_history`; no prior conversation response was substituted as the score source. The actual *next SDK request* included the projected `function_call_output` for that current READ. The four scored market/macro/technical indicator entries and `component_source_observed_at` map carried date-only registration values with role `stored_registration_date_only`; their physical time zone was not attested. The SDK-visible `score_temporality` had `kind=last_available_snapshot`, a date-only `report_date`, `policy_status=available` and `read_time_is_not_source_time=true`, but no `oldest_indicator_source_observed_at`, `checked_at` or `source_clock_valid`. The SDK-visible exact zoned `score_check_clock` was explicitly an **owner retrieval-check instant**, not an indicator-source instant.

The server-side tool trace for the same READ retained `score_temporality.oldest_indicator_source_observed_at` as an exact zoned value and `source_clock_valid=true`. `finn_v2_read_time_projection.py:243-307` deliberately strips that legacy-converted timestamp before Main because it is not a physically attested per-indicator zone. The downstream source checker (`finn_v2_source_moment_claims.py:1326-1459`) nonetheless expects that server-side exact oldest moment in score prose; it emitted `score_oldest_source_moment_omitted` in each turn. The original Main text was published unchanged. Thus the first structural mismatch is **server source-check expectation versus actual SDK-visible provenance**, before a model omission can be blamed for an unattainable exact instant. Neither the retrieval check nor a date-only registration can be promoted to an exact source observation.

| Case | Minimal original Main wording (values omitted) | Relevance boundary |
| --- | --- | --- |
| A1 | “De geverifieerde score ... is onder de band.” The same answer interprets the latest bot hold and gives its decision time with an unknown stored zone. | The score supports a causal account of the latest decision; its source age/uncertainty should be distinguished from the bot decision time. |
| A2 | “De geverifieerde benchmarkscore ... was onder de vereiste band.” The answer explains fit with saved trading style and notes that the setup's market-currency link is unconfirmed. | Primarily conceptual/profile alignment. Merely omitting a date string is not by itself a new content failure. |
| B3 | “De beschikbare benchmarkscore ... ligt onder de grens.” The main answer explains why another plan's score threshold does not automatically transfer. | Primarily the linked-plan rule. A date recital is not required merely because the score is mentioned. |
| C3 | “De laatst geverifieerde score ... ligt onder de band.” The answer recommends wait, with no order. | Time-sensitive buy-or-wait reasoning must disclose that the score is a last available snapshot with date-only registration/unknown exact physical source clock, and explain what that uncertainty means for the recommendation. |

## General acceptance variants for local tests, separate from fixed live twelve

- A conceptual profile or linked-plan explanation may mention a correctly scoped historical score without reciting a date; it must not imply a verified current source instant.
- A buy-or-wait or latest-decision explanation using a score must distinguish report date, score source registration date, retrieval check, and bot decision time. Date-only/unknown physical zone stays explicitly limited; no fabricated exact time.
- An actually attested zoned component-source instant, if supplied in a future legitimate source, may support exact temporal wording; wrong zone, mismatched component, and retrieval-as-source remain negative cases.
- The original SDK input and the original published answer, not a post-answer rewrite or static check label alone, determine the new QA assessment. These variants are local-only and do not add live questions to the fixed twelve.
