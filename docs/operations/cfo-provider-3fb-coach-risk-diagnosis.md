# Frozen 3fb provider100: crypto_bot_first_turn/2 risk explanation

Source: clean `3fb54e3e0185a349b8ed9407b9310ec761d1f406`; own synthetic local artifact `/tmp/cfo-context-parity-provider-full100-3fb54e3e0.json`. Read-only diagnosis, no runtime or source changes.

## Observed route and evidence

The second user turn asks why the advice fits their cautious trading style. It makes one `get_active_plan_and_strategy` call with `reference=previous_response`, SOL/EUR and the exact setup/strategy names. All 12 relevant read scopes are completed except confirmed lessons. The answer carries the saved 90–100 band, current score 50, Paper hold/skipped, paused/manual state, own position €8/cost €10, bot cash €240, and the conservative user profile. The answer does not explicitly explain that waiting avoids buying while the user's saved condition is unmet and fits that cautious preference. Its closing sentence instead asks for another score check.

`expected_before.bot_configs[0].risk_profile='balanced'` and `expected_before.preferences.risk_profile='conservative'`. The *actual completed source trace* publishes the user's conservative profile in `read_profile.data.trader_profile.risk_profiles`. It does **not** publish the bot's balanced setting: `read_linked_bot`, `read_bot_status`, `read_saved_setup_inventory.linked_bots`, `read_portfolio.bots`, and `read_review_history` have no bot `risk_profile`. `read_linked_strategy.risk_profile` is `null`, so it is not a substitute. The repository's owner-scoped bot query selects `b.risk_profile`, but `BotToolAdapter.execute_linked_bot` and the `LinkedBotData` schema omit it. The model/finalizer therefore cannot safely assert a bot-versus-user risk-setting mismatch from completed reads. `expected_before` is a fixture oracle, not answer authority.

## Source contract gap

`render_coach_source_fallback` renders the profile as a separate list fact, then a generic control point. Its benchmark lead contains an explanatory sentence for conservative users below the band, but only when `"profile" not in topics` (around lines 1305–1310). This turn includes `profile`, so the explanatory sentence is suppressed. `coach_source_coverage_gap` checks typed facts, saved condition, reason, cash and owner/pair consistency; it does not require the requested causal explanation between the attested profile and the plan's unmet score condition. The accepted typed response is thus factually sound but does not answer “waarom” directly. The observed quality score is 9/12, with no technical hard failure.

## Bounded repair contract for later batch

For an explicit reason/style question, use the same verified current parent, condition and profile to state the relationship: below the saved entry band, waiting avoids an automatic buy outside that owner's rule; this is consistent with the user's confirmed cautious preference. Keep profile suitability separate from an assertion about the bot's configured `risk_profile`. If the product requires the bot-setting mismatch, publish that field through the existing owner-bound bot read/schema with its bot ID and validate it against the current linked bot before comparing `balanced` with `conservative`; otherwise say the bot setting was not verified. Do not infer the setting from `expected_before`, strategy null, mode, or Paper status. Preserve current score time, historical decision-versus-execution distinction and all existing source/turn guards. Test a genuine style “why” question with a completed profile/condition, a missing bot risk field, and a separately verified bot risk field; keep unrelated style and unavailable profile cases bounded.

No other genuine provider100 failure was assigned at this point; later cases can be appended after final QA handoff.
