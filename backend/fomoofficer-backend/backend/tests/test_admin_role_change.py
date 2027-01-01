"""Admin role contract. Only a disposable private Unix-socket Postgres is accepted."""
import asyncio
from datetime import datetime, timedelta
import os
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import select, text, update
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api.admin_api import router
from backend.infrastructure.database import Base, get_db
from backend.infrastructure.models import (
    User, AuthRefreshSession, AuthPasswordResetToken, SystemLog,
)
from backend.schemas.admin_schema import AdminRoleChange, AdminUserUpdate
from backend.services.admin_user_service import AdminUserService
from backend.utils.auth_utils import get_current_user


def request(**changes):
    return dict(dict(actor_id=1, expected_role="user", role="admin",
                     confirm_email="target@example.org"), **changes)


@pytest.mark.parametrize("extra", [
    {"role": "root"}, {"role": None}, {"expected_role": "staff"},
    {"actor_id": True}, {"is_active": True}, {"confirm_email": ""},
    {"email_verified": True}, {"other_ids": [2, 3]},
])
def test_role_contract_is_closed(extra):
    with pytest.raises(ValidationError):
        AdminRoleChange(**request(**extra))


def test_no_generic_privilege_write_or_partial_patch():
    with pytest.raises(ValidationError):
        AdminUserUpdate(role="admin", is_active=True)
    with pytest.raises(ValueError):
        asyncio.run(AdminUserService(None).update_user_admin(2, {"role": "admin", "is_active": True}))
    assert AdminUserUpdate(is_active=False).model_dump(exclude_unset=True) == {"is_active": False}


@pytest.mark.parametrize("role,status", [("user", 403), ("admin", 200)])
def test_admin_route_binds_authenticated_caller_and_session(role, status, monkeypatch):
    calls = []

    async def change(self, user_id, **kwargs):
        calls.append((user_id, kwargs["actor_id"], kwargs["session_id"]))
        return {"id": 2, "role": "admin", "email_verified": True}

    async def subject(request: Request):
        request.state.admin_session_id = "actor-session"
        return {"id": 1, "role": role}

    monkeypatch.setattr(AdminUserService, "change_role", change)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = subject
    app.dependency_overrides[get_db] = lambda: None

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.patch("/admin/users/2/role", json=request())
            assert response.status_code == status
            assert calls == ([(2, 1, "actor-session")] if role == "admin" else [])
            for url, body in [("/admin/users/2", {"is_active": False, "role": "admin"}),
                              ("/admin/users/2/role", request(role="root"))]:
                assert (await client.patch(url, json=body)).status_code in (403, 422)
            assert len(calls) == int(role == "admin")

    asyncio.run(run())


def test_role_requires_same_origin_and_csrf_for_cookie_session():
    from backend.main import csrf_protect_cookie_auth_middleware
    from fastapi.testclient import TestClient
    app = FastAPI()
    app.middleware("http")(csrf_protect_cookie_auth_middleware)
    path = "/api/admin/users/2/role"

    @app.patch(path)
    async def probe():
        return {"pass": True}

    with TestClient(app, base_url="https://testserver") as client:
        client.cookies.update({"access_token": "fixture", "csrf_token": "nonce"})
        good = {"Origin": "https://testserver", "X-CSRF-Token": "nonce"}
        assert client.patch(path, headers=good).status_code == 200
        assert client.patch(path, headers={"Origin": "https://testserver"}).status_code == 403
        assert client.patch(path, headers={**good, "Origin": "https://other.invalid"}).status_code == 403
        assert client.patch(path, headers={**good, "Authorization": "Bearer fake",
                                           "X-CSRF-Token": "wrong"}).status_code == 403


def test_postgres_role_boundaries_and_session_race(monkeypatch):
    raw = os.getenv("ADMIN_ROLE_TEST_DATABASE_URL")
    if not raw:
        pytest.skip("explicit disposable local PostgreSQL URL required")
    url = make_url(raw)
    assert url.drivername == "postgresql+asyncpg" and not url.host and url.database == "admin_roles_local"
    assert set(url.query) == {"host", "port"}
    host = url.query["host"]
    assert isinstance(host, str) and host.startswith("/tmp/role-ui-pg-") and "/" not in host[5:]
    asyncio.run(run_postgres(url, monkeypatch))


