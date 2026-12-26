"""Synthetic owner/account/epoch negatives; no provider credentials or real orders."""
import asyncio
from dataclasses import replace
from types import SimpleNamespace

import pytest

from backend.domain.broker_account_identity import (
    BrokerAccountIdentity, BrokerIdentityError, execution_adapter,
)
from backend.services.broker_account_resolver import (
    credential_snapshot, resolve_broker_credential,
)


def row(**changes):
    return dict(user_id=11,broker_connection_id=21,credential_id=31,credential_version=1,
                broker_name='bybit',region='eu',account_scope='spot',status='active',
                is_active=True,revoked_at=None,api_key='synthetic-encrypted-key',
                api_secret='synthetic-encrypted-secret',api_passphrase=None,**changes)


def identity():
    return BrokerAccountIdentity(11,21,31,1,'bybit','eu')


def test_adapters_separate_region_from_market_data_venue():
    assert execution_adapter('bybit','eu') == 'bybiteu'
    assert execution_adapter('bitvavo','eu') == 'bitvavo'
    for broker, region in [('bybit','global'),('bybit','legacy_unverified'),
                           ('BINANCE','eu'),('bybiteu','eu'),('bybit','https://api.bybit.com')]:
        with pytest.raises(BrokerIdentityError):
            execution_adapter(broker,region)


@pytest.mark.parametrize('bad',[None,True,False,0,-1,'21',21.0])
def test_binding_identifiers_are_strict_positive_database_integers(bad):
    with pytest.raises(BrokerIdentityError):
        replace(identity(),connection_id=bad)


def test_bot_binding_rejects_other_owner_account_epoch_or_paper():
    good=dict(user_id=11,is_live=True,broker_connection_id=21,broker_credential_version=1)
    identity().require_bot(good)
    for changes in [dict(user_id=12),dict(is_live=False),dict(broker_connection_id=22),
                    dict(broker_credential_version=2),dict(broker_connection_id=None)]:
        with pytest.raises(BrokerIdentityError):
            identity().require_bot({**good,**changes})


def test_order_binding_never_uses_current_bot_or_broker_default():
    good=dict(user_id=11,execution_environment='live',broker_connection_id=21,
              broker_credential_id=31,broker_credential_version=1,
              broker_region='eu',exchange_name='bybit')
    identity().require_order(good)
    for changes in [dict(user_id=12),dict(broker_connection_id=22),dict(broker_credential_id=32),
                    dict(broker_credential_version=2),dict(broker_region='global'),
                    dict(exchange_name='bitvavo'),dict(execution_environment='paper')]:
        with pytest.raises(BrokerIdentityError):
            identity().require_order({**good,**changes})


def test_snapshot_never_exposes_credentials_through_repr_or_binding():
    snapshot=credential_snapshot(row())
    assert 'synthetic-encrypted' not in repr(snapshot)
    assert 'api_key' not in snapshot.identity.public_binding()
    assert 'credential_id' not in snapshot.identity.public_binding()
    for change in [dict(status='disabled'),dict(is_active=False),dict(revoked_at='synthetic-revocation'),dict(api_key=''),
                   dict(region='global'),dict(account_scope='margin')]:
        data=row(); data.update(change)
        with pytest.raises(BrokerIdentityError):
            credential_snapshot(data)


@pytest.mark.parametrize('rows',[[],[row(),row()]])
def test_missing_or_ambiguous_resolver_result_has_no_fallback(rows):
    class Session:
        async def execute(self,query,params):
            sql=str(query)
            assert 'a.user_id=:user_id' in sql
            assert 'a.id=:connection_id' in sql
            assert 'k.credential_version=:credential_version' in sql
            assert 'k.id=:credential_id' in sql
            return SimpleNamespace(mappings=lambda:SimpleNamespace(all=lambda:rows))
    with pytest.raises(BrokerIdentityError,match='broker_connection_unavailable'):
        asyncio.run(resolve_broker_credential(Session(),user_id=11,connection_id=21,
                                             credential_version=1,credential_id=31))


def test_factory_uses_real_pinned_sdk_eu_configuration_without_network(monkeypatch):
    import ccxt
    import ccxt.async_support as sdk
    from backend.services.exchange_service import ExchangeService
    assert ccxt.__version__=='4.5.98'
    called=[]
    async def factory(adapter,*_credentials):
        called.append(adapter)
        return sdk.bybiteu({'apiKey':'local-synthetic-key','secret':'local-synthetic-secret'})
    monkeypatch.setattr(ExchangeService,'get_client',factory)
    async def run():
        client=await credential_snapshot(row()).open_client()
        try:
            assert client.id=='bybiteu'
            request=client.sign('v5/market/tickers',['public'],'GET',{'category':'spot','symbol':'BTCEUR'})
            assert request['url'].startswith('https://api.bybit.eu/')
            signed=client.sign('v5/account/wallet-balance',['private'],'GET',{'accountType':'UNIFIED'})
            assert signed['url'].startswith('https://api.bybit.eu/')
            assert 'local-synthetic-key' not in signed['url']
        finally:
            await client.close()
    asyncio.run(run())
    assert called==['bybiteu']


def test_factory_refuses_global_or_redirected_sdk_configuration(monkeypatch):
    import ccxt.async_support as sdk
    from backend.services.exchange_service import ExchangeService
    async def run():
        for variant in ['global','redirect','margin']:
            client=sdk.bybiteu()
            if variant=='global':client.hostname='bybit.com'
            elif variant=='redirect':client.urls['api']['private']='https://api.bybit.com'
            else:client.options['defaultType']='swap'
            async def factory(*_args):return client
            monkeypatch.setattr(ExchangeService,'get_client',factory)
            with pytest.raises(BrokerIdentityError):
                await credential_snapshot(row()).open_client()
    asyncio.run(run())
