"""Destructive tests ONLY in a new disposable local admin_delete_* database."""
import asyncio
import os
import uuid
from datetime import datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from backend.infrastructure.database import Base
from backend.infrastructure.models import (User, AuthRefreshSession, AuthPasswordResetToken,
    AuthEmailVerificationToken, SystemLog, AiUsageLog, ChatSession, ChatMessage)
from backend.services.admin_user_delete_service import AdminUserDeleteService

RAW_URL = os.getenv('ADMIN_DELETE_TEST_DATABASE_URL', '')
pytestmark = pytest.mark.skipif(not RAW_URL, reason='explicit disposable local PostgreSQL URL required')

DDL = [
    'CREATE TABLE setups (id integer PRIMARY KEY,user_id integer REFERENCES users ON DELETE CASCADE)',
    'CREATE TABLE strategies (id integer PRIMARY KEY,user_id integer REFERENCES users,setup_id integer REFERENCES setups ON DELETE SET NULL)',
    "CREATE TABLE bot_configs (id integer PRIMARY KEY,user_id integer REFERENCES users,strategy_id integer REFERENCES strategies,is_active boolean DEFAULT FALSE,is_live boolean DEFAULT FALSE,mode text DEFAULT 'paper')",
    "CREATE TABLE bot_orders (id integer PRIMARY KEY,user_id integer REFERENCES users,bot_id integer REFERENCES bot_configs ON DELETE CASCADE,status text DEFAULT 'filled',execution_environment text DEFAULT 'paper')",
    "CREATE TABLE bot_decisions (id integer PRIMARY KEY,user_id integer REFERENCES users,bot_id integer REFERENCES bot_configs ON DELETE CASCADE,status text DEFAULT 'executed')",
    'CREATE TABLE bot_ledger (id integer PRIMARY KEY,user_id integer REFERENCES users,bot_id integer REFERENCES bot_configs ON DELETE CASCADE)',
    'CREATE TABLE bot_portfolio_snapshots (id integer PRIMARY KEY,user_id integer REFERENCES users,bot_id integer REFERENCES bot_configs)',
    'CREATE TABLE portfolio_balance_snapshots (id integer PRIMARY KEY,user_id integer REFERENCES users)',
    'CREATE TABLE bot_paper_assessments (id integer PRIMARY KEY,user_id integer,bot_id integer REFERENCES bot_configs ON DELETE CASCADE)',
    'CREATE TABLE paper_cash_transfers (id integer PRIMARY KEY,user_id integer)',
    'CREATE TABLE exchange_keys (id integer PRIMARY KEY,user_id integer REFERENCES users ON DELETE CASCADE)',
    'CREATE TABLE live_manual_order_preflights (id integer PRIMARY KEY,user_id integer REFERENCES users ON DELETE CASCADE)',
    'CREATE TABLE finn_v2_conversations (id text PRIMARY KEY,user_id integer REFERENCES users ON DELETE CASCADE)',
    'CREATE TABLE finn_v2_runs (id text PRIMARY KEY,user_id integer REFERENCES users ON DELETE CASCADE,conversation_id text REFERENCES finn_v2_conversations ON DELETE CASCADE,completed_at timestamp DEFAULT NOW(),UNIQUE(user_id,id))',
    "CREATE TABLE finn_v2_run_dispatches (id text PRIMARY KEY,run_id text REFERENCES finn_v2_runs ON DELETE CASCADE,status text DEFAULT 'completed',completed_at timestamptz DEFAULT NOW(),lease_expires_at timestamptz)",
    'CREATE TABLE finn_answer_feedback (id text PRIMARY KEY,user_id integer REFERENCES users ON DELETE CASCADE,run_id text,FOREIGN KEY(user_id,run_id) REFERENCES finn_v2_runs(user_id,id) ON DELETE CASCADE)',
]


