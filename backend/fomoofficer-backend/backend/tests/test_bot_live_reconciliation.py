from decimal import Decimal
import time

import pytest

from backend.services import bot_live_reconciliation as reconciliation

_FILL_TIMESTAMP = int(time.time() * 1000)


def _exchange_order(**changes):
    return {"id": "exchange-55", "symbol": "BTC/EUR", "side": "buy", "amount": 0.001,
            **changes}


def _bitvavo_order(fills, *, status="closed", side="buy"):
    filled = sum(Decimal(str(fill["amount"])) for fill in fills)
    cost = sum(Decimal(str(fill["amount"])) * Decimal(str(fill["price"])) for fill in fills)
    fee_paid = sum(Decimal(str(fill["fee"])) for fill in fills)
    currency = fills[0]["feeCurrency"]
    raw_fills = [dict(fill, settled=True, timestamp=fill.get("timestamp", _FILL_TIMESTAMP)) for fill in fills]
    return _exchange_order(
        status=status, side=side, filled=float(filled), cost=float(cost),
        average=float(cost / filled),
        info={"filledAmount": str(filled), "filledAmountQuote": str(cost),
              "feePaid": str(fee_paid), "feeCurrency": currency, "fills": raw_fills},
    )


@pytest.mark.parametrize("symbol", ["BTC/EUR:USD", "BTC/EUR:EUR", "BTC/USDT", "ETH/EUR"])
def test_reconciliation_rejects_non_spot_or_wrong_pair(symbol):
    assert not reconciliation.is_expected_eur_pair(symbol, "BTC")


def test_exact_spot_identity_keeps_usdt_and_eur_separate():
    assert reconciliation.is_expected_spot_pair("BTC/USDT", "BTC", "USDT")
    assert reconciliation.is_expected_spot_pair("BTC-EUR", "BTC", "EUR")
    assert not reconciliation.is_expected_spot_pair("BTC/EUR", "BTC", "USDT")
    assert not reconciliation.is_expected_spot_pair("BTC/USDT:USDT", "BTC", "USDT")
    assert not reconciliation.is_expected_spot_pair("BTC/USDT", "BTC", "")


def test_exact_live_reconciliation_keeps_market_id_after_catalog_deactivation(monkeypatch):
    connection = _Connection()
    connection.market_id = 123
    connection.exchange_name = "bitvavo"
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _bitvavo_order([
        {"id": "fill-1", "amount": "0.001", "price": "50000", "fee": "0", "feeCurrency": "EUR"},
    ]))
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", lambda **fields: ledger.append(fields))

    result = reconciliation.reconcile_live_orders()

    assert result["settled"] == 1
    assert ledger[0]["market_id"] == 123
    assert "trading_markets" not in connection.order_select_sql


def test_exact_eur_live_partial_fees_are_booked_once_from_cumulative_exchange_facts(monkeypatch):
    connection = _Connection()
    connection.market_id = 123
    connection.exchange_name = "bitvavo"
    ledger = []
    first_fill = {"id": "fill-1", "amount": "0.0004", "price": "50000",
                  "fee": "0.04", "feeCurrency": "EUR"}
    second_fill = {"id": "fill-2", "amount": "0.0006", "price": "50100",
                   "fee": "0.06", "feeCurrency": "EUR"}
    exchange = _bitvavo_order([first_fill], status="open")
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: exchange.copy())
    def book(**fields):
        ledger.append(fields)
        connection.fill_count += 1
        connection.booked_cash += abs(fields["cash_delta_eur"])
        connection.booked_qty += Decimal(str(fields["qty_delta"]))
        connection.booked_fee_eur += Decimal(fields["meta"]["fee_eur"])
        connection.booked_fee_base += Decimal(fields["meta"]["fee_base"])
        connection.booked_fills.append(fields["meta"]["booked_fills"])
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", book)

    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 0, "errors": 0}
    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 0, "errors": 0}
    first_timestamp = exchange["info"]["fills"][0]["timestamp"]
    monkeypatch.setattr(time, "time", lambda: first_timestamp / 1000 + 2)
    exchange.update(_bitvavo_order([first_fill, second_fill]))
    assert exchange["info"]["fills"][0]["timestamp"] == first_timestamp
    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 1, "errors": 0}
    assert [entry["cash_delta_eur"] for entry in ledger] == [Decimal("-20.04"), Decimal("-30.12")]
    assert [entry["qty_delta"] for entry in ledger] == [Decimal("0.0004"), Decimal("0.0006")]
    assert [entry["fill_sequence"] for entry in ledger] == [0, 1]
    assert [entry["meta"]["fee_eur"] for entry in ledger] == ["0.04", "0.06"]
    assert connection.status == "filled"


