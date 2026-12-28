import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

from backend.services.finn_coach_feed_service import FinnCoachFeedService, _fallback


class ActiveSession:
    async def execute(self, sql, params):
        assert "FROM users" in str(sql)
        assert params == {"user_id": 7}
        return SimpleNamespace(scalar_one_or_none=lambda: True)



def _install_deposit_account(monkeypatch, *, status="active", resolver_rejects=False):
    from backend.domain.broker_account_identity import BrokerAccountIdentity, BrokerIdentityError
    from backend.services.broker_account_resolver import BrokerCredentialSnapshot
    async def accounts(repo, user_id):
        assert user_id == 7
        return [{"broker_connection_id": 12, "broker_credential_version": 2,
                 "broker_name": "bitvavo", "broker_region": "eu", "status": status}]
    async def resolve(session, *, user_id, connection_id, credential_version):
        assert (user_id, connection_id, credential_version) == (7, 12, 2)
        if resolver_rejects:
            raise BrokerIdentityError("broker_connection_unavailable")
        return BrokerCredentialSnapshot(BrokerAccountIdentity(7, 12, 45, 2, "bitvavo", "eu"),
                                        "synthetic-deposit-key", "synthetic-deposit-secret")
    monkeypatch.setattr("backend.infrastructure.repositories.broker_account_repository.BrokerAccountRepository.list_accounts", accounts)
    monkeypatch.setattr("backend.services.broker_account_resolver.resolve_broker_credential", resolve)


def _deposit(transaction_id, *, when, amount="1000.00", currency="EUR", kind="deposit"):
    return {"transactionId": transaction_id, "type": kind,
            "executedAt": when.isoformat(), "receivedCurrency": currency,
            "receivedAmount": amount}


def test_recent_verified_bitvavo_deposit_creates_one_portfolio_event(monkeypatch):
    _install_deposit_account(monkeypatch)
    now = datetime.now(timezone.utc)
    pages = [{"currentPage": 1, "totalPages": 2,
              "items": [_deposit("deposit-a", when=now - timedelta(minutes=10))]},
             {"currentPage": 2, "totalPages": 2,
              "items": [_deposit("deposit-b", when=now - timedelta(minutes=5),
                                 amount="0.25", currency="BTC")]}]
    class Client:
        def __init__(self):
            self.request = AsyncMock(side_effect=pages)
            self.close = AsyncMock()

    client = Client()
    client.id = "bitvavo"
    async def keys(_repo, user_id):
        assert user_id == 7
        return [SimpleNamespace(id=12, exchange_name="bitvavo", api_key="key",
                                api_secret="secret", api_passphrase=None)]
    async def get_client(adapter, api_key, api_secret, passphrase):
        assert (adapter, api_key, api_secret, passphrase) == (
            "bitvavo", "synthetic-deposit-key", "synthetic-deposit-secret", None)
        return client
    monkeypatch.setattr("backend.infrastructure.repositories.exchange_repository.ExchangeRepository.get_active_keys", keys)
    monkeypatch.setattr("backend.services.exchange_service.ExchangeService.get_client", get_client)
    feed = FinnCoachFeedService(ActiveSession())
    feed.publish = AsyncMock(side_effect=["first", "second"])

    assert asyncio.run(feed.reconcile_bitvavo_deposits(user_id=7)) == ["first", "second"]
    first, second = [call.kwargs for call in feed.publish.await_args_list]
    assert first["event_key"] == "bitvavo-deposit:12:deposit-a"
    assert second["event_key"] == "bitvavo-deposit:12:deposit-b"
    assert first["event_type"] == "live_deposit_received"
    assert first["evidence"]["amount"] == "1000"
    assert first["evidence"]["currency"] == "EUR"
    assert second["evidence"]["amount"] == "0.25" and second["evidence"]["currency"] == "BTC"
    assert second["source_observed_at"] == now - timedelta(minutes=5)
    assert first["evidence"]["broker_connection_id"] == 12
    assert first["evidence"]["broker_credential_version"] == 2
    assert first["source_observed_at"] == now - timedelta(minutes=10)
    assert "Storting" in _fallback("live_deposit_received", "Live", first["evidence"])["nl"]["title"]
    assert client.request.await_count == 2
    assert client.request.await_args_list[0].args[:3] == ("account/history", ["private"], "GET")
    assert client.request.await_args_list[0].args[3]["type"] == "deposit"
    client.close.assert_awaited_once()


