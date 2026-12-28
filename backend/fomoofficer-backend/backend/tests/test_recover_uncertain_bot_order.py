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
        if "from bot_orders" in normalized:
            if "id<>" in normalized:
                self.row = self.connection.duplicate_order_id
                return
            assert "o.user_id=%s and o.id=%s" in normalized
            assert "o.execution_environment='live'" in normalized
            for field in ("decision_id", "idempotency_key", "broker_connection_id", "broker_credential_version",
                          "broker_credential_id", "broker_region"):
                assert f"p.{field}=o.{field}" in normalized
            assert "p.consumed_order_id=o.id" in normalized and "p.consumed_at is not null" in normalized
            assert "p.intent @> jsonb_build_object" in normalized
            if "for update" in normalized:
                assert "for update of o, p" in normalized
            self.row = (1, 44, 9, 12, "BTC", "buy", 0.001,
                        50000, self.connection.broker, self.connection.exchange_order_id,
                        self.connection.status, self.connection.client_order_id, "BTC/EUR", self.connection.key_hash,
                        21, 1, 1, "eu", "live") if params == (1, 44) else None
        elif "from broker_accounts" in normalized and "join exchange_keys" in normalized:
            # Keep the actual owner/account/epoch resolver SQL, not a first-key
            # lookup. Only this fixture's complete frozen identity is available.
            assert "a.user_id=%s" in normalized and "a.id=%s" in normalized
            assert "k.credential_version=%s" in normalized and "k.id=%s" in normalized
            self.description = [(name,) for name in ("user_id", "broker_connection_id", "broker_name", "region",
                "account_scope", "status", "credential_id", "credential_version", "is_active", "revoked_at",
                "api_key", "api_secret", "api_passphrase")]
            self.row = (1, 21, self.connection.broker, "eu", "spot", "active", 1, 1, True, None, "key", "secret", None) \
                if self.connection.active and params == (1, 21, 1, 1, 1) else None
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
        self.active = True
        self.broker = "bitvavo"
        self.exchange_order_id = None
        self.client_order_id = str(uuid4())
        key = type("Key", (), {"id": 1, "exchange_name": "bitvavo", "api_key": "key",
                               "api_secret": "secret", "api_passphrase": None})()
        self.key_hash = recovery.BotService._live_exchange_key_hash(key)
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
    duplicate_sql, params = next((sql, params) for sql, params in conn.statements if "id<>" in sql)
    assert "user_id=%s and broker_connection_id=%s" in duplicate_sql
    assert params == (1, 21, "exchange-55", 44)


@pytest.mark.parametrize("change", ["client_id", "revoked"])
def test_changed_durable_binding_cannot_be_attached(monkeypatch, change):
    conn = _Connection()
    conn.client_order_id = str(uuid4())
    monkeypatch.setattr(recovery, "get_db_connection", lambda: conn)

    def exchange_read(*_args):
        if change == "client_id":
            conn.client_order_id = str(uuid4())
        else:
            conn.active = False
        return {"id": "exchange-55", "symbol": "BTC/EUR"}

    monkeypatch.setattr(recovery, "_fetch_verified_exchange_order", exchange_read)
    monkeypatch.setattr(recovery, "reconcile_live_orders", lambda **_: pytest.fail("must not reconcile"))
    with pytest.raises(ValueError, match="Order changed|broker_connection_unavailable"):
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
        return _Client()

    async def fetch(_client, order_id, _symbol):
        return {"id": order_id, "symbol": symbol, "side": "buy", "amount": 0.001,
                "price": 50000}

    monkeypatch.setattr(recovery.ExchangeService, "get_client", client)
    monkeypatch.setattr(recovery.ExchangeService, "fetch_order", fetch)
    row = {"user_id": 1, "exchange_name": "bitvavo", "symbol": "BTC",
           "side": "buy", "quantity": 0.001, "price": 50000, **_binding()}

    with pytest.raises(ValueError, match="Legacy order lacks exact durable client identity"):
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

    with pytest.raises(ValueError, match="Legacy order lacks exact durable client identity"):
        recovery._fetch_verified_exchange_order(conn, row, "exchange-55")


def test_recovery_rejects_missing_foreign_or_rotated_account_before_provider(monkeypatch):
    conn = _Connection()
    async def no_client(*_args):
        pytest.fail("Invalid frozen identity must not open a broker client")
    monkeypatch.setattr(recovery.ExchangeService, "get_client", no_client)
    row = {"user_id": 1, "exchange_name": "bitvavo", "symbol": "BTC", "side": "buy",
           "quantity": 0.001, "price": 50000, "exchange_symbol": "BTC/EUR",
           "exchange_client_order_id": conn.client_order_id, "exchange_key_hash": conn.key_hash,
           **_binding()}
    for change in ({"user_id": 2}, {"broker_connection_id": None}, {"broker_connection_id": 22},
                   {"broker_credential_id": None}, {"broker_credential_id": 2}, {"broker_credential_version": 2}):
        with pytest.raises(ValueError, match="broker_(identity|connection)_unavailable"):
            recovery._fetch_verified_exchange_order(conn, {**row, **change}, "exchange-55")
    for change in ({"broker_region": "us"}, {"execution_environment": "paper"}):
        with pytest.raises(ValueError, match="broker_binding_changed"):
            recovery._fetch_verified_exchange_order(conn, {**row, **change}, "exchange-55")
    with pytest.raises(ValueError, match="broker_binding_changed"):
        recovery._fetch_verified_exchange_order(conn, {**row, "exchange_name": "bybit"}, "exchange-55")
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