def test_exact_eur_live_rejects_latest_only_fee_after_partial_fill(monkeypatch):
    connection = _Connection()
    connection.market_id = 123
    connection.exchange_name = "bitvavo"
    ledger = []
    first_fill = {"id": "fill-1", "amount": "0.0004", "price": "50000",
                  "fee": "0.04", "feeCurrency": "EUR"}
    second_fill = {"id": "fill-2", "amount": "0.0006", "price": "50100",
                   "fee": "0.06", "feeCurrency": "EUR"}
    exchange = _bitvavo_order([first_fill], status="open")
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: exchange.copy())
    def book(**fields):
        ledger.append(fields)
        connection.fill_count += 1
        connection.booked_cash += abs(fields["cash_delta_eur"])
        connection.booked_qty += Decimal(str(fields["qty_delta"]))
        connection.booked_fee_eur += Decimal(fields["meta"]["fee_eur"])
        connection.booked_fills.append(fields["meta"]["booked_fills"])
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", book)

    assert reconciliation.reconcile_live_orders()["errors"] == 0
    latest_only = _bitvavo_order([second_fill])
    latest_only.update(filled=0.001, cost=50.06, average=50060)
    latest_only["info"]["filledAmount"] = "0.001"
    latest_only["info"]["filledAmountQuote"] = "50.06"
    exchange.update(latest_only)

    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 0, "errors": 1}
    assert connection.status == "sent"
    assert len(ledger) == 1
    assert ledger[0]["cash_delta_eur"] == Decimal("-20.04")


def test_exact_eur_live_rejects_changed_earlier_fill_on_next_poll(monkeypatch):
    connection = _Connection()
    connection.market_id = 123
    connection.exchange_name = "bitvavo"
    first = {"id": "fill-1", "amount": "0.0004", "price": "50000",
             "fee": "0.04", "feeCurrency": "EUR", "timestamp": int(time.time() * 1000)}
    exchange = _bitvavo_order([first], status="open")
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: exchange.copy())
    def book(**fields):
        connection.fill_count += 1
        connection.booked_cash += abs(fields["cash_delta_eur"])
        connection.booked_qty += Decimal(str(fields["qty_delta"]))
        connection.booked_fee_eur += Decimal(fields["meta"]["fee_eur"])
        connection.booked_fills.append(fields["meta"]["booked_fills"])
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", book)

    assert reconciliation.reconcile_live_orders()["errors"] == 0
    changed = dict(first, fee="0.03")
    second = {"id": "fill-2", "amount": "0.0006", "price": "50100",
              "fee": "0.06", "feeCurrency": "EUR", "timestamp": first["timestamp"]}
    exchange.update(_bitvavo_order([changed, second]))
    assert reconciliation.reconcile_live_orders()["errors"] == 1
    assert connection.status == "sent"
    assert connection.fill_count == 1


def test_exact_eur_live_accepts_bounded_exchange_rebate(monkeypatch):
    connection = _Connection()
    connection.market_id = 123
    connection.exchange_name = "bitvavo"
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _bitvavo_order([
        {"id": "fill-1", "amount": "0.001", "price": "50000",
         "fee": "-0.01", "feeCurrency": "EUR"},
    ]))
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", lambda **fields: ledger.append(fields))

    assert reconciliation.reconcile_live_orders()["settled"] == 1
    assert ledger[0]["cash_delta_eur"] == Decimal("-49.99")
    assert ledger[0]["meta"]["fee_eur"] == "-0.01"


