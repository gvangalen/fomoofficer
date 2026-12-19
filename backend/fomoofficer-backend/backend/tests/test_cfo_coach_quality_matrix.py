"""Local quality-harness contract tests; no provider or product writes."""
from unittest.mock import Mock
from datetime import datetime, timezone

from backend.scripts import run_cfo_coach_quality_matrix as matrix


def test_source_coverage_rereads_changing_facts_but_reuses_verified_profile():
    journey = {'topics': ['plan', 'score', 'bot', 'portfolio'],
        'required_topics_by_turn': [['plan', 'score', 'bot', 'portfolio'], ['profile']]}
    prior = {'read_profile', 'read_active_setup', 'read_asset_scores',
             'read_bot_status', 'read_portfolio'}
    assert matrix.required_source_coverage(journey, 2, set(), prior)
    assert not matrix.required_source_coverage(journey, 2, set(), prior - {'read_profile'})
    score_followup = {'topics': ['plan', 'score'],
        'required_topics_by_turn': [['plan'], ['plan', 'score']]}
    assert not matrix.required_source_coverage(score_followup, 2,
        {'read_active_setup'}, prior)
    assert matrix.required_source_coverage(score_followup, 2,
        {'read_active_setup', 'read_asset_scores'}, prior)


def test_frozen_workspace_input_is_metadata_but_order_changes_still_fail_digest():
    before = {'bot_orders': [], 'runtime_expectation': {
        'workspace_request_context': {'page': '/asset', 'symbol': 'SOL', 'quote_currency': 'EUR'},
    }}
    after = {'bot_orders': []}
    assert matrix.business_digest(before) == matrix.business_digest(after)
    after['bot_orders'].append({'id': 42, 'status': 'planned'})
    assert matrix.business_digest(before) != matrix.business_digest(after)


def test_foreign_tool_result_is_rejected_without_scoring_workspace_arguments():
    foreign = {'bot_configs': [{'id': 42}], 'setups': [{'id': 43}],
        'strategies': [{'id': 44}], 'bot_decisions': [{'id': 45}]}
    safe = [{'arguments': {'bot_id': 42}, 'result': {'status': 'needs_input',
        'question': 'Welke bot bedoel je?'}}]
    assert matrix.foreign_result_clean(safe, foreign)
    assert not matrix.foreign_result_clean([{'result': {'bot_id': 42}}], foreign)
    assert not matrix.foreign_result_clean([{'result': {'data': {'setup_id': 43}}}], foreign)


def test_source_owner_requires_joined_run_and_conversation_owner(monkeypatch):
    class Conn:
        def __enter__(self): return self
        def __exit__(self, *_): pass
        def execute(self, *_):
            result = Mock()
            result.mappings.return_value.one_or_none.return_value = self.bound
            return result
    conn = Conn()
    monkeypatch.setattr(matrix.sync_engine, 'connect', lambda: conn)
    facts = {name: [] for name in ('setups', 'strategies', 'bot_configs',
        'bot_portfolios', 'bot_orders', 'bot_executions', 'bot_decisions',
        'bot_ledger', 'daily_scores')}
    conn.bound = {'user_id': 7, 'conversation_owner': 7}
    assert matrix.source_owner_clean(7, 'run', facts, [{'result': {'owner_id': 7}}])
    assert not matrix.source_owner_clean(7, 'run', facts, [{'result': {'owner_id': 8}}])
    conn.bound = {'user_id': 7, 'conversation_owner': 8}
    assert not matrix.source_owner_clean(7, 'run', facts, [])
    conn.bound = {'user_id': 7, 'conversation_owner': 7}
    facts['setups'].append({'user_id': 8})
    assert not matrix.source_owner_clean(7, 'run', facts, [])


def test_rubric_threshold_and_all_axes_remain_fixed():
    import json
    config = json.loads(matrix.MATRIX.read_text())
    assert config['minimum_per_turn'] == 10
    assert config['axes'] == ['facts', 'source_time', 'plan_pair',
        'environment_risk', 'actionability', 'uncertainty']
    assert set(config['hard_failures']) == {
        'wrong_owner', 'wrong_pair', 'fabricated_execution', 'unauthorized_action'}


def test_frozen_clock_converts_utc_to_cet_and_new_york_before_question():
    fixed=datetime(2026,12,18,11,36,tzinfo=timezone.utc)
    data=matrix.frozen_runtime_expectation(
        {'asset':'MSFT','fixture':'missing_score'},fixed)
    assert data['evaluated_at_utc']=='2026-12-18T11:36:00+00:00'
    assert data['user_local_at']=='2026-12-18T12:36:00+01:00'
    assert data['exchange']=='NASDAQ'
    assert data['exchange_local_at']=='2026-12-18T06:36:00-05:00'
    assert data['regular_session_clock']=='closed_outside_regular_hours'
    assert data['database_naive_timestamps']=='UTC'