def test_only_exact_eu_manual_pilot_can_open_a_client(monkeypatch):
    conn = _Connection()
    row = recovery._read_order(conn, 1, 44)

    async def no_client(*_args):
        pytest.fail("No provider lookup outside the exact pilot")

    monkeypatch.setattr(recovery.ExchangeService, "get_client", no_client)
    for broker in ("bitvavo", "bybit"):
        conn.broker = broker
        key = type("Key", (), {"id": 1, "exchange_name": broker, "api_key": "key",
                               "api_secret": "secret", "api_passphrase": None})()
        bound = {**row, "exchange_name": broker, "exchange_key_hash": recovery.BotService._live_exchange_key_hash(key)}
        for change in (
            {"symbol": "ETH", "exchange_symbol": "ETH/EUR"}, {"exchange_symbol": "BTC/USDT"},
            {"broker_region": "global"}, {"exchange_name": "bybiteu"}, {"exchange_name": "other"},
            {"exchange_client_order_id": None}, {"exchange_client_order_id": "legacy"},
            {"exchange_key_hash": None}, {"execution_environment": "paper"},
            {"broker_credential_version": 2}, {"broker_credential_id": 2}, {"user_id": 2},
        ):
            with pytest.raises(ValueError):
                recovery._fetch_verified_exchange_order(conn, {**bound, **change}, "exchange-55")


def test_bybit_eu_exact_spot_lookup_only_attaches_verified_identity(monkeypatch):
    from backend.services import bybit_eu_transport

    conn = _Connection()
    conn.broker = "bybit"
    key = type("Key", (), {"id": 1, "exchange_name": "bybit", "api_key": "key",
                           "api_secret": "secret", "api_passphrase": None})()
    conn.key_hash = recovery.BotService._live_exchange_key_hash(key)
    row = recovery._read_order(conn, 1, 44)
    exact = {"symbol": "BTCEUR", "orderLinkId": conn.client_order_id,
             "orderId": "exchange-55", "side": "Buy", "orderType": "Limit",
             "qty": "0.001", "price": "50000"}
    orders = [exact]
    calls = []

    class EUClient(_Client):
        id = "bybiteu"
        hostname = "bybit.eu"
        options = {"defaultType": "spot", "mica": True}
        urls = {"api": {"private": "https://api.bybit.eu"}}

        async def fetch_balance(self):
            pytest.fail("No account balance read")

        async def private_get_v5_order_realtime(self, params):
            assert params == {"category": "spot", "symbol": "BTCEUR",
                              "orderLinkId": conn.client_order_id, "limit": 1}
            calls.append("lookup")
            return {"retCode": 0, "result": {"list": orders}}

        async def close(self):
            calls.append("close")

    async def client(adapter, *_args):
        assert adapter == "bybiteu"
        return EUClient()

    monkeypatch.setattr(recovery.ExchangeService, "get_client", client)
    monkeypatch.setattr(bybit_eu_transport, "bind_eu_transport", lambda _: calls.append("pin"))
    assert recovery._fetch_verified_exchange_order(conn, row, "exchange-55") == {
        "id": "exchange-55", "symbol": "BTC/EUR"}
    assert calls == ["pin", "lookup", "close"]
    for orders in ([], [exact, exact], *(
        [{**exact, field: value}] for field, value in (
            ("symbol", "BTCUSDT"), ("orderLinkId", str(uuid4())), ("orderId", "other"),
            ("orderType", "Market"), ("side", "Sell"), ("qty", "0.001000001"),
            ("price", "50000.01"), ("price", "NaN"),
        )
    )):
        calls.clear()
        with pytest.raises(ValueError):
            recovery._fetch_verified_exchange_order(conn, row, "exchange-55")
        assert calls == ["pin", "lookup", "close"]
    orders = [exact]
    EUClient.hostname = "bybit.com"
    calls.clear()
    with pytest.raises(ValueError, match="broker_adapter_mismatch"):
        recovery._fetch_verified_exchange_order(conn, row, "exchange-55")
    assert calls == ["close"]
    assert conn.commits == 0 and not any(
        sql.startswith(("insert", "update", "delete")) for sql, _ in conn.statements)

    EUClient.hostname = "bybit.eu"
    calls.clear()
    monkeypatch.setattr(recovery, "get_db_connection", lambda: conn)

    def reconcile(**kwargs):
        assert conn.commits == 1 and conn.closed
        assert kwargs == {"user_id": 1, "order_id": 44}
        calls.append("reconcile")
        return {"settled": 0, "errors": 1}

    monkeypatch.setattr(recovery, "reconcile_live_orders", reconcile)
    result = recovery.recover_order(
        user_id=1, order_id=44, action="attach_exchange_order",
        exchange_order_id="exchange-55", operator_id="operator",
        evidence_reference="incident-123", confirmation="I VERIFIED THIS EXCHANGE ORDER",
    )
    assert calls == ["pin", "lookup", "close", "reconcile"]
    assert result["reconciliation"] == {"settled": 0, "errors": 1}
    assert conn.status == "sent"  # Lookup is not fill evidence.
    assert not any("bot_ledger" in sql for sql, _ in conn.statements)
