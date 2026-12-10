"""An exact Live assessment may persist evidence, but no order side effects."""

from datetime import date

import pytest

from backend.engine import trading_bot_execution as worker


@pytest.mark.parametrize("mode", ["manual", "auto"])
@pytest.mark.parametrize("quote", ["EUR", "USDT"])
@pytest.mark.parametrize("identity_valid", [True, False])
@pytest.mark.parametrize("quote_changed", [False, True])
def test_exact_live_assessment_never_reaches_order_path(
    monkeypatch, mode, quote, identity_valid, quote_changed,
):
    events = []

    class Cursor:
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def execute(self, query, params):
            events.append((query, params))
        def fetchone(self):
            return None

    class Connection:
        def cursor(self):
            return Cursor()
        def commit(self):
            events.append(("commit", None))
        def rollback(self):
            pytest.fail("assessment unexpectedly rolled back")
        def close(self):
            pass

    bot = {
        "bot_id": 8, "strategy_id": 9, "setup_id": 10,
        "symbol": "BTC", "market_id": 44, "mode": mode,
        "setup_type": "trade", "is_live": True,
        "budget": {"total_eur": 100, "daily_limit_eur": 100,
                   "min_order_eur": 10, "max_order_eur": 100},
    }
    monkeypatch.setattr(worker, "get_db_connection", Connection)
    monkeypatch.setattr(worker, "_lock_active_owner", lambda *_: True)
    monkeypatch.setattr(worker, "_get_active_bots", lambda *_a, **_kw: [bot])
    monkeypatch.setattr(worker, "_verified_pair_bot_identity", lambda *_: {
        "market_id": 44, "symbol": "BTC", "quote_currency": quote,
    })
    monkeypatch.setattr(worker, "_lock_exact_live_assessment_identity",
                        lambda *_: "a" * 64 if identity_valid else None)
    monkeypatch.setattr(worker, "PAPER_AUTO_EXIT_CUTOVER", True)
    monkeypatch.setattr(worker, "_maybe_execute_paper_position_exit",
                        lambda **_: pytest.fail("Paper exit reached from Live assessment"))
    monkeypatch.setattr(worker, "_get_daily_scores", lambda *_a, **_kw: {
        "market": 70, "macro": 70, "technical": 70, "setup": None,
        "_source_available": {"market_score": True, "macro_score": True,
                              "technical_score": True, "setup_score": False},
    })
    price_reads = []
    def price(_conn, _symbol, **kwargs):
        assert kwargs["market_id"] == 44
        assert kwargs["max_age_seconds"] > 0
        price_reads.append(True)
        measurement_id = 6 if quote_changed and len(price_reads) > 1 else 5
        return worker._SourcedPrice(50_000.0, {
            "market_id": 44, "measurement_id": measurement_id,
            "source_observed_at_utc": "2026-12-10T12:00:00+00:00",
        })
    monkeypatch.setattr(worker, "_get_live_price", price)
    monkeypatch.setattr(worker, "_get_strategy_setup_payload", lambda *_a, **_kw: {
        "setup_type": "trade", "symbol": "BTC", "execution_mode": "fixed",
        "base_amount": 50, "price_currency": "EUR", "price_currency_confirmed": True,
    })
    monkeypatch.setattr(worker, "_get_current_benchmark_weights", lambda *_: (
        {"market_score": 1 / 3, "macro_score": 1 / 3,
         "technical_score": 1 / 3}, "saved",
    ))
    monkeypatch.setattr(worker, "_get_saved_setup_conditions", lambda *_: {
        "id": 10, "symbol": "BTC", "market_id": 44,
        "min_benchmark_score": 40,
    })
    monkeypatch.setattr(worker, "_get_saved_strategy_plan", lambda *_: {
        "entry": 49_000.0, "stop_loss": 47_000.0, "targets": [52_000.0],
    })
    monkeypatch.setattr(worker, "_get_trade_quote_fx_context",
                        lambda *_a, **_kw: pytest.fail("Live plan reread a second quote"))
    monkeypatch.setattr(worker, "get_bot_portfolio_state", lambda *_: {
        "cash": 0, "qty": 0, "invested": 0,
    })
    monkeypatch.setattr(worker, "get_today_spent_eur", lambda *_: 0)
    monkeypatch.setattr(worker, "_get_live_cash_balance", lambda *_: 100)
    monkeypatch.setattr(worker, "run_bot_brain", lambda **_: {
        "action": "buy", "amount_eur": 50, "confidence": 0.8,
        "metrics": {}, "guardrails_result": {"allowed": True},
    })
    monkeypatch.setattr(worker, "_enforce_setup_match_on_buy", lambda brain, *_: brain)
    monkeypatch.setattr(worker, "_enforce_entry_signal", lambda brain, *_: brain)
    monkeypatch.setattr(worker, "_hold_for_unconverted_trade_levels", lambda brain, *_: brain)
    for name in ("_clear_existing_pending_orders_for_day", "build_order_proposal",
                 "_persist_bot_order", "_auto_execute_decision", "_touch_bot_last_run"):
        monkeypatch.setattr(worker, name,
                            lambda *_a, **_kw: pytest.fail("order side effect reached"))
    def persist(**kwargs):
        events.append(("persist", kwargs))
        return 123
    monkeypatch.setattr(worker, "_persist_decision_and_order", persist)

    result = worker.run_trading_bot_execution(
        user_id=7, bot_id=8, report_date=date.today(), live_assessment_only=True,
    )

    assert result["ok"] is True
    assert events[0] == ("SELECT pg_advisory_xact_lock(%s, 0)", (7,))
    persisted = [value for kind, value in events if kind == "persist"]
    if quote != "EUR" or not identity_valid or quote_changed:
        assert persisted == []
        assert result["decisions"] == []
    else:
        assert len(persisted) == 1
        assert persisted[0]["decision_kind"] == "live_manual_assessment"
        assert persisted[0]["market_id"] == 44
        assert persisted[0]["decision"]["trade_plan"]["market_price"] == 50_000.0
        assert persisted[0]["decision"]["trade_plan"]["fx_eur_per_unit"] == 1.0
        assert result["decisions"][0]["execution_status"] == "assessment_only_no_order"