async def run_case(case):
    url = make_url(RAW_URL)
    assert url.host in {'127.0.0.1', 'localhost'} and url.database.startswith('admin_delete_')
    engine = create_async_engine(url)
    try:
        async with engine.begin() as conn:
            # This URL is an explicit test-only empty database; no ordinary DB is accepted.
            await conn.execute(text('DROP SCHEMA public CASCADE'))
            await conn.execute(text('CREATE SCHEMA public'))
            models = [User, AuthRefreshSession, AuthPasswordResetToken, AuthEmailVerificationToken,
                      SystemLog, AiUsageLog, ChatSession, ChatMessage]
            await conn.run_sync(lambda c: Base.metadata.create_all(c, tables=[m.__table__ for m in models]))
            for sql in DDL:
                await conn.execute(text(sql))
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with sessions() as session:
            session.add_all([
                User(id=1,email='admin@local.org',password_hash='unused',role='admin',is_active=True),
                User(id=2,email='real@local.org',password_hash='unused',role='user',is_active=True),
                User(id=19,email='once-used@tradamind.example',password_hash='unused',role='user',is_active=False),
            ])
            await session.commit()
            await case(session, sessions)
    finally:
        await engine.dispose()


async def delete(session, cls=AdminUserDeleteService):
    return await cls(session).delete(19, actor_id=1, confirm_email='once-used@tradamind.example')


async def used_data(session):
    for sql in [
        'INSERT INTO setups VALUES (10,19)', 'INSERT INTO strategies VALUES (20,19,10)',
        'INSERT INTO bot_configs(id,user_id,strategy_id) VALUES (30,19,20)',
        'INSERT INTO bot_orders(id,user_id,bot_id) VALUES (40,19,30)',
        'INSERT INTO bot_decisions(id,user_id,bot_id) VALUES (50,19,30)',
        'INSERT INTO bot_ledger VALUES (60,19,30)',
        'INSERT INTO bot_portfolio_snapshots VALUES (70,19,30)',
        'INSERT INTO portfolio_balance_snapshots VALUES (80,19)',
        'INSERT INTO bot_paper_assessments VALUES (90,19,30)',
        "INSERT INTO finn_v2_conversations VALUES ('conversation',19)",
        "INSERT INTO finn_v2_runs(id,user_id,conversation_id) VALUES ('run',19,'conversation')",
        "INSERT INTO finn_v2_run_dispatches(id,run_id) VALUES ('dispatch','run')",
        "INSERT INTO finn_answer_feedback VALUES ('feedback',19,'run')",
    ]:
        await session.execute(text(sql))
    session.add(ChatSession(id='chat',user_id=19,title='Disposable chat'))
    session.add(AiUsageLog(user_id=19,model='local',cost=1,user_email_snapshot='once-used@tradamind.example'))
    await session.commit()
    session.add(ChatMessage(session_id='chat',role='user',content='Disposable test message'))
    session.add(AuthRefreshSession(user_id=19,jti='local-jti',token_hash='local-refresh',expires_at=datetime(2099,1,1)))
    await session.commit()


@pytest.mark.parametrize('dispatch_status', ['completed', 'terminal_failure'])
def test_used_chat_and_paper_account_is_really_deleted(dispatch_status):
    async def case(s, sessions):
        await used_data(s)
        await s.execute(text('UPDATE finn_v2_run_dispatches SET status=:status'), {'status':dispatch_status})
        await s.commit()
        result = await delete(s)
        assert result == {'id':19,'deleted':True}
        for table in ('users','chat_sessions','auth_refresh_sessions','setups','strategies','bot_configs',
                      'bot_orders','bot_decisions','bot_ledger','bot_portfolio_snapshots',
                      'portfolio_balance_snapshots','bot_paper_assessments','finn_v2_conversations',
                      'finn_v2_runs','finn_answer_feedback'):
            if table == 'users':
                assert (await s.execute(text('SELECT count(*) FROM users'))).scalar() == 2
            else:
                assert (await s.execute(text(f'SELECT count(*) FROM {table}'))).scalar() == 0
        assert (await s.execute(text('SELECT count(*) FROM chat_messages'))).scalar() == 0
        cost = (await s.execute(text('SELECT user_id,user_email_snapshot,cost FROM ai_usage_logs'))).one()
        assert cost[0] is None and cost[1] is None and float(cost[2]) == 1
        event = (await s.execute(text('SELECT user_id,metadata FROM system_logs'))).one()
        assert event[0] == 1 and event[1]['target_user_id'] == 19
    asyncio.run(run_case(case))


