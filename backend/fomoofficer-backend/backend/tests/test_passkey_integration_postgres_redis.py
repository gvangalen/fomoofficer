"""End-to-end integration on disposable loopback PostgreSQL and Redis only."""

import asyncio
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
import os
from pathlib import Path
import runpy
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, skipUnless
from unittest.mock import patch
from urllib.parse import urlparse
from uuid import uuid4

import httpx
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


PG_URL = os.getenv("FOMO_TEST_PG_DSN")
REDIS_URL = os.getenv("FOMO_TEST_REDIS_URL")
ORIGIN = "https://passkey-pilot.test"
PASSWORD = "synthetic-pilot-password"
NEW_PASSWORD = "another-synthetic-password"
CSRF = "synthetic-http-csrf"


@skipUnless(PG_URL and REDIS_URL and find_spec("webauthn"), "Requires the isolated pilot integration services")
class TestPasskeyIntegrationPostgresRedis(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from redis.asyncio import Redis

        from backend.api import isolated_admin_passkeys
        from backend.infrastructure.models import AuthPasswordResetToken, AuthRefreshSession, User
        from backend.utils.auth_utils import create_refresh_token, hash_password, hash_token

        pg, redis = make_url(PG_URL), urlparse(REDIS_URL)
        # Production-like test fixtures are forbidden. Never point at a tunnel or
        # shared services even if the addresses are syntactically allowed here.
        self.assertEqual((pg.host, pg.database, pg.drivername), ("127.0.0.1", "passkey_integration", "postgresql+asyncpg"))
        self.assertEqual((redis.scheme, redis.hostname, redis.path), ("redis", "127.0.0.1", "/15"))

        self.schema = "fomo_passkey_test_" + uuid4().hex
        self.engine = create_async_engine(PG_URL, connect_args={
            "server_settings": {"search_path": self.schema, "application_name": self.schema},
        })
        self.addAsyncCleanup(self.engine.dispose)
        async with self.engine.begin() as conn:
            await conn.execute(text(f'CREATE SCHEMA "{self.schema}"'))
        self.addAsyncCleanup(self._drop_schema)
        async with self.engine.begin() as conn:
            for model in (User, AuthRefreshSession, AuthPasswordResetToken):
                await conn.run_sync(model.__table__.create)
            migration = Path(__file__).resolve().parents[1] / "scripts/migrations/2026_12_11_auth_admin_passkey_storage.py"
            raw = await conn.get_raw_connection()
            await raw.driver_connection.execute(runpy.run_path(str(migration))["SQL"])

        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        self.redis = Redis.from_url(REDIS_URL)
        self.addAsyncCleanup(self.redis.aclose)
        self.assertTrue(await self.redis.ping())
        env = patch.dict(os.environ, {"APP_ENV": "local", "FOMO_PASSKEY_ISOLATED_STAGE": "1", "FOMO_PASSKEY_STAGE_ORIGIN": ORIGIN})
        env.start()
        self.addCleanup(env.stop)
        self.jti = uuid4().hex
        account = User(email=f"{uuid4().hex}@example.test", role="admin", is_active=True, password_hash=hash_password(PASSWORD))
        self.reset = uuid4().hex
        async with self.sessions.begin() as db:
            db.add(account)
            await db.flush()
            self.user = account.id
            self.refresh = create_refresh_token({"sub": str(self.user), "jti": self.jti, "role": "admin"})
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            db.add(AuthRefreshSession(
                user_id=self.user, jti=self.jti, token_hash=hash_token(self.refresh),
                expires_at=now + timedelta(minutes=5),
            ))
            db.add(AuthPasswordResetToken(
                user_id=self.user, token_hash=hash_token(self.reset), expires_at=now + timedelta(minutes=5),
            ))
        app = FastAPI()
        app.include_router(isolated_admin_passkeys.create_isolated_admin_passkey_router(
            session_factory=self.sessions, redis=self.redis, admin_ids=frozenset({self.user}),
        ))
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=ORIGIN)
        self.addAsyncCleanup(self.client.aclose)

    async def _drop_schema(self):
        async with self.engine.begin() as conn:
            await conn.execute(text(f'DROP SCHEMA "{self.schema}" CASCADE'))

    async def _post(self, path, body):
        return await self.client.post(
            "/api/staging/admin-passkeys/" + path,
            headers={
                "Origin": ORIGIN, "X-CSRF-Token": CSRF,
                "Cookie": f"refresh_token={self.refresh}; csrf_token={CSRF}",
            },
            json=body,
        )

    async def _begin(self):
        response = await self._post("begin", {"password": PASSWORD})
        self.assertEqual(response.status_code, 200, response.text)
        return {"password": PASSWORD, "challenge_handle": response.json()["challenge_handle"], "credential": {}}

    async def _wait_for_db_lock(self, expected_query_part):
        async with self.engine.connect() as conn:
            for _ in range(150):
                # Query real lock wait state; the pg_stat snapshot may be cached
                # inside the transaction unless explicitly cleared.
                await conn.execute(text("SELECT pg_stat_clear_snapshot()"))
                results = await conn.execute(text("""
                    SELECT query FROM pg_stat_activity
                    WHERE application_name = :name AND wait_event_type = 'Lock'
                """), {"name": self.schema})
                if any(expected_query_part in query for query in results.scalars()):
                    return
                await asyncio.sleep(.02)
        self.fail("Expected PostgreSQL row lock wait was not observed")

    async def _count_credentials(self):
        async with self.sessions() as db:
            return (await db.execute(text("SELECT count(*) FROM auth_admin_passkey_credentials"))).scalar_one()

    async def test_real_redis_challenges_consume_once_across_clients(self):
        from redis.asyncio import Redis
        from backend.services.admin_passkey_challenges import ChallengeContext, PilotChallengeStore, PilotPolicy

        peer = Redis.from_url(REDIS_URL)
        self.addAsyncCleanup(peer.aclose)
        policy = PilotPolicy(enabled=True, admin_ids=frozenset({self.user}), origin=ORIGIN, rp_id="passkey-pilot.test")
        a, b = PilotChallengeStore(self.redis, policy=policy), PilotChallengeStore(peer, policy=policy)
        context = ChallengeContext(self.user, "admin", ORIGIN, f"fixture-{uuid4().hex}", "enroll")
        issued = await a.issue(context)
        key = a._key(context, issued.handle)
        self.assertGreater(await peer.pttl(key), 0)
        self.assertLessEqual(await peer.pttl(key), 120_000)
        results = await asyncio.gather(*[store.consume(context, issued.handle) for store in [a, b]*8])
        self.assertEqual(results.count(issued.value), 1)
        self.assertEqual(results.count(None), 15)
        self.assertEqual(await peer.exists(key), 0)

    async def test_finish_commit_and_real_logout_serialize(self):
        from backend.infrastructure.repositories.user_repository import UserRepository
        from backend.infrastructure.repositories.admin_passkey_repository import AdminPasskeyRepository
        from backend.services import admin_passkey_enrollment
        from backend.services.auth_service import AuthService

        body = await self._begin()
        entered, release = asyncio.Event(), asyncio.Event()
        real_insert = AdminPasskeyRepository.insert_new
        async def hold_final_insert(repo, user_id, credential):
            await real_insert(repo, user_id, credential)
            entered.set()
            await release.wait()

        async def logout():
            async with self.sessions() as db:
                return await AuthService(UserRepository(db)).revoke_refresh_token(self.refresh)

        value = SimpleNamespace(
            credential_id=b"synthetic-race-key", credential_public_key=b"synthetic-public-key", sign_count=0,
            credential_device_type=SimpleNamespace(value="single_device"), credential_backed_up=False,
        )
        with patch.object(admin_passkey_enrollment, "verify_registration_response", return_value=value), patch.object(
            AdminPasskeyRepository, "insert_new", hold_final_insert,
        ):
            finishing = asyncio.create_task(self._post("finish", body))
            revoking = None
            try:
                await asyncio.wait_for(entered.wait(), 5)
                revoking = asyncio.create_task(logout())
                await self._wait_for_db_lock("UPDATE auth_refresh_sessions")
                self.assertFalse(revoking.done())
            finally:
                release.set()
                results = await asyncio.wait_for(asyncio.gather(*([finishing, revoking] if revoking else [finishing])), 5)
        self.assertEqual(results[0].status_code, 200, results[0].text)
        self.assertTrue(results[1])
        self.assertEqual(await self._count_credentials(), 1)
        self.assertEqual((await self._post("begin", {"password": PASSWORD})).status_code, 403)

    async def test_password_change_invalidates_old_attempt_then_real_reset_revokes_session(self):
        from backend.infrastructure.repositories.user_repository import UserRepository
        from backend.services.auth_service import AuthService

        body = await self._begin()
        changed, release = asyncio.Event(), asyncio.Event()
        real_update = UserRepository.update_password_hash

        async def hold_after_initial_reset_commit(repo, user_id, password_hash):
            row = await real_update(repo, user_id, password_hash)
            changed.set()
            await release.wait()
            return row

        async def reset():
            async with self.sessions() as db:
                return await AuthService(UserRepository(db)).reset_password(SimpleNamespace(token=self.reset, password=NEW_PASSWORD))

        with patch.object(UserRepository, "update_password_hash", hold_after_initial_reset_commit):
            task = asyncio.create_task(reset())
            try:
                await asyncio.wait_for(changed.wait(), 5)
                # The password update is committed but revocation is deliberately paused.
                # Existing ceremony stays bound to its original password version.
                self.assertEqual((await self._post("finish", dict(body, password=NEW_PASSWORD))).status_code, 403)
                self.assertEqual(await self._count_credentials(), 0)
                self.assertEqual((await self._post("finish", body)).status_code, 403)
            finally:
                release.set()
                await asyncio.wait_for(task, 5)
        self.assertEqual((await self._post("begin", {"password": NEW_PASSWORD})).status_code, 403)

    async def test_disposable_harness_sign_in_opens_only_the_synthetic_operator(self):
        from backend.scripts.run_isolated_passkey_harness import create_disposable_app
        from backend.services.isolated_passkey_site import IsolatedPasskeySite

        with patch.dict(os.environ, {"FOMO_PASSKEY_DISPOSABLE_HARNESS": "1"}):
            harness = create_disposable_app(
                site=IsolatedPasskeySite.from_origin(ORIGIN),
                pg_url=PG_URL, redis_url=REDIS_URL, password=PASSWORD,
            )
            async with harness.router.lifespan_context(harness), httpx.AsyncClient(
                transport=httpx.ASGITransport(app=harness), base_url=ORIGIN,
            ) as client:
                homepage = await client.get("/")
                self.assertEqual(homepage.status_code, 200)
                self.assertIn("Do not enter your FOMO Officer password", homepage.text)
                wrong_origin = await client.post("/fixture/sign-in", json={"password": PASSWORD},
                    headers={"Origin": "https://fomoofficer.com"})
                self.assertEqual(wrong_origin.status_code, 403)
                session = await client.post("/fixture/sign-in", json={"password": PASSWORD},
                    headers={"Origin": ORIGIN})
                self.assertEqual(session.status_code, 200, session.text)
                self.assertEqual(session.json(), {"ok": True})
                self.assertTrue(client.cookies.get("refresh_token"))
                operator = await client.get("/api/staging/admin-passkeys/operator")
                self.assertEqual(operator.status_code, 200)
                prepared = await client.post("/api/staging/admin-passkeys/begin", json={"password": PASSWORD}, headers={
                    "Origin": ORIGIN, "X-CSRF-Token": client.cookies.get("csrf_token"),
                })
                self.assertEqual(prepared.status_code, 200, prepared.text)
                self.assertEqual(prepared.json()["options"]["rp"]["id"], "passkey-pilot.test")