async def run_postgres(url, monkeypatch):
    from types import SimpleNamespace
    from backend.infrastructure import database
    from backend.infrastructure.repositories.user_repository import UserRepository
    from backend.services import auth_service
    from backend.utils.auth_utils import _validate_access_session, decode_token
    from backend.services.auth_service import AuthService
    from backend.utils.auth_utils import create_refresh_token, hash_token
    # Each execution owns a fresh schema, even on a reused disposable server.
    schema = "role_test_" + uuid4().hex
    engine = create_async_engine(url, connect_args={"server_settings": {"search_path": schema}})
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(database, "async_session_factory", sessions)
    now = datetime.utcnow()
    models = [User, AuthRefreshSession, AuthPasswordResetToken, SystemLog]
    old = create_refresh_token({"sub": "2", "role": "user", "jti": "target-session"})

    async def write(target=2, actor=1, sid="actor-session", **kw):
        async with sessions() as db:
            return await AdminUserService(db).change_role(
                target, actor_id=actor, session_id=sid, change=AdminRoleChange(**request(**kw)))

    async def refuse(expected, *args, **kw):
        with pytest.raises(HTTPException) as exc:
            await write(*args, **kw)
        assert exc.value.status_code == expected

    async def set_fields(uid, **fields):
        async with sessions.begin() as db:
            await db.execute(update(User).where(User.id == uid).values(**fields))

    try:
        async with engine.begin() as conn:
            await conn.execute(text(f'CREATE SCHEMA "{schema}"'))
            await conn.run_sync(lambda c: Base.metadata.create_all(c, tables=[m.__table__ for m in models]))
            await conn.execute(text("""CREATE TABLE ai_usage_logs (
                user_id integer, cost numeric, timestamp timestamp, prompt_tokens int, completion_tokens int,
                estimated_cost_if_full numeric, request_source text, status text)"""))
            await conn.execute(text("""CREATE TABLE finn_product_events(
                user_id integer, created_at timestamp, event_name text, surface text)"""))
        async with sessions.begin() as db:
            for uid, name in [(1, "operator"), (2, "target"), (3, "other")]:
                db.add(User(id=uid, email=name+"@example.org", password_hash="unused",
                            last_login_at=now, role="admin" if uid == 1 else "user",
                            is_active=True, email_verified_at=now))
            await db.flush()
            for uid, name in [(1, "actor"), (2, "target"), (3, "other")]:
                db.add(AuthRefreshSession(user_id=uid, jti=name+"-session", created_at=now,
                                          token_hash=hash_token(old) if uid == 2 else name,
                                          expires_at=now+timedelta(days=1)))
            db.add(AuthPasswordResetToken(user_id=2, token_hash="old", expires_at=now+timedelta(hours=1)))

        async with sessions() as db:
            service = AdminUserService(db)
            result = await service.get_users_page(search="target@example.org")
            assert len(result["items"]) == 1
            assert result["items"][0]["email_verified"] is True
            assert (await service.get_all_users_overview())[0]["email_verified"] is True
        async with sessions.begin() as db:
            db.add(AuthRefreshSession(user_id=1, jti="other-login",
                                      token_hash="different-login",
                                      created_at=now-timedelta(seconds=1),
                                      expires_at=now+timedelta(days=1)))
        await refuse(409, sid="other-login")
        await _validate_access_session({"sub": "2", "sid": "target-session", "role": "user"})
        # Release serialization must report verification consistently on both views.
        async with sessions() as db:
            await db.execute(update(User).where(User.id == 3).values(email_verified_at=None))
            paged = await AdminUserService(db).get_users_page(limit=3)
            assert {u["id"]: u["email_verified"] for u in paged["items"]} == {1: True, 2: True, 3: False}
            await db.rollback()
        await refuse(403, 1)
        await refuse(403, actor_id=3)
        async with sessions.begin() as db:
            db.add(AuthRefreshSession(user_id=1, jti="old-actor", token_hash="other-login",
                                      replaced_by_jti="actor-session", rotated_at=now, revoked_at=now,
                                      expires_at=now+timedelta(days=1)))
        await refuse(409)
        async with sessions.begin() as db:
            await db.execute(update(AuthRefreshSession).where(
                AuthRefreshSession.jti == "old-actor").values(replaced_by_jti="old-successor"))
        await refuse(409, sid="absent")
        await refuse(409, sid="other-session")
        await refuse(404, 9)
        await refuse(409, role="user")
        await refuse(409, expected_role="admin")
        await refuse(409, confirm_email="other@example.org")
        await refuse(409, confirm_email="TARGET@example.org")
        await set_fields(1, role="user")
        await refuse(403)
        await set_fields(1, role="admin", last_login_at=now-timedelta(hours=2))
        await refuse(409)
        await set_fields(1, last_login_at=now)
        for key, value, original in [
            ("is_active", False, True), ("email_verified_at", None, now),
            ("email_verification_blocked_at", now, None), ("deletion_requested_at", now, None),
            ("ai_preferences", {"qa_fixture": "finn_production_qa_v1"}, {}),
            ("ai_preferences", {"finn_temp_qa": {"status": "active"}}, {}),
        ]:
            await set_fields(2, **{key: value})
            await refuse(409)
            await set_fields(2, **{key: original})

        # A failed audit insert must roll back target and session writes too.
        from sqlalchemy.exc import DBAPIError
        async with engine.begin() as conn:
            await conn.execute(text("ALTER TABLE system_logs ADD CONSTRAINT reject_audit CHECK (false)"))
        with pytest.raises(DBAPIError):
            await write()
        async with engine.begin() as conn:
            await conn.execute(text("ALTER TABLE system_logs DROP CONSTRAINT reject_audit"))
        async with sessions() as db:
            assert (await db.get(User, 2)).role == "user"
            assert (await db.scalar(select(AuthRefreshSession).filter_by(user_id=2))).revoked_at is None

        # A reset issued while we own the target row commits before promotion.
        # The opposite interleaving must reject the obsolete identity snapshot.
        sent = []
        monkeypatch.setattr(auth_service, "send_email", lambda *a, **k: sent.append(True))
        async with sessions() as request_db:
            repo = UserRepository(request_db)
            auth = AuthService(repo)
            req = SimpleNamespace(email="target@example.org", locale="nl")
            await auth.request_password_reset(req, base_url="https://synthetic.invalid")
            assert sent == [True]
            assert await request_db.scalar(select(AuthPasswordResetToken).filter_by(revoked_at=None))
        async with sessions() as request_db:
            repo = UserRepository(request_db)
            original = repo.get_by_id_for_update
            read_identity, resume = asyncio.Event(), asyncio.Event()

            async def delay_lock(uid):
                read_identity.set()
                await resume.wait()
                return await original(uid)

            monkeypatch.setattr(repo, "get_by_id_for_update", delay_lock)
            issuance = asyncio.create_task(AuthService(repo).request_password_reset(
                req, base_url="https://synthetic.invalid"))
            await asyncio.wait_for(read_identity.wait(), 3)
            # Refresh queues behind a role change; it must see the revocation.
            async with sessions() as lock:
                await lock.scalar(select(User).where(User.id == 2).with_for_update())
                first = asyncio.create_task(write())
                await asyncio.sleep(.05)
                async with sessions() as refresh:
                    race = asyncio.create_task(AuthService(UserRepository(refresh)).refresh_access_token(old))
                    await asyncio.sleep(.05)
                    assert not first.done() and not race.done()
                    await lock.commit()
                    assert await first == {"id": 2, "role": "admin", "email_verified": True}
                    with pytest.raises(ValueError, match="ingetrokken"):
                        await race
            resume.set()
            await issuance
            assert sent == [True]
            assert not (await request_db.scalars(select(AuthPasswordResetToken).filter_by(revoked_at=None))).all()
        await refuse(409)
        async with sessions() as db:
            assert [u.role for u in await db.scalars(select(User).order_by(User.id))] == ["admin", "admin", "user"]
            sessions_by_owner = {s.user_id: s for s in await db.scalars(select(AuthRefreshSession).where(AuthRefreshSession.jti != "old-actor"))}
            assert sessions_by_owner[2].revoked_reason == "role_changed"
            assert all(sessions_by_owner[i].revoked_at is None for i in [1, 3])
            assert all(t.revoked_at for t in await db.scalars(select(AuthPasswordResetToken)))
            audit = (await db.scalars(select(SystemLog))).one()
            assert audit.user_id == 1 and audit.metadata_json == {
                "action": "change_role", "target_user_id": 2, "from": "user", "to": "admin"}
        with pytest.raises(HTTPException) as obsolete:
            await _validate_access_session({"sub": "2", "sid": "target-session", "role": "user"})
        assert obsolete.value.status_code == 401
        await _validate_access_session({"sub": "3", "sid": "other-session", "role": "user"})
        # Distinct recent logins: only the operator's latest login is valid.
        monkeypatch.setattr(auth_service, "verify_password", lambda *_: True)
        async def sign_in(name):
            async with sessions() as db:
                svc = AuthService(UserRepository(db))
                return await svc.login_user(SimpleNamespace(email=name+"@example.org",
                                                             password="unused", locale="nl"))
        fresh = await sign_in("operator")
        assert decode_token(fresh["access_token"])["sid"]
        await refuse(409)
        # Rotation can also finish first. Both generations must be retired on demotion.
        tokens = await sign_in("target")
        async with sessions() as db:
            rotated = await AuthService(UserRepository(db)).refresh_access_token(tokens["refresh_token"])
        access = decode_token(rotated["access_token"])
        assert access["role"] == "admin"
        await _validate_access_session(access)
        # Exercise the live auth/sid dependency and response schema through
        # the same HTTP route as the UI; this database only contains fixtures.
        app = FastAPI()
        app.include_router(router, prefix="/api")

        async def local_db():
            async with sessions() as db:
                yield db

        app.dependency_overrides[get_db] = local_db
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="https://testserver") as client:
            response = await client.patch(
                "/api/admin/users/2/role", json=request(expected_role="admin", role="user"),
                headers={"Authorization": "Bearer " + fresh["access_token"]},
            )
            assert response.status_code == 200
            assert response.json() == {"id": 2, "role": "user", "email_verified": True}
        with pytest.raises(HTTPException) as invalid:
            await _validate_access_session(access)
        assert invalid.value.status_code == 401
        async with sessions() as db:
            with pytest.raises(ValueError):
                await AuthService(UserRepository(db)).refresh_access_token(rotated["refresh_token"])
        async with sessions() as db:
            assert (await db.get(User, 2)).role == "user"
        # Request two concurrent uses of the same reset capability; only
        # one may accept it and revoke sessions in the same transaction.
        monkeypatch.setattr(auth_service, "hash_password", lambda _: "updated")
        async with sessions.begin() as db:
            db.add(AuthPasswordResetToken(user_id=3, token_hash=hash_token("new-reset"),
                                          expires_at=now+timedelta(days=1)))

        async def reset():
            async with sessions() as db:
                svc = AuthService(UserRepository(db))
                try:
                    await svc.reset_password(SimpleNamespace(token="new-reset", password="synthetic-pass"))
                    return True
                except ValueError as exc:
                    assert "ongeldig" in str(exc)
                    return False

        assert sorted(await asyncio.gather(reset(), reset())) == [False, True]
        async with sessions() as db:
            assert (await db.get(User, 3)).password_hash == "updated"
            assert (await db.scalar(select(AuthPasswordResetToken).filter_by(user_id=3))).used_at
            assert (await db.scalar(select(AuthRefreshSession).filter_by(user_id=3))).revoked_at
    finally:
        try:
            async with engine.begin() as conn:
                await conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        finally:
            await engine.dispose()