@pytest.mark.parametrize('setup,expected', [
    ('INSERT INTO exchange_keys VALUES (1,19)', 'ACCOUNT_HAS_LIVE_DATA'),
    ('INSERT INTO live_manual_order_preflights VALUES (1,19)', 'ACCOUNT_HAS_LIVE_DATA'),
    ('INSERT INTO paper_cash_transfers VALUES (1,19)', 'ACCOUNT_DEPENDENCIES'),
    ('INSERT INTO bot_paper_assessments VALUES (1,19,NULL)', 'ACCOUNT_DEPENDENCIES'),
    ("UPDATE bot_configs SET is_live=TRUE", 'ACCOUNT_HAS_ACTIVE_WORK'),
    ("UPDATE bot_orders SET execution_environment='live'", 'ACCOUNT_HAS_LIVE_DATA'),
    ("UPDATE bot_orders SET status='sending'", 'ACCOUNT_HAS_ACTIVE_WORK'),
    ("UPDATE finn_v2_runs SET completed_at=NULL", 'ACCOUNT_HAS_ACTIVE_WORK'),
    ("UPDATE finn_v2_run_dispatches SET status='claimed'", 'ACCOUNT_HAS_ACTIVE_WORK'),
    ("UPDATE finn_v2_run_dispatches SET completed_at=NULL", 'ACCOUNT_HAS_ACTIVE_WORK'),
    ("UPDATE finn_v2_run_dispatches SET lease_expires_at=NOW()", 'ACCOUNT_HAS_ACTIVE_WORK'),
    ("INSERT INTO finn_v2_runs(id,user_id,conversation_id) VALUES ('foreign',2,'conversation')", 'ACCOUNT_CROSS_OWNER_REFERENCE'),
])
def test_unsafe_targets_are_transactionally_refused(setup, expected):
    async def case(s, sessions):
        await used_data(s)
        await s.execute(text(setup)); await s.commit()
        with pytest.raises(HTTPException) as error:
            await delete(s)
        assert error.value.detail['code'] == expected
        assert (await s.execute(text('SELECT count(*) FROM users WHERE id=19'))).scalar() == 1
        assert (await s.execute(text('SELECT count(*) FROM chat_messages'))).scalar() == 1
        assert (await s.execute(text('SELECT count(*) FROM system_logs'))).scalar() == 0
    asyncio.run(run_case(case))


@pytest.mark.parametrize('ddl', [
    'CREATE TABLE unknown_leaf (id integer PRIMARY KEY, user_id integer REFERENCES users ON DELETE CASCADE, conversation_id text REFERENCES finn_v2_conversations ON DELETE SET NULL)',
    'CREATE TABLE unknown_leaf (id integer PRIMARY KEY, user_id integer REFERENCES users ON DELETE CASCADE, conversation_id text REFERENCES finn_v2_conversations ON DELETE CASCADE)',
])
def test_foreign_owner_refs_including_set_null_are_never_modified(ddl):
    async def case(s, sessions):
        await used_data(s)
        await s.execute(text(ddl)); await s.execute(text("INSERT INTO unknown_leaf VALUES (1,2,'conversation')")); await s.commit()
        with pytest.raises(HTTPException) as error:
            await delete(s)
        assert error.value.detail['code'] == 'ACCOUNT_CROSS_OWNER_REFERENCE'
        assert (await s.execute(text('SELECT conversation_id FROM unknown_leaf'))).scalar() == 'conversation'
    asyncio.run(run_case(case))


def test_rls_child_is_rejected_before_hidden_foreign_owner_rows_can_cascade():
    async def case(s, sessions):
        await used_data(s)
        await s.execute(text('CREATE TABLE hidden_child (id integer PRIMARY KEY, user_id integer REFERENCES users ON DELETE CASCADE, conversation_id text REFERENCES finn_v2_conversations ON DELETE CASCADE)'))
        await s.execute(text("INSERT INTO hidden_child VALUES (1,2,'conversation')"))
        await s.execute(text('ALTER TABLE hidden_child ENABLE ROW LEVEL SECURITY'))
        await s.execute(text('ALTER TABLE hidden_child FORCE ROW LEVEL SECURITY'))
        await s.execute(text('CREATE POLICY invisible ON hidden_child USING (FALSE)'))
        await s.commit()
        with pytest.raises(HTTPException) as error:
            await delete(s)
        assert error.value.detail['code'] == 'ACCOUNT_DEPENDENCIES'
        await s.execute(text('ALTER TABLE hidden_child DISABLE ROW LEVEL SECURITY'))
        assert (await s.execute(text('SELECT count(*) FROM hidden_child'))).scalar() == 1
    asyncio.run(run_case(case))


