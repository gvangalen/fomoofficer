"""Independent review findings preserved as account-epoch regression cases."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from backend.services.broker_account_performance_service import KeySnapshot,fingerprint
from backend.services.live_portfolio_allocation_service import account_epoch_fingerprint,_read_key_account,_account_cache
from backend.services import broker_connection_service as connection


def test_performance_fingerprint_uses_the_same_epoch_as_valuation_and_history():
    first=KeySnapshot(1,'bitvavo','synthetic-key','synthetic-secret',None,1,1,'eu')
    second=KeySnapshot(1,'bitvavo','synthetic-key','synthetic-secret',None,3,2,'eu')
    for key in [first,second]:
        identity=SimpleNamespace(connection_id=key.id,broker_name=key.exchange_name,
            credential_version=key.credential_version,region=key.region)
        assert fingerprint(key)==account_epoch_fingerprint(key,identity)
    assert fingerprint(first)!=fingerprint(second)


def test_unknown_free_does_not_remove_verified_total_cash():
    from backend.domain.broker_account_identity import BrokerAccountIdentity
    identity=BrokerAccountIdentity(11,83,83,1,'bitvavo','eu')
    key=SimpleNamespace(id=83,exchange_name='bitvavo',api_key='synthetic-key',credential_version=1,region='eu')
    class Client:
        async def fetch_balance(self):return {'total':{'EUR':100},'free':{}}
        async def close(self):pass
    async def factory():return Client()
    _account_cache.clear()
    data=asyncio.run(_read_key_account(key,11,client_factory=factory,identity=identity))
    assert data['total_eur']==100 and data['cash_eur'] is None
    _account_cache.clear()


def test_unverified_legacy_connection_still_blocks_development_second_account_gate(monkeypatch):
    repo=SimpleNamespace(lock_owner=AsyncMock(),list_accounts=AsyncMock(return_value=[{
        'status':'binding_required','broker_credential_version':1}]),create=AsyncMock())
    monkeypatch.setattr(connection,'BrokerAccountRepository',lambda session:repo)
    with pytest.raises(HTTPException) as error:
        asyncio.run(connection.connect_broker(SimpleNamespace(),user_id=11,broker_name='bybit',region='eu',
            display_label='Bybit EU',api_key='synthetic',api_secret='synthetic'))
    assert error.value.status_code==409
    repo.create.assert_not_awaited()
