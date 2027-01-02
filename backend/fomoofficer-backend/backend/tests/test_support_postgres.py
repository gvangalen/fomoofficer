"""Synthetic messages + disposable PostgreSQL only. No account or real delivery."""
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import runpy
import os
import threading
from uuid import uuid4

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.scripts.setup_support_mailbox import select_owner
from backend.api import admin_support_api as api
from backend.services import support_inbox as support, support_mail as mail
from backend.utils.auth_utils import get_current_user


@pytest.fixture
def endpoint():
    path = os.getenv('SUPPORT_TEST_PG_SOCKET')
    if not path:
        pytest.skip('Use a dedicated support test cluster on a private UNIX socket')
    folder = Path(path)
    if (not str(folder).startswith('/private/tmp/support-lab-') or folder.resolve() != folder
            or len(folder.parts) != 4 or folder.stat().st_uid != os.getuid()
            or folder.stat().st_mode & 0o077 or not (folder / '.s.PGSQL.58534').is_socket()):
        raise RuntimeError('unsafe laboratory')
    return path


async def run_flow(endpoint, monkeypatch):
    engine = create_async_engine('postgresql+asyncpg://support_lab@/support_test',
                                 connect_args={'host': endpoint, 'port': 58534}, hide_parameters=True)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    actor = dict(id=19, role='admin', sid='fake')
    migration = next((Path(__file__).parents[1] / 'scripts/migrations').glob('*_support_inbox.py'))
    sql = runpy.run_path(str(migration))['SQL']
    try:
        async with engine.begin() as conn:
            assert await conn.scalar(text('SELECT current_database()')) == 'support_test'
            native = await conn.get_raw_connection()
            await native.driver_connection.execute("""
                SET LOCAL TIME ZONE 'UTC';
                CREATE TABLE users(id int PRIMARY KEY, role text, is_active boolean, email_verified_at timestamp,
                    deletion_requested_at timestamp, email_verification_blocked_at timestamp, last_login_at timestamp);
                CREATE TABLE auth_refresh_sessions(user_id int,jti text,created_at timestamp,expires_at timestamp,
                    rotated_at timestamp,revoked_at timestamp,replaced_by_jti text);
                INSERT INTO users VALUES (19,'admin',true,now(),null,null,now()),(26,'admin',true,now(),null,null,now());
                INSERT INTO auth_refresh_sessions VALUES (19,'fake',now(),now()+interval '1 hour',null,null,null);
            """)
            await native.driver_connection.execute("ALTER TABLE users ADD COLUMN email text; UPDATE users SET email='owner@example.invalid' WHERE id=19")
            assert await conn.run_sync(lambda sync: select_owner(sync, 'OWNER@example.invalid')) == 19
            await native.driver_connection.execute(sql)
            await native.driver_connection.execute(sql)
        app = FastAPI()
        app.include_router(api.router)
        async def auth(request: Request):
            request.state.admin_session_id = actor['sid']
            return dict(id=actor['id'], role=actor['role'])

        async def db():
            async with Session() as session:
                yield session

        app.dependency_overrides[get_current_user] = auth
        app.dependency_overrides[api.get_db] = db
        monkeypatch.setenv('APP_ENV', 'test')
        monkeypatch.setenv('SUPPORT_OWNER_USER_ID', '19')
        monkeypatch.setenv('SUPPORT_ENABLED', 'true')
        monkeypatch.setenv('SUPPORT_ADDRESS', 'support@example.invalid')
        monkeypatch.setenv('SUPPORT_IMAP_HOST', 'imap.example.invalid')
        monkeypatch.setenv('SUPPORT_SMTP_HOST', 'smtp.example.invalid')
        monkeypatch.setenv('SUPPORT_IMAP_PASSWORD', 'inert')
        monkeypatch.setenv('SUPPORT_SMTP_PASSWORD', 'inert')
        monkeypatch.setenv('SUPPORT_CONTENT_KEY', Fernet.generate_key().decode())
        monkeypatch.delenv('SUPPORT_SEND_ENABLED', raising=False)
        # Equal timestamps are sorted by random UUID. Make the intended order deterministic.
        baseline = datetime.now(timezone.utc) - timedelta(minutes=1)
        letters = [
            mail.Letter(idx, baseline + timedelta(seconds=idx), 'client@example.invalid', 'Wachtwoord',
                        'Mijn wachtwoord vergeten, hoe herstel ik dat?', '<fixture%d@example.invalid>' % idx, idx == 3)
            for idx in (1, 2, 3, 4)
        ]
        def read(box, validity, last):
            assert validity in (None, 42)
            return mail.Batch(42, 4, [item for item in letters if item.uid > last], 1 if not last else 0)

        attempts = []
        started = threading.Event()
        release = threading.Event()
        def deliver(*args):
            attempts.append(args)
            started.set()
            assert release.wait(5)

        monkeypatch.setattr(mail, 'pull', read)
        monkeypatch.setattr(mail, 'deliver', deliver)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://test.invalid') as http:
            async def post(action, wanted=200, **values):
                resp = await http.post('/admin/support/' + action, json=values)
                assert resp.status_code == wanted, (action, resp.status_code, resp.text[:88] if resp.status_code >= 400 else 'unexpected')
                return resp.json()

            def ref(item):
                return dict(id=item['id'], version=item['version'])

            async def inbox():
                resp = await http.get('/admin/support/inbox')
                assert resp.status_code == 200 and 'no-store' in resp.headers.get('cache-control','')
                return resp.json()

            for uid, role, sid in ((26, 'admin', 'fake'), (19, 'user', 'fake'), (19, 'admin', None), (19,'admin','revoked')):
                actor.update(id=uid, role=role, sid=sid)
                assert (await http.get('/admin/support/inbox')).status_code == (404 if uid == 26 else 403)
            actor.update(id=19, role='admin', sid='fake')
            assert (await inbox()) == dict(mailbox_ready=True, send_ready=False, items=[], has_more=False)
            await post('detail', 404, id=str(uuid4()))
            async with engine.begin() as store:
                await store.execute(text("ALTER TABLE users ADD COLUMN created_at timestamp"))
                await store.execute(text("UPDATE users SET created_at=now() AT TIME ZONE 'UTC'"))
                await store.execute(text("UPDATE users SET email_verified_at=null WHERE id=26"))
            requests = []
            def preview():
                requests.append(1)
                return dict(items=[], total=0)
            monkeypatch.setattr(support.support_noreply, 'overview', preview)
            actor.update(sid='invalid')
            await post('noreply', 403)
            actor.update(sid='fake', id=26)
            await post('noreply', 404)
            actor.update(id=19)
            await post('noreply', 422, address='anywhere@example.invalid')
            assert not requests
            assert await post('noreply') == dict(items=[], total=0, registrations=2, verified=1)
            assert requests == [1] and not attempts
            monkeypatch.setattr(support.support_noreply, 'overview', lambda: dict(
                validity=42, total=1, items=[dict(uid=11, kind='other', received_at=datetime.now(timezone.utc))]))
            listing = await post('noreply')
            selector = listing['items'][0]['ref']
            assert set(listing['items'][0]) == {'kind','received_at','ref'}
            assert 'uid' not in listing and 'validity' not in listing
            fetches = []
            def fake_detail(validity, uid):
                fetches.append((validity,uid))
                return dict(sender='test@example.invalid',subject='Welcome',body='Fixture body',
                            kind='other',received_at=datetime.now(timezone.utc))
            monkeypatch.setattr(support.support_noreply, 'detail', fake_detail)
            await post('noreply-detail',422,ref=selector,uid=12)
            await post('noreply-detail',409,ref='x'*100)
            actor.update(id=26)
            await post('noreply-detail',404,ref=selector)
            actor.update(id=19)
            assert fetches == []
            result = await post('noreply-detail',ref=selector)
            assert result['body']=='Fixture body' and result['ref']==selector
            assert fetches == [(42,11)] and not attempts
            await post('send',422,ref=selector)
            assert (await inbox())['items']==[] and not attempts
            # Revoke while the provider is reading, without holding the actor row locked.
            async def revoke_during(path, params, adapter, make_result):
                arrived = threading.Event()
                resume = threading.Event()

                def delayed_read(*args):
                    arrived.set()
                    assert resume.wait(6)
                    return make_result(*args)

                monkeypatch.setattr(support.support_noreply, adapter, delayed_read)
                pending = asyncio.create_task(http.post('/admin/support/' + path, json=params))
                try:
                    assert await asyncio.to_thread(arrived.wait, 4)
                    async with engine.begin() as store:
                        await store.execute(text("SET LOCAL lock_timeout='2s'"))
                        await store.execute(text("UPDATE auth_refresh_sessions SET revoked_at=now() WHERE user_id=19"))
                finally:
                    resume.set()
                denied = await pending
                assert denied.status_code == 403 and 'items' not in denied.json() and 'registrations' not in denied.json()
                assert 'Fixture body' not in denied.text and selector not in denied.text
                async with engine.begin() as store:
                    await store.execute(text("UPDATE auth_refresh_sessions SET revoked_at=null WHERE user_id=19"))

            await revoke_during('noreply-detail', dict(ref=selector), 'detail', fake_detail)
            await revoke_during('noreply', {}, 'overview', preview)
            async with engine.begin() as store:
                await store.execute(text("UPDATE users SET email_verified_at=now() WHERE id=26"))
            monkeypatch.setenv('SUPPORT_POLL_ENABLED', 'true')
            async with Session() as worker:
                assert await support.housekeeping(worker) == dict(deleted=0, imported=4, skipped=1)
            assert not attempts
            monkeypatch.delenv('SUPPORT_POLL_ENABLED')
            assert await post('sync') == dict(imported=0, skipped=0)
            rows = (await inbox())['items']
            assert len(rows) == 4 and all('body' not in row for row in rows)
            a, blocked, b, manual = rows
            assert blocked['phase'] == 'blocked'
            await post('save', 409, **ref(blocked), draft='Should never work')
            first = await post('detail', id=a['id'])
            for private in ('tab\there', 'hidden\u200btext', 'x\x00', 'a\r\nBcc: other'):
                await post('save', 422, **ref(first), draft=private)
            assert (await post('detail', id=a['id']))['version'] == a['version']
            async with engine.begin() as conn:
                await conn.execute(text("UPDATE users SET last_login_at=now()-interval '31 minutes' WHERE id=19"))
            assert (await post('approve', 409, **ref(a)))['detail']['code'] == 'SUPPORT_SIGN_IN_AGAIN'
            async with engine.begin() as conn:
                await conn.execute(text("UPDATE users SET last_login_at=(SELECT created_at FROM auth_refresh_sessions WHERE user_id=19) WHERE id=19"))
            a = await post('detail', id=a['id'])
            assert a['draft_source'] == 'local_guide' and a['topic'] == 'password'
            assert 'wachtwoord' in a['draft'].lower() and a['draft'] != a['body']
            assert not attempts
            await post('send', 503, **ref(a))
            approved = await post('approve', **ref(a))
            await post('send', 503, **ref(approved))
            assert not attempts
            monkeypatch.setenv('SUPPORT_SEND_ENABLED', 'true')
            exact = 'Beste klant,\n\nJe kunt de link opnieuw aanvragen.\nGroet!'
            updated = await post('save', **ref(approved), draft=exact)
            assert updated['phase'] == 'draft' and updated['draft_source'] == 'owner'
            await post('send', 409, **ref(approved))
            await post('send', 409, **ref(updated))
            await post('approve', 422, **ref(updated), sender='other@example.invalid')
            accepted = await post('approve', **ref(updated))
            assert not attempts
            await post('send', 422, **ref(accepted), draft='body override')
            await post('send', 422, **ref(accepted), to='override@example.invalid')
            pending = asyncio.create_task(post('send', **ref(accepted)))
            try:
                assert await asyncio.to_thread(started.wait, 3)
                assert (await post('detail', id=a['id']))['phase'] == 'sending'
                await post('send', 409, **ref(accepted))
            finally:
                release.set()
            sent = await pending
            assert sent['phase'] == 'sent' and sent['sent_at'] and sent['draft'] == exact
            assert len(attempts) == 1
            assert attempts[0][1:5] == ('client@example.invalid', '<fixture4@example.invalid>', 'Wachtwoord', exact)
            await post('send', 409, **ref(sent))
            assert len(attempts) == 1
            def ambiguous(*args):
                attempts.append(args)
                raise TimeoutError('SENSITIVE_FIXTURE_ONLY')
            monkeypatch.setattr(mail, 'deliver', ambiguous)
            b = await post('approve', **ref(b))
            async with engine.begin() as conn:
                await conn.execute(text("UPDATE support_messages SET approved_at=now()-interval '31 minutes' WHERE phase='approved'"))
            await post('send', 409, **ref(b))
            assert len(attempts) == 1
            b = await post('save', **ref(b), draft=exact)
            b = await post('approve', **ref(b))
            outcome = await post('send', **ref(b))
            assert outcome['phase'] == 'uncertain' and outcome['sent_at'] is None
            await post('send', 409, **ref(outcome))
            await post('save', 409, **ref(outcome), draft='retry')
            assert len(attempts) == 2
            async with engine.begin() as conn:
                raw = (await conn.execute(text('SELECT payload FROM support_messages'))).scalars().all()
                assert all(b'client@example' not in bytes(blob) and b'Wachtwoord' not in bytes(blob) for blob in raw)
                await conn.execute(text("UPDATE users SET role='user' WHERE id=19"))
            await post('detail', 403, id=manual['id'])
            await post('approve', 403, **ref(manual))
            assert len(attempts) == 2
            async with engine.begin() as conn:
                await conn.execute(text("UPDATE support_messages SET imported_at=now()-interval '31 days'"))
            async with Session() as job:
                assert await support.housekeeping(job) == dict(deleted=4, imported=0, skipped=0)
            async with engine.begin() as conn:
                assert await conn.scalar(text('SELECT count(*) FROM support_messages')) == 0
                assert await conn.scalar(text('SELECT last_uid FROM support_inbox_cursor')) == 4
    finally:
        await engine.dispose()


def test_mail_to_human_approval_to_transport_only_once(endpoint, monkeypatch):
    asyncio.run(run_flow(endpoint, monkeypatch))
