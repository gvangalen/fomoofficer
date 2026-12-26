"""Opt-in real PostgreSQL schema/owner/immutable-epoch proofs on a local-only lab."""
import asyncio
import importlib.util
import os
from pathlib import Path
from uuid import uuid4
from urllib.parse import urlparse

import psycopg2
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from backend.domain.broker_account_identity import BrokerIdentityError
from backend.services.broker_account_resolver import resolve_broker_credential


def _isolated_lab_dsn(dsn: str) -> bool:
    parsed = urlparse(dsn)
    return parsed.hostname in ('127.0.0.1', 'localhost') and parsed.port in (55439, 55440)


@pytest.mark.parametrize(('dsn', 'allowed'), [
    ('postgresql://test@127.0.0.1:55439/lab', True),
    ('postgresql://test@localhost:55440/lab', True),
    ('postgresql://test@127.0.0.1:5432/lab', False),
    ('postgresql://test@remote.example:55440/lab', False),
])
def test_isolated_lab_dsn_boundary(dsn, allowed):
    assert _isolated_lab_dsn(dsn) is allowed


@pytest.fixture
def lab():
    dsn=os.getenv('MULTI_BROKER_TEST_PG_DSN')
    if not dsn:
        pytest.skip('explicit local multi-broker PostgreSQL lab required')
    if not _isolated_lab_dsn(dsn):
        pytest.fail('multi-broker test DSN must target isolated loopback:55439 or :55440 lab')
    schema='broker_test_'+uuid4().hex
    conn=psycopg2.connect(dsn); conn.autocommit=True
    with conn.cursor() as cur:
        cur.execute(f'CREATE SCHEMA {schema}')
        cur.execute(f'SET search_path TO {schema}')
        cur.execute('''
          CREATE TABLE users(id INTEGER PRIMARY KEY);
          INSERT INTO users VALUES (11),(12);
          CREATE TABLE exchange_keys(id SERIAL PRIMARY KEY,user_id INTEGER NOT NULL,
            exchange_name TEXT NOT NULL,api_key TEXT NOT NULL,api_secret TEXT NOT NULL,
            api_passphrase TEXT,is_active BOOLEAN DEFAULT TRUE);
          INSERT INTO exchange_keys(user_id,exchange_name,api_key,api_secret) VALUES
             (11,'bitvavo','synthetic-key-one','synthetic-secret-one'),
             (12,'bitvavo','synthetic-key-two','synthetic-secret-two');
          CREATE TABLE bot_configs(id INTEGER PRIMARY KEY,user_id INTEGER,is_live BOOLEAN,is_active BOOLEAN);
          INSERT INTO bot_configs VALUES (21,11,TRUE,TRUE),(22,11,FALSE,TRUE);
          CREATE TABLE bot_orders(id INTEGER PRIMARY KEY,user_id INTEGER,execution_environment TEXT,exchange_name TEXT,
            bot_id INTEGER,decision_id INTEGER,exchange_symbol TEXT,exchange_client_order_id UUID,
            market_id INTEGER,symbol TEXT,side TEXT,estimated_qty NUMERIC,estimated_price_eur NUMERIC,exchange_order_id TEXT);
          CREATE TABLE live_manual_order_preflights(id INTEGER PRIMARY KEY,user_id INTEGER,bot_id INTEGER,decision_id INTEGER,
            idempotency_key TEXT,intent JSONB,context_hash TEXT,exchange_key_hash TEXT,expires_at TIMESTAMPTZ,
            consumed_at TIMESTAMPTZ,consumed_order_id INTEGER);
          CREATE TABLE live_portfolio_cash_allocations(user_id INTEGER,bot_id INTEGER,exchange_name TEXT,
            amount_eur NUMERIC,updated_at TIMESTAMPTZ DEFAULT NOW(),PRIMARY KEY(user_id,bot_id));
          CREATE TABLE broker_account_performance_cache(user_id INTEGER PRIMARY KEY,connection_id INTEGER NOT NULL,
            connection_fingerprint TEXT NOT NULL,state_json JSONB NOT NULL,updated_at TIMESTAMPTZ DEFAULT NOW());
          CREATE TABLE live_portfolio_value_snapshots(user_id INTEGER,connection_id INTEGER,
            connection_fingerprint TEXT,bucket_ts TIMESTAMPTZ,captured_at TIMESTAMPTZ,source_as_of TIMESTAMPTZ,
            balance_time_basis TEXT,exchange_name TEXT,equity_eur NUMERIC,cash_total_eur NUMERIC,
            cash_free_eur NUMERIC,position_value_eur NUMERIC,asset_count INTEGER,
            UNIQUE(user_id,connection_fingerprint,bucket_ts));
          INSERT INTO live_portfolio_value_snapshots(connection_id,equity_eur) VALUES(1,123.45);
        ''')
    spec=importlib.util.spec_from_file_location('broker_identity_migration',
        Path(__file__).parents[1]/'scripts/migrations/2026_12_26_broker_account_identity.py')
    migration=importlib.util.module_from_spec(spec);spec.loader.exec_module(migration)
    try:
        with conn.cursor() as cur:cur.execute(migration.SQL)
        yield conn,schema,dsn,migration.SQL
    finally:
        with conn.cursor() as cur:cur.execute(f'DROP SCHEMA {schema} CASCADE')
        conn.close()


