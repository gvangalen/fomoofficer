# Q2 SDK clock-role addendum

This supplements the existing provider8 R2 sanitized report; the eight-case verdict and helper RED are unchanged. It comes only from the retained own synthetic Q2 capture.

Main selected `get_decision_history`, `get_current_asset_scores`, and `get_saved_bots`.

| SDK field | Observed value or status | Source role |
| --- | --- | --- |
| `read_review_history.data.latest_bot_decisions[].decision_clock.recorded_date/time` | 2026-12-28 / 20:48:46 | Saved decision calendar record. |
| `decision_clock.basis/source_zone/zone_verified/instant` | `decision_source_calendar_without_zone` / `unknown` / `false` / `null` | No verified decision instant. No model-visible raw UTC alias for this decision was found. |
| `read_asset_scores.score_check_clock.source_value` | `2026-12-28T20:51:24+00:00` | Owner score retrieval check, not score or indicator measurement. |
| `score_check_clock.source_zone/zone_verified/utc/amsterdam` | `+0000` / `true` / same UTC value / `2026-12-28 21:51:24 CET` | Verified display alias of the retrieval check. |
| `score_temporality.report_date/read_time_is_not_source_time` | 2026-12-28 / `true` | Last available score snapshot; explicitly separates read time from source time. |
| `indicator_support_registration.oldest_date/newest_date/precision/source_zone/instant` | 2026-12-26 / 2026-12-28 / `calendar_date_only` / `unknown` / `null` | Stored indicator registration date range, not measured instants. |
| `component_source_clock_confidence.recorded_time/source_zone/instant` | `null` / `unknown` / `null` | No verified physical component clock. |

The original answer says the saved check was at 20:48:46 with unknown time zone, then says the score check was **three minutes later at 21:51:24 CET**. The CET check clock is an actual SDK field, but an exact interval or ordering cannot be computed against the saved decision clock without its zone or instant. The retrieval clock also does not date the underlying score. This is a Main attribution error across two explicitly different clock roles, not an invented score-check timestamp or proof of a historical score cause.