def test_incomplete_or_unconfirmed_deposit_is_not_reported(monkeypatch):
    _install_deposit_account(monkeypatch)
    now = datetime.now(timezone.utc)
    rows = [_deposit("bad", when=now - timedelta(minutes=3), amount="NaN"),
            _deposit("trade", when=now - timedelta(minutes=2), kind="buy"),
            _deposit("old", when=now - timedelta(days=8))]
    client = SimpleNamespace(id="bitvavo", request=AsyncMock(return_value={
        "currentPage": 1, "totalPages": 1, "items": rows}), close=AsyncMock())
    async def keys(_repo, _user_id):
        return [SimpleNamespace(id=12, exchange_name="bitvavo", api_key="key",
                                api_secret="secret", api_passphrase=None)]
    async def get_client(adapter, api_key, api_secret, passphrase):
        assert (adapter, api_key, api_secret, passphrase) == (
            "bitvavo", "synthetic-deposit-key", "synthetic-deposit-secret", None)
        return client
    monkeypatch.setattr("backend.infrastructure.repositories.exchange_repository.ExchangeRepository.get_active_keys", keys)
    monkeypatch.setattr("backend.services.exchange_service.ExchangeService.get_client", get_client)
    feed = FinnCoachFeedService(ActiveSession())
    feed.publish = AsyncMock()
    assert asyncio.run(feed.reconcile_bitvavo_deposits(user_id=7)) == []
    feed.publish.assert_not_awaited()


def test_missing_history_page_fails_closed(monkeypatch):
    _install_deposit_account(monkeypatch)
    now = datetime.now(timezone.utc)
    client = SimpleNamespace(id="bitvavo", request=AsyncMock(return_value={
        "currentPage": 1, "totalPages": 6,
        "items": [_deposit("deposit-a", when=now - timedelta(minutes=2))]}),
        close=AsyncMock())
    async def keys(_repo, _user_id):
        return [SimpleNamespace(id=12, exchange_name="bitvavo", api_key="key",
                                api_secret="secret", api_passphrase=None)]
    async def get_client(adapter, api_key, api_secret, passphrase):
        assert (adapter, api_key, api_secret, passphrase) == (
            "bitvavo", "synthetic-deposit-key", "synthetic-deposit-secret", None)
        return client
    monkeypatch.setattr("backend.infrastructure.repositories.exchange_repository.ExchangeRepository.get_active_keys", keys)
    monkeypatch.setattr("backend.services.exchange_service.ExchangeService.get_client", get_client)
    feed = FinnCoachFeedService(ActiveSession())
    feed.publish = AsyncMock()
    assert asyncio.run(feed.reconcile_bitvavo_deposits(user_id=7)) == []
    feed.publish.assert_not_awaited()
    client.close.assert_awaited_once()


def test_deactivated_user_does_not_read_broker_history(monkeypatch):
    class InactiveSession:
        async def execute(self, sql, params):
            assert "FROM users" in str(sql)
            assert params == {"user_id": 7}
            return SimpleNamespace(scalar_one_or_none=lambda: False)

    async def unexpected_keys(*_args):
        raise AssertionError("Broker keys must not be read")
    monkeypatch.setattr("backend.infrastructure.repositories.exchange_repository.ExchangeRepository.get_active_keys", unexpected_keys)
    feed = FinnCoachFeedService(InactiveSession())
    assert asyncio.run(feed.reconcile_bitvavo_deposits(user_id=7)) == []


def test_deposit_identity_separates_accounts_but_not_proven_credential_rotation(monkeypatch):
    from backend.domain.broker_account_identity import BrokerAccountIdentity
    from backend.services.broker_account_resolver import BrokerCredentialSnapshot
    now=datetime.now(timezone.utc);selection={'account':12,'version':2}
    async def accounts(repo,user_id):
        assert user_id==7
        return [{'broker_connection_id':selection['account'],'broker_credential_version':selection['version'],
                 'broker_name':'bitvavo','broker_region':'eu','status':'active'}]
    async def resolve(session,*,user_id,connection_id,credential_version):
        assert user_id==7 and (connection_id,credential_version)==(selection['account'],selection['version'])
        return BrokerCredentialSnapshot(BrokerAccountIdentity(7,connection_id,45+credential_version,credential_version,'bitvavo','eu'),'synthetic','synthetic')
    class Client:
        async def request(self,path,category,method,params):
            assert (path,category,method)==('account/history',['private'],'GET')
            return {'currentPage':1,'totalPages':1,'items':[_deposit('same-provider-id',when=now-timedelta(minutes=1))]}
        async def close(self):pass
    async def open_client(snapshot):return Client()
    monkeypatch.setattr('backend.infrastructure.repositories.broker_account_repository.BrokerAccountRepository.list_accounts',accounts)
    monkeypatch.setattr('backend.services.broker_account_resolver.resolve_broker_credential',resolve)
    monkeypatch.setattr(BrokerCredentialSnapshot,'open_client',open_client)
    feed=FinnCoachFeedService(ActiveSession());feed.publish=AsyncMock(return_value='observed')
    for account,version in [(12,2),(12,3),(13,1)]:
        selection.update(account=account,version=version)
        asyncio.run(feed.reconcile_bitvavo_deposits(user_id=7))
    first,rotated,replacement=[call.kwargs for call in feed.publish.await_args_list]
    assert first['event_key']==rotated['event_key']=='bitvavo-deposit:12:same-provider-id'
    assert first['revision']==rotated['revision']==first['event_key']
    assert replacement['event_key']==replacement['revision']=='bitvavo-deposit:13:same-provider-id'
    assert [first['evidence']['broker_credential_version'],rotated['evidence']['broker_credential_version']]==[2,3]
    assert all(call['event_key']!='bitvavo-deposit:same-provider-id' for call in (first,rotated,replacement))
