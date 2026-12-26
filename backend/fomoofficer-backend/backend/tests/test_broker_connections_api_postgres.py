"""Real routes/SQL with synthetic local owner dependency and fake broker reads.

This is not a production-auth or browser/worker acceptance test.
"""
import asyncio
import time

import httpx
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker

from backend.api import exchange_api
from backend.infrastructure.database import get_db
from backend.utils.auth_utils import get_current_user
from backend.services.broker_account_resolver import BrokerCredentialSnapshot
from backend.services.live_portfolio_allocation_service import _account_cache
from backend.tests.test_broker_account_identity_postgres import lab  # existing isolated-loopback fixture


def test_real_account_routes_keep_owner_account_identity_and_unknown_coverage(lab,monkeypatch):
    conn,schema,dsn,_=lab
    owner={'id':11};read_calls=[]
    with conn.cursor() as cur:
        cur.execute("ALTER TABLE bot_orders ADD COLUMN status TEXT DEFAULT 'filled'")
    class Client:
        has={}
        def __init__(self,identity):self.identity=identity
        async def fetch_balance(self):
            read_calls.append(self.identity.connection_id)
            if self.identity.connection_id==2:raise RuntimeError('local synthetic unavailable')
            return {'total':{'EUR':30,'BTC':2},'free':{'EUR':30,'BTC':2},'timestamp':int(time.time()*1000)}
        async def fetch_ticker(self,pair):
            return {'symbol':pair,'last':100,'bid':99.99,'ask':100.01,'timestamp':int(time.time()*1000)}
        async def close(self):pass
    async def open_client(snapshot):return Client(snapshot.identity)
    monkeypatch.setattr(BrokerCredentialSnapshot,'open_client',open_client)
    _account_cache.clear()
    async def run():
        engine=create_async_engine(dsn.replace('postgresql://','postgresql+asyncpg://'),
            connect_args={'server_settings':{'search_path':schema}})
        sessions=async_sessionmaker(engine,expire_on_commit=False)
        app=FastAPI();app.include_router(exchange_api.router,prefix='/api')
        async def db():
            async with sessions() as session:yield session
        app.dependency_overrides[get_db]=db
        app.dependency_overrides[get_current_user]=lambda:dict(owner)
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://local.test') as client:
                response=await client.get('/api/exchange/connections')
                assert response.status_code==200
                assert response.headers['cache-control']=='private, no-store'
                data=response.json()['accounts']
                assert [a['broker_connection_id'] for a in data]==[1]
                assert 'synthetic-key' not in response.text and 'synthetic-secret' not in response.text
                assert 'api_key' not in response.text and 'api_secret' not in response.text
                response=await client.get('/api/exchange/connections/portfolio/overview')
                assert response.status_code==200 and response.json()['combined']['total_equity']==230
                assert read_calls==[1]
                owner['id']=12
                response=await client.get('/api/exchange/connections/portfolio/overview')
                assert response.status_code==200
                assert response.json()['combined']['total_equity'] is None
                assert response.json()['accounts'][0]['broker_connection_id']==2
                assert response.json()['accounts'][0]['equity_eur'] is None
                assert read_calls==[1,2]
                response=await client.delete('/api/exchange/connections/1')
                assert response.status_code==404
                owner['id']=11
                with conn.cursor() as cur:
                    cur.execute("INSERT INTO bot_orders(id,user_id,execution_environment,exchange_name,status) VALUES(91,11,'live','bitvavo','unknown_exchange_state')")
                response=await client.delete('/api/exchange/connections/1')
                assert response.status_code==409
                with conn.cursor() as cur:cur.execute("UPDATE bot_orders SET status='failed' WHERE id=91")
                response=await client.delete('/api/exchange/connections/1')
                assert response.status_code==200
                with conn.cursor() as cur:
                    cur.execute('SELECT is_active,revoked_at IS NOT NULL FROM exchange_keys WHERE id=1')
                    assert cur.fetchone()==(False,True)
                    cur.execute("SELECT status FROM broker_accounts WHERE id=1")
                    assert cur.fetchone()[0]=='disabled'
        finally:await engine.dispose()
    asyncio.run(run())
    _account_cache.clear()