def test_append_only_live_decision_uses_no_daily_upsert(monkeypatch):
    class Cursor:
        query = None
        params = None
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def execute(self, query, params):
            if "INSERT INTO bot_decisions" in query:
                self.query, self.params = query, params
        def fetchone(self):
            return (123,)
    cursor = Cursor()
    class Connection:
        def cursor(self):
            return cursor
    monkeypatch.setattr(worker, "_persist_trade_plan", lambda **_: None)
    worker._persist_decision_and_order(
        conn=Connection(), user_id=7, bot_id=8, strategy_id=9,
        setup_id=10, report_date=date.today(),
        decision={"action": "hold", "symbol": "BTC"}, scores={},
        market_id=44, is_live=True, decision_kind="live_manual_assessment",
    )
    assert "ON CONFLICT" not in cursor.query
    assert "decision_kind" in cursor.query
    assert "live_manual_assessment" in cursor.params


def test_selected_live_bot_snapshot_locks_full_config_before_use(monkeypatch):
    calls = []
    class Cursor:
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def execute(self, query, params):
            calls.append((query, params))
        def fetchall(self):
            return []
    class Connection:
        def cursor(self):
            return Cursor()
    monkeypatch.setattr(worker, "_table_exists", lambda *_: True)
    assert worker._get_active_bots(
        Connection(), 7, selected_bot_id=8, lock_parents=True,
    ) == []
    query, params = calls[0]
    assert "AND b.id = %s" in query
    assert "FOR SHARE OF b, s, st" in query
    assert params == (7, 8)


def test_paused_bot_is_selected_only_for_exact_manual_assessment(monkeypatch):
    calls = []
    class Cursor:
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def execute(self, query, params):
            calls.append((query, params))
        def fetchall(self):
            return []
    class Connection:
        def cursor(self):
            return Cursor()
    monkeypatch.setattr(worker, "_table_exists", lambda *_: True)
    worker._get_active_bots(Connection(), 7)
    worker._get_active_bots(Connection(), 7, selected_bot_id=8,
                            lock_parents=True, include_paused_selected=True)
    assert "b.is_active = TRUE" in calls[0][0]
    assert "b.is_active = TRUE" not in calls[1][0]
    assert "AND b.id = %s" in calls[1][0]
    assert "FOR SHARE OF b, s, st" in calls[1][0]
    assert calls[1][1] == (7, 8)
    with pytest.raises(ValueError):
        worker._get_active_bots(Connection(), 7, include_paused_selected=True)


def test_paused_assessment_identity_uses_same_owner_and_parent_locks():
    class Cursor:
        query = None
        params = None
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def execute(self, query, params):
            self.query, self.params = query, params
        def fetchone(self):
            return None
    cursor = Cursor()
    class Connection:
        def cursor(self):
            return cursor
    assert worker._lock_exact_live_assessment_identity(Connection(), 7, {
        "bot_id": 8, "mode": "manual", "strategy_id": 9,
        "market_id": 44, "setup_id": 10, "symbol": "BTC",
    }) is None
    assert "b.is_active=TRUE" not in cursor.query
    assert "b.is_live=TRUE" in cursor.query
    assert "FOR SHARE OF b, s, st, tm" in cursor.query
    assert cursor.params == (8, 7, "manual", 9, 44, 10, "BTC")
