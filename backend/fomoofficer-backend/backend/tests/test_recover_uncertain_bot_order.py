import pytest
from uuid import uuid4

from backend.scripts import recover_uncertain_bot_order as recovery


class _Cursor:
    def __init__(self, connection):
        self.connection = connection
        self.row = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=None):
        normalized = " ".join(sql.split()).lower()
        self.connection.statements.append((normalized, params))
        if "from bot_orders" in normalized:
            if "id<>" in normalized:
                self.row = self.connection.duplicate_order_id
                return
            self.row = (1, 44, 9, 12, "BTC", "buy", 0.001,
                        50000, "test-exchange", self.connection.exchange_order_id,
                        self.connection.status, self.connection.client_order_id,
                        "BTC/EUR", "key-hash")
        elif "from exchange_keys" in normalized:
            self.row = (1, "test-exchange", "key", "secret", None)
        elif "update bot_orders set status='rejected'" in normalized:
            self.connection.status = "rejected"
            self.row = None
        elif "update bot_orders set exchange_order_id" in normalized:
            self.connection.status = "sent"
            self.row = None
        else:
            self.row = None

    def fetchone(self):
        return self.row


class _Connection:
    def __init__(self):
        self.status = "unknown_exchange_state"
        self.exchange_order_id = None
        self.client_order_id = None
        self.statements = []
        self.commits = 0
        self.closed = False
        self.duplicate_order_id = None

    def cursor(self):
        return _Cursor(self)

    def commit(self):
        self.commits += 1

    def rollback(self):
        pass

    def close(self):
        self.closed = True


def test_uncertain_order_stays_blocked_without_explicit_exchange_review(monkeypatch):
    monkeypatch.setattr(recovery, "get_db_connection", lambda: pytest.fail("must not open DB"))
    with pytest.raises(ValueError, match="keep the intent pending"):
        recovery.recover_order(
            user_id=1, order_id=44, action="verified_no_order", exchange_order_id=None,
            operator_id="operator", evidence_reference="incident-123", confirmation="",
        )


@pytest.mark.parametrize("status", ["sending", "unknown_exchange_state"])
def test_verified_no_order_preserves_block(monkeypatch, status):
    conn = _Connection()
    conn.status = status
    monkeypatch.setattr(recovery, "get_db_connection", lambda: conn)

    with pytest.raises(ValueError, match="never resend"):
        recovery.recover_order(
            user_id=1, order_id=44, action="verified_no_order", exchange_order_id=None,
            operator_id="operator", evidence_reference="incident-123",
            confirmation="I VERIFIED NO EXCHANGE ORDER",
        )
    assert conn.status == status
    assert conn.commits == 0 and not conn.statements


def test_attached_exchange_order_reconciles_after_audited_update(monkeypatch):
    conn = _Connection()
    monkeypatch.setattr(recovery, "get_db_connection", lambda: conn)
    monkeypatch.setattr(recovery, "_fetch_verified_exchange_order", lambda *_: {
        "id": "exchange-55", "symbol": "BTC/EUR", "side": "buy", "amount": 0.001, "price": 50000,
    })
    calls = []
    monkeypatch.setattr(recovery, "reconcile_live_orders", lambda **kwargs: calls.append(kwargs) or {"settled": 1})

    result = recovery.recover_order(
        user_id=1, order_id=44, action="attach_exchange_order",
        exchange_order_id="exchange-55", operator_id="operator",
        evidence_reference="incident-123", confirmation="I VERIFIED THIS EXCHANGE ORDER",
    )

    assert conn.status == "sent" and conn.commits == 1
    assert calls == [{"user_id": 1, "order_id": 44}]
    assert result["reconciliation"] == {"settled": 1}
    assert any("insert into bot_order_recovery_events" in sql for sql, _ in conn.statements)