def test_exact_eur_live_rejects_duplicate_exchange_fill_ids(monkeypatch):
    connection = _Connection()
    connection.market_id = 123
    connection.exchange_name = "bitvavo"
    fill = {"id": "same-fill", "amount": "0.0005", "price": "50000",
            "fee": "0.05", "feeCurrency": "EUR"}
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _bitvavo_order([fill, fill]))
    ledger = []
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", lambda **fields: ledger.append(fields))

    assert reconciliation.reconcile_live_orders()["errors"] == 1
    assert connection.status == "sent"
    assert ledger == []


def test_exact_eur_live_buy_books_base_fee_as_lower_net_position(monkeypatch):
    connection = _Connection()
    connection.market_id = 123
    connection.exchange_name = "bitvavo"
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _bitvavo_order([
        {"id": "fill-1", "amount": "0.001", "price": "50000",
         "fee": "0.0000025", "feeCurrency": "BTC"},
    ]))
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", lambda **fields: ledger.append(fields))

    assert reconciliation.reconcile_live_orders()["settled"] == 1
    assert ledger[0]["cash_delta_eur"] == Decimal("-50")
    assert ledger[0]["qty_delta"] == Decimal("0.0009975")
    assert ledger[0]["market_id"] == 123


def test_exact_eur_live_sell_books_eur_fee_as_lower_cash_proceeds(monkeypatch):
    connection = _Connection()
    connection.market_id = 123
    connection.exchange_name = "bitvavo"
    connection.side = "sell"
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _bitvavo_order([
        {"id": "fill-1", "amount": "0.001", "price": "50000",
         "fee": "0.1", "feeCurrency": "EUR"},
    ], side="sell"))
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", lambda **fields: ledger.append(fields))

    assert reconciliation.reconcile_live_orders()["settled"] == 1
    assert ledger[0]["cash_delta_eur"] == Decimal("49.9")
    assert ledger[0]["qty_delta"] == Decimal("-0.001")


@pytest.mark.parametrize("fee", [None, {"currency": "BNB", "cost": 0.1},
                                 {"currency": "EUR", "cost": 10}])
def test_exact_eur_live_fill_waits_for_supported_complete_fee(monkeypatch, fee):
    connection = _Connection()
    connection.market_id = 123
    connection.exchange_name = "bitvavo"
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    if fee is None:
        order = _exchange_order(status="closed", filled=0.001, cost=50, average=50000)
    else:
        order = _bitvavo_order([
            {"id": "fill-1", "amount": "0.001", "price": "50000",
             "fee": str(fee["cost"]), "feeCurrency": fee["currency"]},
        ])
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: order)
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", lambda **fields: ledger.append(fields))

    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 0, "errors": 1}
    assert connection.status == "sent"
    assert ledger == []


class _Cursor:
    def __init__(self, connection):
        self.connection = connection
        self.rows = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=None):
        normalized = " ".join(sql.split()).lower()
        if "from bot_orders" in normalized and "distinct" not in normalized and "for update" not in normalized:
            self.connection.order_select_sql = normalized
            self.rows = [(
                44, 1, 9, None, "BTC", self.connection.side, self.connection.exchange_name,
                "exchange-55", "BTC/EUR", 0.001, 50000,
                self.connection.executed_qty, self.connection.executed_price,
                self.connection.market_id,
            )] if self.connection.status == "sent" else []
        elif "for update" in normalized:
            self.rows = [(self.connection.status, self.connection.executed_qty, self.connection.executed_price)]
        elif "max(fill_sequence)" in normalized:
            self.rows = [(self.connection.fill_count,)]
        elif "meta->'booked_fills'" in normalized:
            self.rows = [(fills,) for fills in self.connection.booked_fills]
        elif "sum(abs(cash_delta_eur))" in normalized:
            self.rows = [(
                self.connection.booked_cash, self.connection.booked_qty,
                self.connection.booked_fee_eur, self.connection.booked_fee_base,
            )] if "fee_eur" in normalized else [
                (self.connection.booked_cash, self.connection.booked_qty)
            ] if "sum(qty_delta)" in normalized else [(self.connection.booked_cash,)]
        elif "update bot_orders set status" in normalized:
            self.connection.status = params[0]
            self.connection.executed_qty = params[1]
            self.connection.executed_price = params[2]
            self.rows = []
        elif "update bot_orders set updated_at" in normalized:
            self.connection.retry_advances += 1
            self.rows = []
        elif "insert into bot_executions" in normalized:
            self.connection.execution_writes += 1
            self.rows = []
        else:
            self.rows = []

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None


