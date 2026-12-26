import pytest
from uuid import uuid4

from backend.scripts import recover_uncertain_bot_order as recovery


def _binding():
    return {"broker_connection_id": 21, "broker_credential_version": 1,
            "broker_credential_id": 1, "broker_region": "eu", "execution_environment": "live"}


class _Client:
    id = "bitvavo"
    async def close(self):
        pass

    async def create_order(self, *_args, **_kwargs):
        pytest.fail("Recovery must never submit an exchange order")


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
        if "from bot_orders" in normalized and "for update" not in normalized:
            if "id<>" in normalized:
                self.row = self.connection.duplicate_order_id
                return
            assert "o.user_id=%s and o.id=%s" in normalized
            assert "o.execution_environment='live'" in normalized
            self.row = (1, 44, 9, 12, "BTC", "buy", 0.001,
                        50000, "bitvavo", self.connection.exchange_order_id,
                        self.connection.status, None, "BTC/EUR", None,
                        21, 1, 1, "eu", "live") if params == (1, 44) else None
        elif "from broker_accounts" in normalized and "join exchange_keys" in normalized:
            # Keep the actual owner/account/epoch resolver SQL, not a first-key
            # lookup. Only this fixture's complete frozen identity is available.
            assert "a.user_id=%s" in normalized and "a.id=%s" in normalized
            assert "k.credential_version=%s" in normalized and "k.id=%s" in normalized
            self.description = [(name,) for name in ("user_id", "broker_connection_id", "broker_name", "region",
                "account_scope", "status", "credential_id", "credential_version", "is_active", "revoked_at",
                "api_key", "api_secret", "api_passphrase")]
            self.row = (1, 21, "bitvavo", "eu", "spot", "active", 1, 1, True, None, "key", "secret", None) \
                if params == (1, 21, 1, 1, 1) else None
        elif "from bot_orders" in normalized and "for update" in normalized:
            self.row = (self.connection.status, self.connection.exchange_order_id,
                        "bitvavo", "BTC", "buy", 0.001, 50000, 12)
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

    def fetchall(self):
        return [] if self.row is None else [self.row]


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
    with pytest.raises(ValueError, match="Confirm no order"):
        recovery.recover_order(
            user_id=1, order_id=44, action="verified_no_order", exchange_order_id=None,
            operator_id="operator", evidence_reference="incident-123", confirmation="",
        )


def test_verified_no_order_clears_block_and_records_audit(monkeypatch):
    conn = _Connection()
    monkeypatch.setattr(recovery, "get_db_connection", lambda: conn)

    result = recovery.recover_order(
        user_id=1, order_id=44, action="verified_no_order", exchange_order_id=None,
        operator_id="operator", evidence_reference="incident-123",
        confirmation="I VERIFIED NO EXCHANGE ORDER",
    )

    assert result == {"order_id": 44, "action": "verified_no_order", "status": "rejected"}
    assert conn.status == "rejected"
    assert conn.commits == 1 and conn.closed
    assert any("insert into bot_order_recovery_events" in sql for sql, _ in conn.statements)
    assert any("pg_advisory_xact_lock" in sql for sql, _ in conn.statements)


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
    duplicate_sql, params = next((sql, params) for sql, params in conn.statements if "id<>" in sql)
    assert "user_id=%s and broker_connection_id=%s" in duplicate_sql
    assert params == (1, 21, "exchange-55", 44)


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
    with pytest.raises(ValueError, match="never replaced"):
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
           "exchange_key_hash": recovery.BotService._live_exchange_key_hash(key), **_binding()}
    async def client(*_args):
        return _Client()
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
    with pytest.raises(ValueError, match="original exchange connection"):
        recovery._fetch_verified_exchange_order(conn, {**row, "exchange_key_hash": "other"}, "exchange-55")


@pytest.mark.parametrize("symbol", ["BTC/USD", "BTC/USDT", "ETH/EUR", "BTC/EUR:USD", "BTC/EUR:EUR"])
def test_exchange_verification_rejects_wrong_pair(monkeypatch, symbol):
    conn = _Connection()

    async def client(*_args):
        return _Client()

    async def fetch(_client, order_id, _symbol):
        return {"id": order_id, "symbol": symbol, "side": "buy", "amount": 0.001,
                "price": 50000}

    monkeypatch.setattr(recovery.ExchangeService, "get_client", client)
    monkeypatch.setattr(recovery.ExchangeService, "fetch_order", fetch)
    row = {"user_id": 1, "exchange_name": "bitvavo", "symbol": "BTC",
           "side": "buy", "quantity": 0.001, "price": 50000, **_binding()}

    with pytest.raises(ValueError, match="EUR pair"):
        recovery._fetch_verified_exchange_order(conn, row, "exchange-55")


def test_exchange_verification_rejects_wrong_limit_price(monkeypatch):
    conn = _Connection()

    async def client(*_args):
        return _Client()

    async def fetch(_client, order_id, _symbol):
        return {"id": order_id, "symbol": "BTC/EUR", "side": "buy",
                "amount": 0.001, "price": 49000}

    monkeypatch.setattr(recovery.ExchangeService, "get_client", client)
    monkeypatch.setattr(recovery.ExchangeService, "fetch_order", fetch)
    row = {"user_id": 1, "exchange_name": "bitvavo", "symbol": "BTC",
           "side": "buy", "quantity": 0.001, "price": 50000, **_binding()}

    with pytest.raises(ValueError, match="limit price"):
        recovery._fetch_verified_exchange_order(conn, row, "exchange-55")


def test_recovery_rejects_missing_foreign_or_rotated_account_before_provider(monkeypatch):
    conn = _Connection()
    async def no_client(*_args):
        pytest.fail("Invalid frozen identity must not open a broker client")
    monkeypatch.setattr(recovery.ExchangeService, "get_client", no_client)
    row = {"user_id": 1, "exchange_name": "bitvavo", "symbol": "BTC", "side": "buy",
           "quantity": 0.001, "price": 50000, **_binding()}
    for change in ({"user_id": 2}, {"broker_connection_id": None}, {"broker_connection_id": 22},
                   {"broker_credential_id": 2}, {"broker_credential_version": 2}):
        with pytest.raises(ValueError, match="broker_(identity|connection)_unavailable"):
            recovery._fetch_verified_exchange_order(conn, {**row, **change}, "exchange-55")
    assert not any(sql.startswith(("insert", "update", "delete")) for sql, _ in conn.statements)


@pytest.mark.parametrize("user_id,order_id", [(2, 44), (1, 45)])
def test_operator_recovery_cannot_read_or_change_another_owners_order(monkeypatch, user_id, order_id):
    conn = _Connection()
    monkeypatch.setattr(recovery, "get_db_connection", lambda: conn)
    monkeypatch.setattr(recovery, "_fetch_verified_exchange_order", lambda *_: pytest.fail("No broker read for a foreign order"))
    with pytest.raises(ValueError, match="Live order not found for this user and order ID"):
        recovery.recover_order(user_id=user_id, order_id=order_id, action="attach_exchange_order",
            exchange_order_id="exchange-55", operator_id="operator", evidence_reference="incident-123",
            confirmation="I VERIFIED THIS EXCHANGE ORDER")
    assert conn.status == "unknown_exchange_state" and conn.commits == 0 and conn.closed
    assert not any(sql.startswith(("insert", "update", "delete")) for sql, _ in conn.statements)