def test_bitvavo_verified_result_survives_bybit_coexistence_and_failed_read(lab,monkeypatch):
    from datetime import datetime,timezone,timedelta
    from backend.services import broker_account_performance_service as performance
    from backend.infrastructure.repositories.broker_account_repository import BrokerAccountRepository
    from backend.services.multi_broker_portfolio_service import read_multi_broker_portfolio
    conn,schema,dsn,_=lab
    class Client:
        has={}
        def __init__(self,identity):self.identity=identity
        async def fetch_balance(self):
            if self.identity.broker_name=='bybit':raise RuntimeError('synthetic unavailable')
            return {'total':{'EUR':30,'BTC':2},'free':{'EUR':30,'BTC':2},'timestamp':int(time.time()*1000)}
        async def fetch_ticker(self,pair):
            return {'symbol':pair,'last':100,'bid':99.99,'ask':100.01,'timestamp':int(time.time()*1000)}
        async def close(self):pass
    async def open_client(snapshot):return Client(snapshot.identity)
    monkeypatch.setattr(BrokerCredentialSnapshot,'open_client',open_client)
    _account_cache.clear()
    async def run():
        engine=create_async_engine(dsn.replace('postgresql://','postgresql+asyncpg://'),
            connect_args={'server_settings':{'search_path':schema}})
        try:
            async with async_sessionmaker(engine,expire_on_commit=False)() as session:
                key_a=await performance._key(session,11,1,1)
                now=datetime.now(timezone.utc)
                state={'start_at':(now-timedelta(days=1)).isoformat(),'end_at':now.isoformat(),
                    'opening_equity_eur':'1000','closing_equity_eur':'1200',
                    'deposits_eur':'100','withdrawals_eur':'20','fees':{'EUR':'2'},
                    'fees_complete':True,'complete':True,'completed_at':now.isoformat(),
                    'reason':None,'count':3,'account_binding':performance.fingerprint(key_a),'exchange_name':'bitvavo'}
                await performance._save(session,11,key_a,state)
                before=await performance.read_performance(session,11,connection_id=1,credential_version=1)
                assert before['result_eur']==120 and before['coverage_complete'] is True
                repo=BrokerAccountRepository(session)
                binding=await repo.create(user_id=11,broker_name='bybit',region='eu',display_label='Bybit EU',
                    api_key='synthetic-bybit-key',api_secret='synthetic-bybit-secret')
                await session.commit()
                connection_b=binding['broker_connection_id']
                result_b=await performance.read_performance(session,11,connection_id=connection_b,credential_version=1)
                assert result_b['reason']=='unsupported_exchange' and result_b['result_eur'] is None
                key_b=await performance._key(session,11,connection_b,1)
                # Separate synthetic progress record proves the cache upsert
                # cannot overwrite the already verified Bitvavo epoch.
                await performance._save(session,11,key_b,{'complete':False,'reason':'history_unavailable'})
                after=await performance.read_performance(session,11,connection_id=1,credential_version=1)
                assert after==before
                foreign=await performance.read_performance(session,12,connection_id=1,credential_version=1)
                assert foreign['result_eur'] is None and foreign['account_binding'] is None
                portfolio=await read_multi_broker_portfolio(session,user_id=11)
                assert portfolio['combined']['status']=='incomplete'
                assert portfolio['combined']['account_count']==2
                assert portfolio['combined']['complete_account_count']==1
                assert portfolio['combined']['total_equity'] is None
                assert portfolio['accounts'][0]['equity_eur']==230
                assert portfolio['accounts'][1]['equity_eur'] is None
                with conn.cursor() as cur:
                    cur.execute('SELECT connection_id,state_json FROM broker_account_performance_cache WHERE user_id=11 ORDER BY connection_id')
                    rows=cur.fetchall()
                    assert len(rows)==2 and rows[0][0]==1 and rows[0][1]==state
        finally:await engine.dispose()
    asyncio.run(run())
    _account_cache.clear()
