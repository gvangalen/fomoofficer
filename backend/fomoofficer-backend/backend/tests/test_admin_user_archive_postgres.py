"""Opt-in PostgreSQL lifecycle integration; requires an isolated disposable local DB."""
import asyncio
import os
import pathlib
import runpy
from datetime import datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from backend.infrastructure.models import (User, AuthRefreshSession, AuthPasswordResetToken,
    AuthEmailVerificationToken, SystemLog, AiUsageLog)
from backend.services.admin_user_service import AdminUserService
from backend.infrastructure.repositories.user_repository import UserRepository

r = pathlib.Path(__file__).resolve().parents[4]
raw_url = os.getenv("ADMIN_ARCHIVE_TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not raw_url, reason="isolated local PostgreSQL URL not provided")


def test_archive_postgres_lifecycle():
    url = make_url(raw_url)
    assert url.host in {"127.0.0.1", "localhost"}
    assert url.database.startswith("admin_archive_")
    asyncio.run(probe(url))


async def probe(url):
    engine=create_async_engine(url)
    try:
        async with engine.begin() as c:
            # Old User schema first, so the real additive migration is exercised twice.
            await c.run_sync(lambda conn: User.__table__.create(conn))
            await c.execute(text('ALTER TABLE users DROP COLUMN admin_archived_at, DROP COLUMN admin_archived_by'))
            sql=runpy.run_path(str(r/'backend/fomoofficer-backend/backend/scripts/migrations/2026_12_24_admin_user_archive.py'))['SQL']
            for _ in range(2):
                for stmt in sql.split(';'):
                    if stmt.strip(): await c.execute(text(stmt))
            for model in (AuthRefreshSession,AuthPasswordResetToken,AuthEmailVerificationToken,SystemLog,AiUsageLog):
                await c.run_sync(lambda conn,m=model:m.__table__.create(conn))
            for ddl in ['CREATE TABLE exchange_keys (user_id integer)', 'CREATE TABLE bot_configs (user_id integer, is_active boolean)', 'CREATE TABLE bot_orders (user_id integer,status text)', 'CREATE TABLE bot_decisions (user_id integer,status text)', 'CREATE TABLE finn_v2_executions (user_id integer,completed_at timestamp)', 'CREATE TABLE finn_product_events (user_id integer,created_at timestamptz,event_name text,surface text)']:
                await c.execute(text(ddl))
        S=async_sessionmaker(engine,expire_on_commit=False)
        async with S() as s:
            s.add_all([User(id=1,email='admin@local.test',password_hash='unused',role='admin',is_active=True),User(id=19,email='disposable@tradamind.example',password_hash='unused',role='user',is_active=False),User(id=20,email='regular@local.org',password_hash='unused',role='user',is_active=False)])
            await s.commit()
            until=datetime.utcnow()+timedelta(days=1)
            s.add_all([AuthRefreshSession(user_id=19,jti='local-jti',token_hash='local-refresh',expires_at=until),AuthPasswordResetToken(user_id=19,token_hash='local-reset',expires_at=until),AuthEmailVerificationToken(user_id=19,token_hash='local-verify',expires_at=until)])
            s.add(AiUsageLog(user_id=19,model='local',cost=0,purpose='archive_probe'))
            await s.commit()
            service=AdminUserService(s)
            assert (await service.get_users_page(account_view='test'))['total']==2
            assert (await service.get_users_page(account_view='regular'))['total']==1
            await service.set_archived(19,actor_id=1,confirm_email='disposable@tradamind.example',archived=True)
            assert (await service.get_users_page(account_view='all'))['total']==2
            archived=await service.get_users_page(account_view='archived')
            assert archived['total']==1 and archived['items'][0]['id']==19
            assert (await s.execute(text('SELECT count(*) FROM users'))).scalar()==3
            assert (await s.execute(text('SELECT count(*) FROM ai_usage_logs WHERE user_id=19'))).scalar()==1
            for table in ('auth_refresh_sessions','auth_password_reset_tokens','auth_email_verification_tokens'):
                assert (await s.execute(text('SELECT revoked_at IS NOT NULL FROM '+table))).scalar() is True
            # Simulate an already-authorized stale write committing after archive.
            await s.execute(text('INSERT INTO bot_configs VALUES (19,TRUE)'))
            await s.commit()
            for view in ('all','regular','test','archived'):
                page=await service.get_users_page(account_view=view)
                warning=next(item for item in page['items'] if item['id']==19)
                assert warning['archive_needs_attention'] is True
            legacy=await service.get_all_users_overview()
            assert any(item['id']==19 and item['archive_needs_attention'] for item in legacy)
            await s.execute(text('DELETE FROM bot_configs WHERE user_id=19'))
            await s.commit()
            await service.set_archived(19,actor_id=1,confirm_email='disposable@tradamind.example',archived=False)
            assert (await s.execute(text('SELECT is_active FROM users WHERE id=19'))).scalar() is False
            assert (await service.get_users_page(account_view='archived'))['total']==0
            assert (await s.execute(text("SELECT count(*) FROM system_logs WHERE user_id=1 AND metadata->>'target_user_id'='19'"))).scalar()==2
            await s.execute(text("INSERT INTO bot_orders VALUES (19,'sending')"))
            await s.commit()
            try: await service.set_archived(19,actor_id=1,confirm_email='disposable@tradamind.example',archived=True)
            except Exception as e: assert getattr(e,'status_code',0)==409
            else: raise AssertionError('open order archived')
            assert (await s.execute(text('SELECT admin_archived_at FROM users WHERE id=19'))).scalar() is None
            # Authoritative verification guard also handles a late-issued token.
            s.add(User(id=21,email='archived-pending@local.test',password_hash='unused',role='user',is_active=False,email_verified_at=None,admin_archived_at=datetime.utcnow()))
            s.add(User(id=22,email='normal-pending@local.test',password_hash='unused',role='user',is_active=False,email_verified_at=None))
            await s.commit()
            await s.execute(text('UPDATE users SET email_verified_at=NULL WHERE id IN (21,22)'))
            await s.commit()
            for uid in (21,22):
                s.add(AuthEmailVerificationToken(user_id=uid,token_hash='verify-'+str(uid),expires_at=until))
            await s.commit()
            repo=UserRepository(s)
            assert await repo.verify_email_token('verify-21','replacement',datetime.utcnow()) is False
            assert (await s.execute(text('SELECT is_active FROM users WHERE id=21'))).scalar() is False
            assert await repo.verify_email_token('verify-22','replacement',datetime.utcnow()) is True

    finally: await engine.dispose()
