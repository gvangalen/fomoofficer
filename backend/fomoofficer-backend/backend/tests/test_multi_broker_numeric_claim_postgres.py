"""Exact decimal insertion and one-time account-bound consume on real local PG."""
import asyncio,json
from decimal import Decimal
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.tests.test_broker_account_identity_postgres import lab


def test_decimal_payload_persists_exactly_and_can_consume_original_account_claim(lab):
 conn,schema,dsn,_=lab
 with conn.cursor() as cur:
  cur.execute('''ALTER TABLE live_manual_order_preflights ALTER COLUMN id TYPE UUID USING id::text::uuid;
   CREATE SEQUENCE local_order_ids;
   ALTER TABLE bot_orders ALTER COLUMN id SET DEFAULT nextval('local_order_ids');
   ALTER TABLE bot_orders ADD COLUMN order_type TEXT,ADD COLUMN quote_amount_eur NUMERIC,
    ADD COLUMN executed_qty NUMERIC,ADD COLUMN executed_price_eur NUMERIC,ADD COLUMN status TEXT,
    ADD COLUMN idempotency_key TEXT,ADD COLUMN created_at TIMESTAMPTZ,ADD COLUMN updated_at TIMESTAMPTZ;
   CREATE UNIQUE INDEX local_order_owner_key ON bot_orders(user_id,idempotency_key) WHERE idempotency_key IS NOT NULL;''')
 async def run():
  engine=create_async_engine(dsn.replace('postgresql://','postgresql+asyncpg://'),connect_args={'server_settings':{'search_path':schema}})
  try:
   async with async_sessionmaker(engine,expire_on_commit=False)() as session:
    repo=BotRepository(session);record=str(uuid4());binding={'broker_connection_id':1,'broker_credential_version':1,'broker_credential_id':1,'broker_region':'eu'}
    intent={**binding,'exchange':'bitvavo','market_id':44,'base':'BTC','exchange_pair':'BTC/EUR','side':'buy','quantity':'.1','price_eur':'100'}
    await session.execute(text('UPDATE bot_configs SET broker_connection_id=1,broker_credential_version=1 WHERE id=21'))
    await session.execute(text('ALTER TABLE bot_configs ADD COLUMN market_id INTEGER'))
    await session.execute(text('UPDATE bot_configs SET market_id=44 WHERE id=21'))
    await session.execute(text('''INSERT INTO live_manual_order_preflights(id,user_id,bot_id,decision_id,idempotency_key,
     intent,context_hash,exchange_key_hash,expires_at,broker_connection_id,broker_credential_version,broker_credential_id,broker_region)
     VALUES(CAST(:id AS UUID),11,21,31,'decimal-owner-key',CAST(:intent AS JSONB),'context','key',NOW()+INTERVAL '5 minutes',1,1,1,'eu')'''),{'id':record,'intent':json.dumps(intent)})
    order_id,new=await repo.create_manual_order(11,21,'BTC','buy',.1,100.0,idempotency_key='decimal-owner-key',quote_amount_eur=10.,
     status='sending',is_live=True,exchange_name='bitvavo',exchange_symbol='BTC/EUR',decision_id=31,exchange_client_order_id=record,broker_binding=binding)
    assert new
    stored=(await session.execute(text('SELECT estimated_qty,estimated_price_eur,quote_amount_eur FROM bot_orders WHERE id=:id'),{'id':order_id})).one()
    assert tuple(stored)==(Decimal('.1'),Decimal('100'),Decimal('10'))
    fields=dict(record_id=record,user_id=11,bot_id=21,order_id=order_id,decision_id=31,idempotency_key='decimal-owner-key',context_hash='context',exchange_key_hash='key',expected_intent=intent)
    assert await repo.claim_exact_live_manual_order_preflight(**fields) is True
    assert await repo.claim_exact_live_manual_order_preflight(**fields) is False
    await session.rollback()
  finally:await engine.dispose()
 asyncio.run(run())