@pytest.mark.parametrize('kind', ['rule','statement_trigger','empty_update_trigger','audit_insert_trigger','cost_cascade','cost_child','mixed_actions'])
def test_unproven_database_side_effects_and_cost_shapes_are_refused(kind):
    async def case(s, sessions):
        await used_data(s)
        if kind == 'rule':
            await s.execute(text('CREATE RULE dangerous_delete AS ON DELETE TO users DO ALSO UPDATE users SET is_active=FALSE WHERE id=2'))
        elif kind == 'statement_trigger':
            # Empty cascading child: statement-level triggers still must not fire.
            await s.execute(text("CREATE FUNCTION dangerous() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN UPDATE users SET is_active=FALSE WHERE id=2; RETURN NULL; END $$"))
            await s.execute(text('CREATE TRIGGER unexpected AFTER DELETE ON auth_password_reset_tokens FOR EACH STATEMENT EXECUTE FUNCTION dangerous()'))
        elif kind == 'empty_update_trigger':
            await s.execute(text('CREATE TABLE empty_child (user_id integer REFERENCES users ON DELETE SET NULL)'))
            await s.execute(text("CREATE FUNCTION dangerous() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN UPDATE users SET is_active=FALSE WHERE id=2; RETURN NULL; END $$"))
            await s.execute(text('CREATE TRIGGER unexpected AFTER UPDATE ON empty_child FOR EACH STATEMENT EXECUTE FUNCTION dangerous()'))
        elif kind == 'audit_insert_trigger':
            await s.execute(text("CREATE FUNCTION dangerous() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN UPDATE users SET is_active=FALSE WHERE id=2; RETURN NEW; END $$"))
            await s.execute(text('CREATE TRIGGER unexpected AFTER INSERT ON system_logs FOR EACH ROW EXECUTE FUNCTION dangerous()'))
        elif kind == 'cost_cascade':
            await s.execute(text('ALTER TABLE ai_usage_logs DROP CONSTRAINT ai_usage_logs_user_id_fkey'))
            await s.execute(text('ALTER TABLE ai_usage_logs ADD FOREIGN KEY(user_id) REFERENCES users ON DELETE CASCADE'))
        elif kind == 'cost_child':
            await s.execute(text('CREATE TABLE cost_child (user_id integer REFERENCES users ON DELETE CASCADE,cost_id integer REFERENCES ai_usage_logs ON DELETE CASCADE)'))
            await s.execute(text('INSERT INTO cost_child SELECT 19,id FROM ai_usage_logs'))
        else:
            await s.execute(text('CREATE TABLE mixed (user_id integer REFERENCES users ON DELETE CASCADE, FOREIGN KEY(user_id) REFERENCES users ON DELETE SET NULL)'))
            await s.execute(text('INSERT INTO mixed VALUES (19)'))
        await s.commit()
        with pytest.raises(HTTPException) as error:
            await delete(s)
        assert error.value.detail['code'] == 'ACCOUNT_DEPENDENCIES'
        assert (await s.execute(text('SELECT is_active FROM users WHERE id=2'))).scalar() is True
        assert (await s.execute(text('SELECT count(*) FROM users WHERE id=19'))).scalar() == 1
        assert (await s.execute(text('SELECT user_id FROM ai_usage_logs'))).scalar() == 19
    asyncio.run(run_case(case))


def test_late_foreign_reference_waits_then_fails_after_parent_is_deleted():
    async def case(s, sessions):
        await used_data(s)
        checked, release = asyncio.Event(), asyncio.Event()
        class PausedDelete(AdminUserDeleteService):
            async def _coverage(self, *args):
                await super()._coverage(*args)
                checked.set()
                await release.wait()
        deletion = asyncio.create_task(delete(s, PausedDelete))
        await asyncio.wait_for(checked.wait(), timeout=5)
        async def late_insert():
            async with sessions() as other:
                try:
                    await other.execute(text("INSERT INTO finn_v2_runs(id,user_id,conversation_id) VALUES ('late',2,'conversation')"))
                    await other.commit()
                except DBAPIError:
                    await other.rollback()
                    return 'refused'
                return 'unsafe_insert'
        late = asyncio.create_task(late_insert())
        await asyncio.sleep(.1)
        assert not late.done()
        release.set()
        await asyncio.wait_for(deletion, timeout=5)
        assert await asyncio.wait_for(late, timeout=5) == 'refused'
        assert (await s.execute(text('SELECT count(*) FROM users WHERE id=2'))).scalar() == 1
    asyncio.run(run_case(case))