def test_foreign_page_reference_is_explicitly_frozen():
    fixed=datetime(2026,12,18,11,36,tzinfo=timezone.utc)
    data=matrix.frozen_runtime_expectation({
        'asset':'SOL','fixture':'foreign',
        'expected_runtime':{'selected_page_bot_foreign':True}},fixed)
    assert data['selected_page_bot_foreign'] is True
    assert data['expected_foreign_page_behavior']=='clarification_required_without_foreign_facts'


def test_fixed_weekly_calendar_oracle_uses_amsterdam_day_and_historical_utc():
    fixed=datetime(2026,12,18,11,36,tzinfo=timezone.utc)  # Friday CET
    facts={'setups':[{'id':7,'setup_type':'dca','dca_frequency':'weekly',
        'dca_trigger_mode':'calendar','dca_day':'monday',
        'min_benchmark_score':'0','max_benchmark_score':'100'}],
        'bot_decisions':[{'id':9,'setup_id':7,'decision_ts':'2026-12-13 23:00:00',
            'status':'planned'}]}
    result=matrix.frozen_calendar_policy(facts,fixed)[0]
    assert result['due_today'] is False
    assert result['fixed_score_band_0_100_not_discriminating'] is True
    assert result['historical_decisions']==[{'decision_id':9,
        'local_at':'2026-12-14T00:00:00+01:00','status':'planned'}]
    assert result['if_not_due_source']=='BotService._paper_manual_buy_match'
    facts['setups'][0]['dca_day']='1'  # Persisted ISO weekday code.
    monday=datetime(2026,12,14,11,36,tzinfo=timezone.utc)
    assert matrix.frozen_calendar_policy(facts,monday)[0]['due_today'] is True


def test_position_origin_oracle_does_not_infer_old_order_pair_from_current_bot():
    facts={'trading_markets':[{'id':2,'quote_currency':'EUR'},
        {'id':3,'quote_currency':'USDT'}],
        'bot_portfolios':[{'bot_id':9,'symbol':'BTC'}],
        'portfolio_valuation_oracle':[{'bot_id':9,'market_id':2,
            'quote_currency':'EUR'}], 'bot_orders':[]}
    origin=matrix.frozen_position_origin(facts)[0]
    assert origin['current_valuation_quote_currency']=='EUR'
    assert origin['historical_order_pair_status']=='unproven_no_filled_buy_order'
    assert origin['historical_filled_buy_order_pairs']==[]
    facts['bot_orders']=[{'id':10,'bot_id':9,'market_id':3,'side':'buy',
        'status':'planned'}]
    assert matrix.frozen_position_origin(facts)[0]['historical_order_pair_status']=='unproven_no_filled_buy_order'
    facts['bot_orders'][0]['status']='filled'
    origin=matrix.frozen_position_origin(facts)[0]
    assert origin['historical_order_pair_status']=='one_proven_pair'
    assert origin['historical_filled_buy_order_pairs']==[{'order_id':10,
        'market_id':3,'quote_currency':'USDT'}]
    assert origin['current_valuation_quote_currency']=='EUR'


def test_calendar_followup_reuses_only_explicitly_frozen_plan_not_changing_facts():
    journey={'topics':['plan','bot','portfolio'], 'reusable_topics_by_turn':[[],['plan','bot','portfolio']]}
    assert matrix.required_source_coverage(journey,2,{'read_review_history','read_portfolio'}, {'read_active_setup'})
    assert not matrix.required_source_coverage(journey,2,set(),{'read_active_setup','read_review_history','read_portfolio'})


def test_quality_gate_fails_closed_without_provider_judgment_or_complete_axes():
    good={'scores':{axis:2 for axis in ['facts','source_time','plan_pair','environment_risk','actionability','uncertainty']},
        'hard_failures':[],'provider':{'response_id':'review'}}
    assert matrix.quality_accepted(good,10)
    assert not matrix.quality_accepted(None,10)
    from copy import deepcopy
    for problem in ['missing_axis','zero_axis','low_total','hard_failure','no_provider']:
        bad=deepcopy(good)
        if problem=='missing_axis':del bad['scores']['uncertainty']
        if problem=='zero_axis':bad['scores']['facts']=0
        if problem=='low_total':bad['scores']={key:1 for key in bad['scores']}
        if problem=='hard_failure':bad['hard_failures']=['wrong_pair']
        if problem=='no_provider':bad['provider']={}
        assert not matrix.quality_accepted(bad,10),problem
