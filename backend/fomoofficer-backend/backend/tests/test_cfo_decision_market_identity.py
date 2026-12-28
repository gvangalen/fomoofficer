from copy import deepcopy
import pytest
from backend.services.finn_v2_tool_adapters.setup_market_identity import decision_market_identity


def stock(symbol='AAPL'):
    return dict(symbol=symbol, bot_symbol=symbol, strategy_symbol=symbol, setup_symbol=symbol,
                decision_strategy_id=3, bot_strategy_id=3, strategy_id=3,
                decision_setup_id=4, strategy_setup_id=4, setup_id=4)


@pytest.mark.parametrize('symbol', ['AAPL', 'MSFT', 'SPY'])
def test_catalog_stock_decision_requires_complete_parent_chain(symbol):
    row = stock(symbol)
    assert decision_market_identity(row) == (symbol+'/USD', True)
    for key in ('decision_strategy_id','bot_strategy_id','strategy_id',
                'decision_setup_id','strategy_setup_id','setup_id'):
        mismatch = deepcopy(row); mismatch[key] = 900
        assert decision_market_identity(mismatch)[1] is False
    for key in ('symbol','bot_symbol','strategy_symbol','setup_symbol'):
        mismatch = deepcopy(row); mismatch[key] = symbol+'/EUR'
        assert decision_market_identity(mismatch)[1] is False
    for key in ('decision_market_id','bot_market_id','strategy_market_id','setup_market_id'):
        mismatch = deepcopy(row); mismatch[key] = 900
        assert decision_market_identity(mismatch)[1] is False


def test_crypto_cannot_borrow_catalog_quote_or_sibling_market():
    assert decision_market_identity(stock('BTC')) == (None, False)
    row = dict(symbol='BTC', market_asset_symbol='BTC', quote_currency='EUR',
               decision_market_id=7, bot_market_id=7, strategy_market_id=7, setup_market_id=7)
    assert decision_market_identity(row) == ('BTC/EUR', True)
    row['setup_market_id'] = 8
    assert decision_market_identity(row) == ('BTC/EUR', False)


def test_stock_market_id_does_not_prove_unchanged_plan_parent():
    row = dict(stock(), market_asset_symbol='AAPL', quote_currency='USD',
               decision_market_id=7, bot_market_id=7, strategy_market_id=7, setup_market_id=7)
    assert decision_market_identity(row) == ('AAPL/USD', True)
    row['decision_setup_id'] = 99
    assert decision_market_identity(row) == ('AAPL/USD', False)


@pytest.mark.parametrize('field,value', [('bot_symbol','AAPL/EUR'), ('setup_symbol','MSFT'),
    ('strategy_symbol','AAPL/EUR')])
def test_stock_market_id_rejects_conflicting_instrument_fields(field, value):
    row = dict(stock(), market_asset_symbol='AAPL', quote_currency='USD',
               decision_market_id=7, bot_market_id=7, strategy_market_id=7, setup_market_id=7)
    row[field] = value
    assert decision_market_identity(row)[1] is False


def test_legacy_stock_strategy_keeps_trading_quote_unknown_without_inventing_level_currency():
    import asyncio
    from backend.services.finn_v2_tool_adapters.strategy_tool_adapter import StrategyToolAdapter
    strategy = dict(id=3,setup_id=4,name='Mijn aandeelplan',symbol='AAPL',setup_symbol='AAPL',
        setup_market_id=None,entry=100,stop_loss=70,targets=[120],data={})
    result = asyncio.run(StrategyToolAdapter().execute(strategy=strategy,resolution_source='owner'))
    assert result['data'].symbol == 'AAPL'
    assert result['data'].market_id is None
    assert result['data'].pair_identity == 'unknown'
    assert result['data'].pair is None
    assert result['data'].quote_currency is None
    assert result['data'].price_currency is None
    assert result['data'].price_currency_status == 'unconfirmed'


@pytest.mark.parametrize('symbol,quote,expected', [('AAPL',None,'AAPL/USD'),('MSFT','USD','MSFT/USD'),
    ('BTC','EUR',None),('AAPL','EUR',None)])
def test_score_identity_uses_catalog_only_for_stock(symbol,quote,expected):
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from backend.services.finn_v2_tool_adapters.score_tool_adapter import ScoreToolAdapter
    adapter = ScoreToolAdapter(None)
    adapter.context = SimpleNamespace(benchmark_for_asset=AsyncMock(return_value=dict(symbol=symbol,
        as_of='2026-12-18',source_status='available',benchmark_score=40,benchmark_weights={},
        reported_scores={},component_source_status={})))
    result = asyncio.run(adapter.execute(user_id=7,asset=symbol,quote_currency=quote))
    assert result['data'].pair == expected
    if symbol == 'AAPL' and quote == 'EUR':
        assert result['data'].benchmark_score is None
