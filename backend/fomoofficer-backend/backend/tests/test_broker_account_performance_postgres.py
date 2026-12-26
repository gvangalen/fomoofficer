"""Opt-in isolated PostgreSQL integration, never a production broker/account.

BROKER_PERFORMANCE_TEST_DATABASE_URL must name a local brokerpnl_test database.
Every test owns a random schema and drops only that schema.
"""
import asyncio
import importlib.util
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

import psycopg2

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.infrastructure.models import ExchangeKey
from backend.services import broker_account_performance_service as service

URL = os.getenv("BROKER_PERFORMANCE_TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not URL, reason="isolated broker performance PostgreSQL URL required")


def run(test):
    async def case():
        parsed = urlparse(URL)
        assert parsed.hostname in {"localhost", "127.0.0.1"} and parsed.path == "/brokerpnl_test"
        schema = "broker_pnl_" + uuid.uuid4().hex
        admin = create_async_engine(URL)
        async with admin.begin() as conn:
            await conn.execute(text(f'CREATE SCHEMA "{schema}"'))
        engine = create_async_engine(URL, connect_args={"server_settings":{"search_path":schema}}, pool_size=4)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        end = datetime.now(timezone.utc) - timedelta(seconds=120)
        start = end - timedelta(days=2)
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE TABLE users(id INTEGER PRIMARY KEY)"))
                await conn.execute(text("""CREATE TABLE exchange_keys(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),
                    exchange_name TEXT,api_key TEXT,api_secret TEXT,api_passphrase TEXT,is_active BOOLEAN,created_at TIMESTAMP)"""))
                # The identity migration also constrains these legacy tables. Keep
                # their real column shape in this isolated random-schema fixture.
                await conn.execute(text("""CREATE TABLE bot_configs(id INTEGER PRIMARY KEY,user_id INTEGER,
                    is_live BOOLEAN,is_active BOOLEAN)"""))
                await conn.execute(text("""CREATE TABLE bot_orders(id INTEGER PRIMARY KEY,user_id INTEGER,
                    execution_environment TEXT,exchange_name TEXT,bot_id INTEGER,decision_id INTEGER,
                    exchange_symbol TEXT,exchange_client_order_id UUID,market_id INTEGER,symbol TEXT,
                    side TEXT,estimated_qty NUMERIC,estimated_price_eur NUMERIC,exchange_order_id TEXT)"""))
                await conn.execute(text("""CREATE TABLE live_manual_order_preflights(id INTEGER PRIMARY KEY,
                    user_id INTEGER,bot_id INTEGER,decision_id INTEGER,idempotency_key TEXT,intent JSONB,
                    context_hash TEXT,exchange_key_hash TEXT,expires_at TIMESTAMPTZ,
                    consumed_at TIMESTAMPTZ,consumed_order_id INTEGER)"""))
                await conn.execute(text("""CREATE TABLE live_portfolio_cash_allocations(user_id INTEGER,
                    bot_id INTEGER,exchange_name TEXT,amount_eur NUMERIC,updated_at TIMESTAMPTZ DEFAULT NOW(),
                    PRIMARY KEY(user_id,bot_id))"""))
                for name in ["2026_12_11_live_portfolio_value_snapshots", "2026_12_25_broker_account_performance"]:
                    file = Path(__file__).parents[1]/"scripts"/"migrations"/(name+".py")
                    spec=importlib.util.spec_from_file_location(name,file);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
                    # asyncpg executes one statement per call.
                    for sql in module.SQL.split(';'):
                        if sql.strip():await conn.execute(text(sql))
                await conn.execute(text("INSERT INTO users VALUES(1),(2)"))
                await conn.execute(text("""INSERT INTO exchange_keys VALUES
                    (11,1,'bitvavo','local-test-key-1','local-test-secret',NULL,true,NOW()),
                    (22,2,'bitvavo','local-test-key-2','local-test-secret',NULL,true,NOW())"""))
            # The migration contains PL/pgSQL bodies; run it as a whole in the
            # same isolated schema rather than splitting on semicolons.
            migration_file = Path(__file__).parents[1]/"scripts"/"migrations"/"2026_12_26_broker_account_identity.py"
            spec = importlib.util.spec_from_file_location("broker_account_identity", migration_file)
            migration = importlib.util.module_from_spec(spec);spec.loader.exec_module(migration)
            with psycopg2.connect(URL.replace("postgresql+asyncpg://", "postgresql://", 1)) as identity_db:
                with identity_db.cursor() as cursor:
                    cursor.execute(f'SET search_path TO "{schema}"')
                    cursor.execute(migration.SQL)
            async with sessions() as db:
                key=await service._key(db,1)
                await db.execute(text("""INSERT INTO live_portfolio_value_snapshots
                    (user_id,connection_id,connection_fingerprint,bucket_ts,captured_at,source_as_of,balance_time_basis,
                    exchange_name,equity_eur,cash_total_eur,cash_free_eur,position_value_eur,asset_count)
                    VALUES (1,11,:fp,:at,:at,:at,'retrieval','bitvavo',1000,100,100,900,1)"""), {"fp":service.fingerprint(key),"at":start})
                await db.commit()
            await test(sessions, start, end)
        finally:
            await engine.dispose()
            async with admin.begin() as conn:await conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
            await admin.dispose()
    asyncio.run(case())


def setup_provider(monkeypatch, start, end, *, on_history=None, staking=None, fail=None):
    calls=[]
    async def valuation(db, owner, key):
        return {"connection_id":key.id,"connection_fingerprint":service.fingerprint(key),"exchange_name":"bitvavo",
                "observed_at":end,"as_of":end,"balance_time_basis":"retrieval","total_eur":100,"cash_eur":100,
                "positions":{"BTC":.05},"prices_eur":{"BTC":30000},"position_value_eur":1500}
    class Client:
        async def request(self,path,api,method,params):
            calls.append((path,api,method,params))
            assert api==['private'] and method=='GET'
            if path=='stakingBalance':return [] if staking is None else staking
            assert path=='account/history'
            if fail:raise RuntimeError('PRIVATE-PROVIDER-ERROR '+fail)
            if on_history:await on_history()
            response = {"currentPage":1,"totalPages":1,"items":[
                {"transactionId":"deposit","executedAt":(start+timedelta(hours=1)).isoformat(),"type":"deposit","receivedCurrency":"EUR","receivedAmount":"500","feesCurrency":"EUR","feesAmount":"0"},
                {"transactionId":"manual-fill","executedAt":(start+timedelta(hours=2)).isoformat(),"type":"buy","sentCurrency":"EUR","sentAmount":"500","receivedCurrency":"BTC","receivedAmount":"0.03","feesCurrency":"EUR","feesAmount":"12"},
                {"transactionId":"bot-fill","executedAt":(start+timedelta(hours=3)).isoformat(),"type":"sell","sentCurrency":"BTC","sentAmount":"0.01","receivedCurrency":"EUR","receivedAmount":"120","feesCurrency":"EUR","feesAmount":"8"},
                {"transactionId":"withdrawal","executedAt":(start+timedelta(hours=4)).isoformat(),"type":"withdrawal","sentCurrency":"EUR","sentAmount":"100","feesCurrency":"EUR","feesAmount":"0"}]}
            response["items"]=[row for row in response["items"] if params["fromDate"] <= int(service.timestamp(row["executedAt"]).timestamp()*1000) <= params["toDate"]]
            return response
        async def fetch_balance(self):return {"total":{"EUR":100,"BTC":.05}}
        async def close(self):calls.append(('close',))
    async def client(*args):return Client()
    monkeypatch.setattr(service,'_valuation_for_key',valuation)
    monkeypatch.setattr(service.ExchangeService,'get_client',client)
    return calls


def test_pg_sync_persists_frozen_result_readback_and_owner_isolation(monkeypatch):
    async def case(sessions,start,end):
        calls=setup_provider(monkeypatch,start,end)
        async with sessions() as db:
            result=await service.sync_performance(db,1)
            assert result['status']=='ready' and result['result_eur']==200 and result['coverage_complete']
            assert result['start_at']==start.isoformat() and result['end_at']==end.isoformat()
            assert result['deposits_eur']==500 and result['fees_by_currency']=={'EUR':20}
            assert len(result['account_binding'])==64
        async with sessions() as db:
            reread=await service.read_performance(db,1)
            assert reread==result
        async with sessions() as db:
            other=await service.read_performance(db,2)
            assert other['status']=='not_started' and other['result_eur'] is None
        assert all(len(call)<4 or call[2]=='GET' for call in calls)
    run(case)


def test_pg_same_row_rotation_during_rpc_cannot_publish_old_orm_epoch(monkeypatch):
    async def case(sessions,start,end):
        async def rotate():
            async with sessions() as other:
                await other.execute(text('SELECT pg_advisory_xact_lock(1,0)'))
                await other.execute(text("UPDATE exchange_keys SET is_active=false,revoked_at=NOW() WHERE id=11"))
                await other.execute(text("""INSERT INTO exchange_keys
                    (id,user_id,exchange_name,api_key,api_secret,api_passphrase,is_active,created_at,
                     broker_connection_id,credential_version,revoked_at)
                    VALUES (33,1,'bitvavo','replacement-key','replacement-secret',NULL,true,NOW(),11,2,NULL)"""))
                await other.commit()
            assert stale.api_key=='local-test-key-1'
        setup_provider(monkeypatch,start,end,on_history=rotate)
        async with sessions() as db:
            stale=(await db.execute(select(ExchangeKey).where(ExchangeKey.id==11))).scalar_one()
            assert stale.api_key=='local-test-key-1'
            result=await service.sync_performance(db,1)
            assert result['result_eur'] is None and result['reason']=='account_changed'
            # The callback verified the stale ORM object before rollback expired it.
        async with sessions() as db:
            assert (await db.execute(text('SELECT COUNT(*) FROM broker_account_performance_cache'))).scalar()==0
    run(case)


def test_pg_cached_complete_return_rechecks_epoch_under_lifecycle_lock(monkeypatch):
    async def case(sessions,start,end):
        setup_provider(monkeypatch,start,end)
        async with sessions() as db:assert (await service.sync_performance(db,1))['result_eur']==200
        original=service._load
        async def load(db,owner,key,**kwargs):
            value=await original(db,owner,key,**kwargs)
            async with sessions() as other:
                await other.execute(text('SELECT pg_advisory_xact_lock(1,0)'))
                await other.execute(text("UPDATE exchange_keys SET is_active=false,revoked_at=NOW() WHERE id=11"))
                await other.execute(text("""INSERT INTO exchange_keys
                    (id,user_id,exchange_name,api_key,api_secret,api_passphrase,is_active,created_at,
                     broker_connection_id,credential_version,revoked_at)
                    VALUES (33,1,'bitvavo','rotated','local-test-secret',NULL,true,NOW(),11,2,NULL)"""))
                await other.commit()
            return value
        monkeypatch.setattr(service,'_load',load)
        async with sessions() as db:
            result=await service.sync_performance(db,1)
            assert result['result_eur'] is None and result['reason']=='account_changed'
    run(case)


@pytest.mark.parametrize('staking',[[{'symbol':'BTC','amount':'1'}],{},[{'symbol':'BTC'}]])
def test_pg_fixed_staking_or_missing_staking_evidence_is_not_full_result(monkeypatch,staking):
    async def case(sessions,start,end):
        setup_provider(monkeypatch,start,end,staking=staking)
        async with sessions() as db:
            result=await service.sync_performance(db,1)
            assert result['result_eur'] is None and result['reason'] in {'staking_scope_unverified','history_invalid'}
    run(case)


def test_pg_provider_error_never_leaks_private_exception_or_partial_totals(monkeypatch):
    async def case(sessions,start,end):
        setup_provider(monkeypatch,start,end,fail='SENTINEL-SECRET')
        async with sessions() as db:
            result=await service.sync_performance(db,1)
            assert result['result_eur'] is None and result['deposits_eur'] is None
            assert 'SENTINEL' not in str(result) and result['reason']=='history_unavailable'
    run(case)


def test_pg_empty_opening_is_recorded_without_fabricated_zero_result(monkeypatch):
    async def case(sessions,start,end):
        setup_provider(monkeypatch,start,end)
        async with sessions() as db:
            await db.execute(text('DELETE FROM live_portfolio_value_snapshots WHERE user_id=1'));await db.commit()
            result=await service.sync_performance(db,1)
            assert result['result_eur'] is None and result['reason']=='opening_unavailable'
        async with sessions() as db:
            assert (await db.execute(text('SELECT COUNT(*) FROM live_portfolio_value_snapshots WHERE user_id=1'))).scalar()==1
    run(case)


def test_pg_multi_page_resume_is_durable_and_serializes_sync_without_blocking_orders(monkeypatch):
    async def case(sessions,start,end):
        setup_provider(monkeypatch,start,end)
        base_factory=service.ExchangeService.get_client
        calls=[]
        async def factory(*args):
            client=await base_factory(*args)
            original=client.request
            async def request(path,api,method,params):
                if path!='account/history':return await original(path,api,method,params)
                current=params['page'];calls.append(current)
                if current==1:
                    async with sessions() as other:
                        # Broker RPC does not hold the Live order/key lifecycle lock.
                        assert (await other.execute(text('SELECT pg_try_advisory_xact_lock(1,0)'))).scalar() is True
                        await other.rollback()
                        overlapping=await service.sync_performance(other,1)
                        assert overlapping['status']=='retry' and overlapping['reason']=='busy'
                count=100 if current<6 else 1
                return {'currentPage':current,'totalPages':6,'items':[
                    {'transactionId':f'event-{current}-{i}','executedAt':(start+timedelta(hours=1,seconds=i)).isoformat(),
                     'type':'buy','sentCurrency':'EUR','sentAmount':'1','receivedCurrency':'BTC','receivedAmount':'0.00001','feesAmount':'0','feesCurrency':'EUR'} for i in range(count)]}
            client.request=request
            return client
        monkeypatch.setattr(service.ExchangeService,'get_client',factory)
        async with sessions() as db:
            first=await service.sync_performance(db,1)
            assert first['status']=='syncing' and first['result_eur'] is None and first['transaction_count']==500
        async with sessions() as db:
            state=(await db.execute(text('SELECT state_json FROM broker_account_performance_cache WHERE user_id=1'))).scalar()
            assert state['page']==6 and len(state['seen'])==500
        async with sessions() as db:
            final=await service.sync_performance(db,1)
            assert final['status']=='ready' and final['result_eur']==600 and final['transaction_count']==501
        assert calls==list(range(1,7))
    run(case)


def test_pg_completed_stale_scan_returns_identical_dated_value_from_get_and_post(monkeypatch):
    async def case(sessions,start,end):
        old_end=end-timedelta(minutes=10)
        setup_provider(monkeypatch,start,old_end)
        async with sessions() as db:
            posted=await service.sync_performance(db,1)
            assert posted['status']=='stale' and posted['result_eur']==200 and not posted['sync_required']
        async with sessions() as db:
            assert await service.read_performance(db,1)==posted
    run(case)


def test_pg_http_uses_authenticated_owner_and_private_cache_headers(monkeypatch):
    async def case(sessions,start,end):
        import httpx
        from fastapi import FastAPI, HTTPException, Request
        from backend.api import bot_api
        setup_provider(monkeypatch,start,end)
        monkeypatch.setenv('APP_ENV','development')
        bot_api._portfolio_performance_limiter._local.history.clear()
        app=FastAPI()
        app.add_api_route('/api/portfolio/account-performance',bot_api.get_account_performance,methods=['GET'])
        app.add_api_route('/api/portfolio/account-performance/sync',bot_api.sync_account_performance,methods=['POST'])
        async def user(request: Request):
            owner=request.headers.get('x-local-test-owner')
            if owner not in {'1','2'}:raise HTTPException(401,'test authentication required')
            return {'id':int(owner)}
        async def db():
            async with sessions() as session:yield session
        app.dependency_overrides[bot_api.get_current_user]=user
        app.dependency_overrides[bot_api.get_db]=db
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://local.test') as client:
            assert (await client.get('/api/portfolio/account-performance')).status_code==401
            assert (await client.post('/api/portfolio/account-performance/sync')).status_code==401
            response=await client.post('/api/portfolio/account-performance/sync?user_id=2',headers={'x-local-test-owner':'1'})
            assert response.status_code==200 and response.json()['result_eur']==200
            assert response.headers['cache-control']=='private, no-store'
            other=await client.get('/api/portfolio/account-performance?user_id=1',headers={'x-local-test-owner':'2'})
            assert other.status_code==200 and other.json()['status']=='not_started'
            assert other.json()['result_eur'] is None and other.json()['account_binding'] is None
    run(case)


def test_pg_uncertain_opening_recovers_to_next_verified_baseline_and_discloses_new_period(monkeypatch):
    async def case(sessions,start,end):
        import json
        setup_provider(monkeypatch,start,end)
        async with sessions() as db:
            key=await service._key(db,1)
            later=start+timedelta(hours=5)
            await db.execute(text("""INSERT INTO live_portfolio_value_snapshots
                (user_id,connection_id,connection_fingerprint,bucket_ts,captured_at,source_as_of,balance_time_basis,
                exchange_name,equity_eur,cash_total_eur,cash_free_eur,position_value_eur,asset_count)
                VALUES(1,11,:fp,:at,:at,:at,'retrieval','bitvavo',1200,100,100,1100,1)"""),{'fp':service.fingerprint(key),'at':later})
            # The refused snapshot has a source reading two minutes older than capture.
            # Cursor must skip capture, not just the old event's +60-second instant.
            previous={'complete':True,'reason':'boundary_uncertain','end_at':end.isoformat(),
                      'completed_at':(datetime.now(timezone.utc)-timedelta(minutes=10)).isoformat(),
                      'opening_boundary_after':start.isoformat()}
            await db.execute(text("""INSERT INTO broker_account_performance_cache
                (user_id,connection_id,connection_fingerprint,state_json) VALUES(1,11,:fp,CAST(:state AS JSONB))"""),
                {'fp':service.fingerprint(key),'state':json.dumps(previous)})
            await db.commit()
            result=await service.sync_performance(db,1)
            assert result['status']=='ready' and result['start_at']==later.isoformat()
            assert result['opening_equity_eur']==1200 and result['result_eur']==400
    run(case)


def test_pg_real_ccxt_request_signing_reaches_history_and_staking(monkeypatch):
    """Use the locked SDK, replacing only HTTP and the settled balance feed."""
    import ccxt.async_support as ccxt
    from urllib.parse import urlparse, parse_qs

    async def case(sessions, start, end):
        setup_provider(monkeypatch, start, end)
        fixture_client = await service.ExchangeService.get_client()
        client = ccxt.bitvavo({"apiKey": "local-placeholder-key", "secret": "local-placeholder-secret"})
        requests = []

        async def http(url, method='GET', headers=None, body=None):
            route = urlparse(url)
            assert route.scheme == 'https' and route.netloc == 'api.bitvavo.com'
            assert method == 'GET' and body is None
            assert all(name in headers for name in ['BITVAVO-ACCESS-KEY', 'BITVAVO-ACCESS-SIGNATURE', 'BITVAVO-ACCESS-TIMESTAMP'])
            path = route.path.removeprefix('/v2/')
            params = {name: int(values[0]) for name, values in parse_qs(route.query).items()}
            requests.append(path)
            return await fixture_client.request(path, ['private'], method, params)

        async def factory(*args):
            return client

        monkeypatch.setattr(client, 'fetch', http)
        monkeypatch.setattr(client, 'fetch_balance', fixture_client.fetch_balance)
        monkeypatch.setattr(service.ExchangeService, 'get_client', factory)
        async with sessions() as db:
            result = await service.sync_performance(db, 1)
            assert result['status'] == 'ready' and result['result_eur'] == 200
            assert result['coverage_complete'] is True
        assert requests == ['account/history', 'stakingBalance']
    run(case)