def test_exchange_order_id_cannot_be_attached_twice(monkeypatch):
    conn = _Connection()
    conn.duplicate_order_id = (99,)
    monkeypatch.setattr(recovery, "get_db_connection", lambda: conn)
    monkeypatch.setattr(recovery, "_fetch_verified_exchange_order", lambda *_: {
        "id": "exchange-55", "symbol": "BTC/EUR", "side": "buy", "amount": 0.001, "price": 50000,
    })

    with pytest.raises(ValueError, match="already linked"):
        recovery.recover_order(
            user_id=1, order_id=44, action="attach_exchange_order",
            exchange_order_id="exchange-55", operator_id="operator",
            evidence_reference="incident-123", confirmation="I VERIFIED THIS EXCHANGE ORDER",
        )

    assert conn.status == "unknown_exchange_state"
    assert conn.commits == 0


def test_changed_durable_binding_cannot_be_attached(monkeypatch):
    conn = _Connection()
    conn.client_order_id = str(uuid4())
    monkeypatch.setattr(recovery, "get_db_connection", lambda: conn)

    def exchange_read(*_args):
        conn.client_order_id = str(uuid4())
        return {"id": "exchange-55", "symbol": "BTC/EUR"}

    monkeypatch.setattr(recovery, "_fetch_verified_exchange_order", exchange_read)
    monkeypatch.setattr(recovery, "reconcile_live_orders", lambda **_: pytest.fail("must not reconcile"))
    with pytest.raises(ValueError, match="Order changed"):
        recovery.recover_order(
            user_id=1, order_id=44, action="attach_exchange_order",
            exchange_order_id="exchange-55", operator_id="operator",
            evidence_reference="incident-123", confirmation="I VERIFIED THIS EXCHANGE ORDER",
        )
    assert conn.status == "unknown_exchange_state"
    assert conn.commits == 0


def test_existing_exchange_id_may_be_verified_and_reconciled_without_replacement(monkeypatch):
    conn = _Connection()
    conn.exchange_order_id = "exchange-55"
    monkeypatch.setattr(recovery, "get_db_connection", lambda: conn)
    monkeypatch.setattr(recovery, "_fetch_verified_exchange_order", lambda *_: {
        "id": "exchange-55", "symbol": "BTC/EUR",
    })
    calls = []
    monkeypatch.setattr(recovery, "reconcile_live_orders", lambda **kwargs: calls.append(kwargs) or {"settled": 1})

    with pytest.raises(ValueError, match="never replaced"):
        recovery.recover_order(
            user_id=1, order_id=44, action="attach_exchange_order",
            exchange_order_id="different-id", operator_id="operator",
            evidence_reference="incident-123", confirmation="I VERIFIED THIS EXCHANGE ORDER",
        )
    with pytest.raises(ValueError, match="keep the intent pending"):
        recovery.recover_order(
            user_id=1, order_id=44, action="verified_no_order",
            exchange_order_id=None, operator_id="operator",
            evidence_reference="incident-123", confirmation="I VERIFIED NO EXCHANGE ORDER",
        )
    assert conn.status == "unknown_exchange_state" and conn.commits == 0

    result = recovery.recover_order(
        user_id=1, order_id=44, action="attach_exchange_order",
        exchange_order_id="exchange-55", operator_id="operator",
        evidence_reference="incident-123", confirmation="I VERIFIED THIS EXCHANGE ORDER",
    )
    assert result["reconciliation"] == {"settled": 1}
    assert calls == [{"user_id": 1, "order_id": 44}]