class _Connection:
    def __init__(self):
        self.status = "sent"
        self.executed_qty = 0
        self.executed_price = None
        self.fill_count = 0
        self.booked_cash = Decimal("0")
        self.booked_qty = Decimal("0")
        self.booked_fee_eur = Decimal("0")
        self.booked_fee_base = Decimal("0")
        self.booked_fills = []
        self.execution_writes = 0
        self.retry_advances = 0
        self.commits = 0
        self.market_id = None
        self.side = "buy"
        self.exchange_name = "test-exchange"
        self.order_select_sql = ""

    def cursor(self):
        return _Cursor(self)

    def commit(self):
        self.commits += 1

    def rollback(self):
        pass

    def close(self):
        pass


def test_reconciliation_records_confirmed_fill_once(monkeypatch):
    connection = _Connection()
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _exchange_order(**{
        "status": "closed", "filled": 0.0008, "average": 50100,
    }))
    def book(**kwargs):
        ledger.append(kwargs)
        connection.fill_count += 1
        connection.booked_cash += abs(kwargs["cash_delta_eur"])
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", book)

    first = reconciliation.reconcile_live_orders()
    second = reconciliation.reconcile_live_orders()

    assert first == {"processed": 1, "settled": 1, "errors": 0}
    assert second == {"processed": 0, "settled": 0, "errors": 0}
    assert connection.status == "filled"
    assert connection.execution_writes == 1
    assert len(ledger) == 1
    assert ledger[0]["qty_delta"] == 0.0008
    assert ledger[0]["cash_delta_eur"] == Decimal("-40.08")


def test_reconciliation_books_open_partial_fill_once(monkeypatch):
    connection = _Connection()
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _exchange_order(**{
        "status": "open", "filled": 0.0008, "average": 50100,
    }))
    def book(**kwargs):
        ledger.append(kwargs)
        connection.fill_count += 1
        connection.booked_cash += abs(kwargs["cash_delta_eur"])
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", book)

    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 0, "errors": 0}
    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 0, "errors": 0}
    assert connection.status == "sent"
    assert connection.execution_writes == 1
    assert connection.retry_advances == 1
    assert len(ledger) == 1
    assert ledger[0]["qty_delta"] == 0.0008


def test_reconciliation_books_only_new_quantity_on_terminal_fill(monkeypatch):
    connection = _Connection()
    ledger = []
    exchange = _exchange_order(status="open", filled=0.0004, average=50000)
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: exchange.copy())

    def book(**kwargs):
        ledger.append(kwargs)
        connection.fill_count += 1
        connection.booked_cash += abs(kwargs["cash_delta_eur"])
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", book)

    assert reconciliation.reconcile_live_orders()["settled"] == 0
    exchange.update(status="closed", filled=0.001, average=50100)
    assert reconciliation.reconcile_live_orders()["settled"] == 1
    assert [entry["fill_sequence"] for entry in ledger] == [0, 1]
    assert [entry["qty_delta"] for entry in ledger] == pytest.approx([0.0004, 0.0006])
    assert [entry["cash_delta_eur"] for entry in ledger] == [Decimal("-20.0000"), Decimal("-30.1000")]
    assert connection.executed_qty == 0.001
    assert connection.status == "filled"