def test_repeatable_migration_keeps_history_and_pauses_only_unproved_live(lab):
    conn,_,_,sql=lab
    with conn.cursor() as cur:
        cur.execute(sql)
        cur.execute('SELECT id,is_active,broker_connection_id FROM bot_configs ORDER BY id')
        assert cur.fetchall()==[(21,False,None),(22,True,None)]
        cur.execute('SELECT connection_id,equity_eur FROM live_portfolio_value_snapshots')
        assert [(a,float(b)) for a,b in cur.fetchall()]==[(1,123.45)]
        cur.execute("INSERT INTO broker_accounts(user_id,broker_name,region,display_label) VALUES(11,'bybit','eu','Bybit EU') RETURNING id")
        assert cur.fetchone()[0]>2


def test_database_rejects_foreign_owner_bot_and_partial_binding(lab):
    conn,*_=lab
    with conn.cursor() as cur:
        for query in [
          'UPDATE bot_configs SET is_active=TRUE WHERE id=21',
          'UPDATE bot_configs SET broker_connection_id=2,broker_credential_version=1 WHERE id=21',
          'UPDATE bot_configs SET broker_connection_id=1 WHERE id=21',
          'UPDATE bot_configs SET broker_connection_id=1,broker_credential_version=1 WHERE id=22',
          "INSERT INTO bot_orders(id,user_id,execution_environment,exchange_name,broker_connection_id,broker_credential_version,broker_credential_id,broker_region) VALUES(1,11,'live','bitvavo',1,NULL,1,'eu')",
          "INSERT INTO bot_orders(id,user_id,execution_environment,exchange_name,broker_connection_id,broker_credential_version,broker_credential_id,broker_region) VALUES(1,11,NULL,'bitvavo',1,1,1,'eu')",
          "INSERT INTO bot_orders(id,user_id,execution_environment,exchange_name,broker_connection_id,broker_credential_version,broker_credential_id,broker_region) VALUES(1,12,'live','bitvavo',1,1,1,'eu')",
          "INSERT INTO bot_orders(id,user_id,execution_environment,exchange_name,broker_connection_id,broker_credential_version,broker_credential_id,broker_region) VALUES(1,11,'live','bybit',1,1,1,'eu')",
        ]:
            with pytest.raises(psycopg2.IntegrityError):cur.execute(query)
        cur.execute('UPDATE bot_configs SET broker_connection_id=1,broker_credential_version=1 WHERE id=21')
        cur.execute("INSERT INTO bot_orders(id,user_id,execution_environment,exchange_name,broker_connection_id,broker_credential_version,broker_credential_id,broker_region) VALUES(1,11,'live','bitvavo',1,1,1,'eu')")


