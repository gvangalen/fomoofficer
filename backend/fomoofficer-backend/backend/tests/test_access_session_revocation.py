import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import text, create_engine
from starlette.requests import Request

from backend.utils import auth_utils


@pytest.mark.parametrize('state', ['active', 'revoked', 'rotated', 'expired', 'other_owner', 'inactive', 'unverified', 'missing', 'legacy', 'admin', 'demoted', 'promoted'])
def test_access_requires_live_owner_bound_session(monkeypatch, state):
    async def run():
        engine = create_engine('sqlite:///:memory:')
        class DB:
            async def __aenter__(self):
                self.conn = engine.connect()
                return self
            async def __aexit__(self, *_):
                self.conn.close()
            async def execute(self, query):
                return self.conn.execute(query)
        factory = DB
        monkeypatch.setattr('backend.infrastructure.database.async_session_factory', factory)
        with engine.begin() as conn:
            conn.execute(text('CREATE TABLE users (id INTEGER, is_active BOOLEAN, email_verified_at DATETIME, role TEXT)'))
            conn.execute(text('CREATE TABLE auth_refresh_sessions (jti TEXT,user_id INTEGER,revoked_at DATETIME,rotated_at DATETIME,expires_at DATETIME)'))
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            conn.execute(text('INSERT INTO users VALUES (1,:active,:verified,:role)'), {
                'role': 'admin' if state in ('admin', 'promoted') else 'user',
                'active': state != 'inactive',
                'verified': None if state == 'unverified' else now,
            })
            if state != 'missing':
                conn.execute(text('INSERT INTO auth_refresh_sessions VALUES (:sid,:owner,:revoked,:rotated,:expiry)'), {
                    'sid': 'session-1', 'owner': 2 if state == 'other_owner' else 1,
                    'revoked': now if state == 'revoked' else None,
                    'rotated': now if state == 'rotated' else None,
                    'expiry': now + timedelta(hours=-1 if state == 'expired' else 1),
                })
        payload = {'sub': '1', 'role': 'admin' if state in ('admin', 'demoted') else 'user'}
        if state != 'legacy': payload['sid'] = 'session-1'
        token = auth_utils.create_access_token(payload)
        request = Request({'type': 'http', 'method': 'GET', 'path': '/api/auth/me', 'headers': []})
        if state in ('active', 'admin', 'promoted'):
            current = await auth_utils.get_current_user(request, access_token=token, authorization=None)
            assert current['id'] == 1
            assert current['role'] == payload['role']
            if state == 'admin':
                with engine.begin() as conn:
                    conn.execute(text("UPDATE users SET role='user' WHERE id=1"))
                with pytest.raises(HTTPException) as stale:
                    await auth_utils.get_current_user(request, access_token=token, authorization=None)
                assert stale.value.status_code == 401
            # No positive cache: revoking the same session immediately invalidates
            # the already-issued token without waiting for its JWT expiry.
            with engine.begin() as conn:
                conn.execute(text('UPDATE auth_refresh_sessions SET revoked_at=:now'), {'now': now})
        with pytest.raises(HTTPException) as exc:
            await auth_utils.get_current_user(request, access_token=token, authorization=None)
        assert exc.value.status_code == 401
        engine.dispose()
    asyncio.run(run())


def test_login_refresh_and_access_only_logout_bind_session(monkeypatch):
    from backend.services import auth_service as service_module
    from backend.tests.test_auth_security_phase5 import _FakeRepo, _user

    async def run():
        repo = _FakeRepo()
        user = _user()
        repo.users_by_id[user.id] = user
        repo.users_by_email[user.email] = user
        monkeypatch.setattr(service_module, 'verify_password', lambda *_: True)
        service = service_module.AuthService(repo)
        first = await service.login_user(SimpleNamespace(email=user.email, password='unused', locale='nl'))
        first_access = auth_utils.decode_token(first['access_token'])
        first_refresh = auth_utils.decode_token(first['refresh_token'])
        assert first_access['sid'] == first_refresh['jti']
        second = await service.refresh_access_token(first['refresh_token'])
        second_access = auth_utils.decode_token(second['access_token'])
        assert second_access['sid'] != first_access['sid']
        assert second_access['sid'] == auth_utils.decode_token(second['refresh_token'])['jti']
        assert await service.revoke_access_token(second['access_token'])
        with pytest.raises(ValueError):
            await service.refresh_access_token(second['refresh_token'])
        assert not await service.revoke_access_token(auth_utils.create_access_token({'sub': '999', 'sid': first_access['sid']}))
        # Logging out this device does not log out a separate active login.
        sibling = await service.login_user(SimpleNamespace(email=user.email, password='unused', locale='nl'))
        assert await service.revoke_access_token(second['access_token'])
        await service.refresh_access_token(sibling['refresh_token'])
    asyncio.run(run())


@pytest.mark.parametrize("endpoint", ["require_operator", "require_strict_admin"])
def test_admin_system_routes_recheck_the_active_session(monkeypatch, endpoint):
    from unittest.mock import AsyncMock
    from backend.api import system_api

    payload = {"type": "access", "sub": "42", "role": "admin", "sid": "expired-session"}
    monkeypatch.setattr(system_api, "decode_token", lambda token: payload)
    check = AsyncMock(side_effect=HTTPException(status_code=401))
    monkeypatch.setattr(system_api, "_validate_access_session", check)
    kwargs = {"access_token": "fixture", "authorization": None}
    if endpoint == "require_operator":
        kwargs["request"] = Request({
            "type": "http", "method": "GET", "path": "/api/system/health",
            "client": ("192.0.2.1", 1234), "headers": [(b"host", b"example.test")],
        })
    with pytest.raises(HTTPException) as exc:
        asyncio.run(getattr(system_api, endpoint)(**kwargs))
    assert exc.value.status_code == 401
    check.assert_awaited_once_with(payload)