def test_reconciliation_does_not_invent_fill_price_from_limit(monkeypatch):
    connection = _Connection()
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _exchange_order(**{
        "status": "closed", "filled": 0.0008, "price": 50000,
    }))
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", lambda **kwargs: ledger.append(kwargs))

    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 0, "errors": 1}
    assert connection.status == "sent"
    assert connection.retry_advances == 1
    assert ledger == []


def test_reconciliation_keeps_subcent_confirmed_fill(monkeypatch):
    connection = _Connection()
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _exchange_order(**{
        "status": "closed", "filled": 0.00000001, "average": 50000,
        "cost": 0.0005,
    }))

    def book(**kwargs):
        ledger.append(kwargs)
        connection.fill_count += 1
        connection.booked_cash += abs(kwargs["cash_delta_eur"])

    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", book)

    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 1, "errors": 0}
    assert ledger[0]["cash_delta_eur"] == Decimal("-0.0005")
    assert ledger[0]["qty_delta"] == pytest.approx(0.00000001)


def test_reconciliation_rejects_fill_larger_than_submitted_order(monkeypatch):
    connection = _Connection()
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: _exchange_order(**{
        "status": "closed", "filled": 0.002, "average": 50000,
    }))
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", lambda **kwargs: ledger.append(kwargs))

    assert reconciliation.reconcile_live_orders() == {"processed": 1, "settled": 0, "errors": 1}
    assert connection.status == "sent"
    assert ledger == []


@pytest.mark.parametrize("order", [
    _exchange_order(id="other-order", status="closed", filled=0.001, average=50000),
    _exchange_order(symbol="BTC/USD", status="closed", filled=0.001, average=50000),
    _exchange_order(side="sell", status="closed", filled=0.001, average=50000),
    _exchange_order(amount=0.002, status="closed", filled=0.001, average=50000),
])
def test_reconciliation_rejects_exchange_identity_mismatch(monkeypatch, order):
    connection = _Connection()
    ledger = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)
    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", lambda *_: order)
    monkeypatch.setattr(reconciliation, "record_bot_ledger_entry", lambda **kwargs: ledger.append(kwargs))

    assert reconciliation.reconcile_live_orders()["errors"] == 1
    assert connection.status == "sent"
    assert ledger == []


def test_unknown_exchange_status_does_not_starve_newer_order(monkeypatch):
    class Cursor:
        def __init__(self, connection):
            self.connection = connection
            self.rows = []

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, sql, params=None):
            normalized = " ".join(sql.split()).lower()
            if "from bot_orders" in normalized:
                assert "coalesce(o.updated_at, o.created_at)" in normalized
                order_id = min(self.connection.attempts, key=self.connection.attempts.get)
                self.rows = [(
                    order_id, 1, 9, None, "BTC", "buy", "test-exchange",
                    f"exchange-{order_id}", "BTC/EUR", 0.001, 50000, 0, None,
                    None,
                )]
            elif "update bot_orders set updated_at" in normalized:
                self.connection.attempts[params[0]] = self.connection.next_attempt
                self.connection.next_attempt += 1

        def fetchall(self):
            return self.rows

    class Connection:
        def __init__(self):
            self.attempts = {1: 0, 2: 1}
            self.next_attempt = 2

        def cursor(self):
            return Cursor(self)

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            pass

    connection = Connection()
    fetched = []
    monkeypatch.setattr(reconciliation, "get_db_connection", lambda: connection)

    def fetch(_conn, row):
        fetched.append(row["id"])
        return _exchange_order(id=f"exchange-{row['id']}", status="unrecognized")

    monkeypatch.setattr(reconciliation, "_fetch_exchange_order", fetch)
    reconciliation.reconcile_live_orders(limit=1)
    reconciliation.reconcile_live_orders(limit=1)

    assert fetched == [1, 2]