def test_credential_generation_is_immutable_and_unique(lab):
    conn,*_=lab
    with conn.cursor() as cur:
        with pytest.raises(psycopg2.Error,match='broker_credential_generation_immutable'):
            cur.execute("UPDATE exchange_keys SET api_key='replacement' WHERE id=1")
        with pytest.raises(psycopg2.IntegrityError):
            cur.execute("INSERT INTO broker_accounts(user_id,broker_name,region,display_label,status) VALUES(11,'bitvavo','eu','Duplicate','active')")
        with pytest.raises(psycopg2.IntegrityError):
            cur.execute("INSERT INTO exchange_keys(user_id,exchange_name,api_key,api_secret,broker_connection_id,credential_version) VALUES(11,'bitvavo','k','s',1,1)")
        with pytest.raises(psycopg2.IntegrityError):
            cur.execute('UPDATE exchange_keys SET revoked_at=NOW() WHERE id=1')
        cur.execute('UPDATE exchange_keys SET is_active=FALSE,revoked_at=NOW() WHERE id=1')
        with pytest.raises(psycopg2.Error,match='broker_credential_revocation_immutable'):
            cur.execute('UPDATE exchange_keys SET is_active=TRUE,revoked_at=NULL WHERE id=1')
        with pytest.raises(psycopg2.Error,match='broker_credential_revocation_immutable'):
            cur.execute('UPDATE exchange_keys SET revoked_at=NULL WHERE id=1')
        cur.execute("INSERT INTO exchange_keys(user_id,exchange_name,api_key,api_secret,broker_connection_id,credential_version) VALUES(11,'bitvavo','k','s',1,2)")
        cur.execute('SELECT api_key FROM exchange_keys WHERE id=1')
        assert cur.fetchone()[0]=='synthetic-key-one'


def test_resolver_real_database_has_owner_epoch_and_disabled_account_isolation(lab):
    conn,schema,dsn,_=lab
    async def run():
        engine=create_async_engine(dsn.replace('postgresql://','postgresql+asyncpg://'),
            connect_args={'server_settings':{'search_path':schema}})
        try:
            async with async_sessionmaker(engine)() as session:
                credential=await resolve_broker_credential(session,user_id=11,connection_id=1,credential_version=1)
                assert credential.identity.broker_name=='bitvavo'
                for args in [dict(user_id=12,connection_id=1,credential_version=1),
                             dict(user_id=11,connection_id=1,credential_version=2),
                             dict(user_id=11,connection_id=1,credential_version=1,credential_id=2)]:
                    with pytest.raises(BrokerIdentityError):await resolve_broker_credential(session,**args)
                with conn.cursor() as cur:cur.execute("UPDATE broker_accounts SET status='disabled' WHERE id=1")
                with pytest.raises(BrokerIdentityError):
                    await resolve_broker_credential(session,user_id=11,connection_id=1,credential_version=1)
        finally:await engine.dispose()
    asyncio.run(run())


def test_persisted_live_order_and_preflight_binding_cannot_be_retargeted_or_reused(lab):
    conn,*_=lab
    with conn.cursor() as cur:
        cur.execute("""INSERT INTO bot_orders(id,user_id,execution_environment,exchange_name,
            broker_connection_id,broker_credential_version,broker_credential_id,broker_region)
            VALUES(1,11,'live','bitvavo',1,1,1,'eu')""")
        with pytest.raises(psycopg2.Error,match='live_order_broker_binding_immutable'):
            cur.execute('UPDATE bot_orders SET broker_connection_id=2 WHERE id=1')
        cur.execute("UPDATE bot_orders SET exchange_order_id='synthetic-a' WHERE id=1")
        with pytest.raises(psycopg2.Error,match='live_order_exchange_identity_immutable'):
            cur.execute("UPDATE bot_orders SET exchange_order_id='synthetic-b' WHERE id=1")
        cur.execute("UPDATE bot_orders SET exchange_order_id='synthetic-a' WHERE id=1")
        cur.execute("""INSERT INTO live_manual_order_preflights(id,user_id,broker_connection_id,
            broker_credential_version,broker_credential_id,broker_region,intent,exchange_key_hash)
            VALUES(1,11,1,1,1,'eu','{}'::JSONB,'synthetic-hash')""")
        with pytest.raises(psycopg2.Error,match='live_preflight_broker_binding_immutable'):
            cur.execute("UPDATE live_manual_order_preflights SET broker_region='global' WHERE id=1")
        cur.execute('UPDATE live_manual_order_preflights SET consumed_at=NOW(),consumed_order_id=1 WHERE id=1')
        with pytest.raises(psycopg2.Error,match='live_preflight_consumption_immutable'):
            cur.execute('UPDATE live_manual_order_preflights SET consumed_at=NULL,consumed_order_id=NULL WHERE id=1')
