"""Per-account epoch history and only jointly covered combined periods."""
import asyncio
from datetime import datetime,timezone,timedelta

import pytest
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker

from backend.tests.test_broker_account_identity_postgres import lab
from backend.domain.broker_account_identity import BrokerIdentityError
from backend.infrastructure.repositories.broker_account_repository import BrokerAccountRepository
from backend.services.broker_account_resolver import resolve_broker_credential
from backend.services.live_portfolio_allocation_service import account_epoch_fingerprint
from backend.services.live_portfolio_history_service import store_verified_account,read_broker_history,read_combined_history


def test_history_never_borrows_another_account_bucket_or_epoch(lab):
    _,schema,dsn,_=lab
    async def run():
        engine=create_async_engine(dsn.replace('postgresql://','postgresql+asyncpg://'),
            connect_args={'server_settings':{'search_path':schema}})
        try:
            async with async_sessionmaker(engine,expire_on_commit=False)() as session:
                repo=BrokerAccountRepository(session)
                second=await repo.create(user_id=11,broker_name='bybit',region='eu',display_label='Bybit EU',
                    api_key='synthetic-bybit-key',api_secret='synthetic-bybit-secret')
                await session.commit()
                first=await resolve_broker_credential(session,user_id=11,connection_id=1,credential_version=1)
                other=await resolve_broker_credential(session,user_id=11,connection_id=second['broker_connection_id'],credential_version=1)
                base=datetime.now(timezone.utc).replace(minute=0,second=0,microsecond=0)
                async def point(credential,at,qty,price,cash):
                    raw={**credential.identity.public_binding(),'connection_id':credential.identity.connection_id,
                        'connection_fingerprint':account_epoch_fingerprint(credential,credential.identity),
                        'exchange_name':credential.exchange_name,'as_of':at-timedelta(seconds=30),'observed_at':at,
                        'balance_time_basis':'provider','total_eur':cash,'cash_eur':cash,
                        'positions':{'BTC':qty},'prices_eur':{'BTC':price},'position_value_eur':qty*price}
                    assert await store_verified_account(session,11,raw)
                await point(first,base-timedelta(minutes=55),2,100,30)
                await point(first,base+timedelta(minutes=5),2,100,30)
                await point(other,base+timedelta(minutes=5,seconds=20),3,200,40)
                a=await read_broker_history(session,user_id=11,connection_id=1,credential_version=1)
                b=await read_broker_history(session,user_id=11,connection_id=other.identity.connection_id,credential_version=1)
                assert len(a['points'])==2 and all(p['equity_eur']==230 for p in a['points'])
                assert len(b['points'])==1 and b['points'][0]['equity_eur']==640
                combined=await read_combined_history(session,user_id=11)
                assert len(combined['points'])==1 and combined['points'][0]['equity_eur']==870
                assert combined['points'][0]['ts']==base+timedelta(minutes=5,seconds=20)
                assert combined['points'][0]['source_min_at']==base+timedelta(minutes=4,seconds=30)
                with pytest.raises(BrokerIdentityError):
                    await read_broker_history(session,user_id=12,connection_id=1,credential_version=1)
                with pytest.raises(BrokerIdentityError):
                    await read_broker_history(session,user_id=11,connection_id=1,credential_version=2)
        finally:await engine.dispose()
    asyncio.run(run())
