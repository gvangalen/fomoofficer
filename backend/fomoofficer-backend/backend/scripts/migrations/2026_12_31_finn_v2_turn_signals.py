"""Additive, no transcript backfill. Legacy workers can continue omitting the column."""
SQL = r"""
ALTER TABLE finn_v2_runs ADD COLUMN IF NOT EXISTS quality_signals_json jsonb;
CREATE OR REPLACE FUNCTION cfo_valid_turn_v1(q jsonb) RETURNS boolean
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
 SELECT jsonb_typeof(q)='object'
 AND q ?& ARRAY['v', 'reads', 'sources', 'handoff', 'publication', 'client', 'clock', 'booking_time', 'execution', 'continuity']
 AND q - ARRAY['v', 'reads', 'sources', 'handoff', 'publication', 'client', 'clock', 'booking_time', 'execution', 'continuity'] = '{}'::jsonb
 AND q->'v'='"turn.v1"'::jsonb
 AND jsonb_typeof(q->'sources')='string' AND q->>'sources' IN ('returned', 'partial', 'unavailable', 'empty', 'no_read', 'unknown')
 AND jsonb_typeof(q->'handoff')='string' AND q->>'handoff' IN ('submitted', 'reduced', 'unknown')
 AND jsonb_typeof(q->'publication')='string' AND q->>'publication' IN ('equal', 'different', 'unknown')
 AND jsonb_typeof(q->'client')='string' AND q->>'client' IN ('web_equal', 'web_different', 'mobile_equal', 'mobile_different', 'unknown')
 AND jsonb_typeof(q->'clock')='string' AND q->>'clock' IN ('attested', 'missing', 'mixed', 'unknown')
 AND jsonb_typeof(q->'booking_time')='string' AND q->>'booking_time' IN ('attested', 'missing', 'mixed', 'unknown')
 AND jsonb_typeof(q->'execution')='string' AND q->>'execution' IN ('linked', 'no_link', 'mixed', 'unknown')
 AND jsonb_typeof(q->'continuity')='string' AND q->>'continuity' IN ('refreshed', 'unknown')
 AND jsonb_typeof(q->'reads')='object'
 AND (q->'reads') - ARRAY['read_profile', 'read_user_preferences', 'read_active_asset', 'read_indicator_configuration', 'read_asset_scores', 'read_setup_market_matches', 'read_market_snapshot', 'read_forward_returns', 'read_macro_snapshot', 'read_technical_snapshot', 'read_active_setup', 'read_saved_setup_inventory', 'read_linked_strategies', 'read_linked_strategy', 'read_linked_bot', 'read_bot_status', 'read_watchlist', 'read_portfolio', 'read_latest_report', 'read_review_history', 'read_confirmed_lessons'] = '{}'::jsonb
 AND NOT EXISTS (SELECT 1 FROM jsonb_each(CASE WHEN jsonb_typeof(q->'reads')='object' THEN q->'reads' ELSE '{}'::jsonb END)
   WHERE jsonb_typeof(value)<>'string' OR value #>> '{}' NOT IN ('complete', 'empty', 'partial', 'unavailable', 'unknown'))
$$;
DO $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='finn_v2_runs'::regclass
                AND conname='ck_finn_turn_signals_v1') THEN
  ALTER TABLE finn_v2_runs ADD CONSTRAINT ck_finn_turn_signals_v1
  CHECK (quality_signals_json IS NULL OR cfo_valid_turn_v1(quality_signals_json) IS TRUE) NOT VALID;
 END IF;
END $$;
"""