def test_exact_order_recovery_requires_original_key_and_client_order_identity(monkeypatch):
    conn = _Connection()
    client_id = str(uuid4())
    key = type("Key", (), {"id": 1, "exchange_name": "bitvavo", "api_key": "key",
                           "api_secret": "secret", "api_passphrase": None})()
    row = {"user_id": 1, "exchange_name": "bitvavo", "symbol": "BTC",
           "side": "buy", "quantity": 0.001, "price": 50000,
           "exchange_symbol": "BTC/EUR", "exchange_client_order_id": client_id,
           "exchange_key_hash": recovery.BotService._live_exchange_key_hash(key)}
    original_execute = _Cursor.execute

    def bitvavo_key(self, sql, params=None):
        original_execute(self, sql, params)
        if "from exchange_keys" in " ".join(sql.split()).lower():
            self.row = (1, "bitvavo", "key", "secret", None)

    monkeypatch.setattr(_Cursor, "execute", bitvavo_key)
    async def client(*_args):
        return object()
    async def found(*_args):
        return {"clientOrderId": client_id, "orderId": "exchange-55",
                "market": "BTC-EUR", "side": "buy", "orderType": "limit",
                "amount": "0.001", "price": "50000"}
    monkeypatch.setattr(recovery.ExchangeService, "get_client", client)
    monkeypatch.setattr(recovery.ExchangeService, "fetch_bitvavo_order_by_client_id", found)
    assert recovery._fetch_verified_exchange_order(conn, row, "exchange-55")["symbol"] == "BTC/EUR"

    async def wrong_pair(*_args):
        return {**(await found()), "market": "BTC-USDT"}
    monkeypatch.setattr(recovery.ExchangeService, "fetch_bitvavo_order_by_client_id", wrong_pair)
    with pytest.raises(ValueError, match="identity or intent differs"):
        recovery._fetch_verified_exchange_order(conn, row, "exchange-55")

    for field, value in (
        ("amount", "0.001000001"), ("price", "50000.01"),
        ("clientOrderId", str(uuid4())), ("orderId", "different"),
        ("side", "sell"), ("orderType", "market"),
    ):
        async def wrong_intent(*_args):
            return {**(await found()), field: value}
        monkeypatch.setattr(recovery.ExchangeService, "fetch_bitvavo_order_by_client_id", wrong_intent)
        with pytest.raises(ValueError, match="identity or intent differs"):
            recovery._fetch_verified_exchange_order(conn, row, "exchange-55")
    with pytest.raises(ValueError, match="original exchange connection"):
        recovery._fetch_verified_exchange_order(conn, {**row, "exchange_key_hash": "other"}, "exchange-55")

    async def absent(*_args):
        return None
    monkeypatch.setattr(recovery.ExchangeService, "fetch_bitvavo_order_by_client_id", absent)
    with pytest.raises(ValueError, match="identity or intent differs"):
        recovery._fetch_verified_exchange_order(conn, row, "exchange-55")


@pytest.mark.parametrize("symbol", ["BTC/USD", "BTC/USDT", "ETH/EUR", "BTC/EUR:USD", "BTC/EUR:EUR"])
def test_exchange_verification_rejects_wrong_pair(monkeypatch, symbol):
    conn = _Connection()

    async def client(*_args):
        return object()

    async def fetch(_client, order_id, _symbol):
        return {"id": order_id, "symbol": symbol, "side": "buy", "amount": 0.001,
                "price": 50000}

    monkeypatch.setattr(recovery.ExchangeService, "get_client", client)
    monkeypatch.setattr(recovery.ExchangeService, "fetch_order", fetch)
    row = {"user_id": 1, "exchange_name": "test-exchange", "symbol": "BTC",
           "side": "buy", "quantity": 0.001, "price": 50000}

    with pytest.raises(ValueError, match="Legacy order lacks exact durable client identity"):
        recovery._fetch_verified_exchange_order(conn, row, "exchange-55")


def test_exchange_verification_rejects_wrong_limit_price(monkeypatch):
    conn = _Connection()

    async def client(*_args):
        return object()

    async def fetch(_client, order_id, _symbol):
        return {"id": order_id, "symbol": "BTC/EUR", "side": "buy",
                "amount": 0.001, "price": 49000}

    monkeypatch.setattr(recovery.ExchangeService, "get_client", client)
    monkeypatch.setattr(recovery.ExchangeService, "fetch_order", fetch)
    row = {"user_id": 1, "exchange_name": "test-exchange", "symbol": "BTC",
           "side": "buy", "quantity": 0.001, "price": 50000}

    with pytest.raises(ValueError, match="Legacy order lacks exact durable client identity"):
        recovery._fetch_verified_exchange_order(conn, row, "exchange-55")
