from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, skipUnless
from unittest.mock import patch
import os

from fastapi import FastAPI
import httpx


_ORIGIN = "https://fomoofficer.com"
_PATH = "/api/staging/admin-passkeys"
_PASSWORD = "only-a-synthetic-password"
_CSRF = "fixture-csrf-token"


class _RedisFixture:
    def __init__(self):
        self.items = {}

    async def set(self, name, value, *, ex, nx):
        assert ex == 120 and nx is True
        if name in self.items:
            return None
        self.items[name] = value
        return True

    async def getdel(self, name):
        return self.items.pop(name, None)


class _Result:
    def __init__(self, value):
        self.value = value

    def mappings(self):
        return self

    def one_or_none(self):
        return self.value

    def scalar_one(self):
        return self.value

    def scalars(self):
        return self.value


class _DBFixture:
    def __init__(self, account, sessions):
        self.account, self.sessions = account, sessions
        self.handle = None
        self.credentials = {}
        self.lock_order = []
        self.pending = {}
        self.commits = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def begin(self):
        from contextlib import asynccontextmanager

        @asynccontextmanager
        async def transaction():
            self.lock_order = []
            self.pending = {}
            try:
                yield
            except BaseException:
                self.pending = {}
                raise
            self.credentials.update(self.pending)
            self.commits += 1

        return transaction()

    async def execute(self, query, values):
        sql = " ".join(str(query).split())
        if "FROM users WHERE id" in sql:
            assert sql.endswith("FOR UPDATE")
            self.lock_order.append("user")
            return _Result(self.account if self.account["id"] == values["user_id"] else None)
        if "FROM auth_refresh_sessions" in sql:
            assert sql.endswith("FOR UPDATE") and self.lock_order == ["user"]
            self.lock_order.append("refresh")
            return _Result(self.sessions.get(values["jti"]))
        if sql.startswith("INSERT INTO auth_admin_passkey_subjects"):
            assert self.lock_order == ["user", "refresh"]
            self.handle = self.handle or values["handle"]
        elif sql.startswith("SELECT user_handle"):
            return _Result(self.handle)
        elif sql.startswith("SELECT credential_id"):
            return _Result(list(self.credentials))
        elif sql.startswith("INSERT INTO auth_admin_passkey_credentials"):
            assert self.lock_order == ["user", "refresh"]
            self.pending[values["credential_id"]] = values
        else:
            raise AssertionError(sql)


@skipUnless(find_spec("webauthn"), "Requires isolated passkey-pilot dependencies")
class TestIsolatedPasskeyRoutes(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from backend.api import isolated_admin_passkeys as api
        from backend.services import admin_passkey_enrollment as enrollment
        from backend.utils.auth_utils import create_refresh_token, hash_password, hash_token
        self.api, self.enrollment = api, enrollment
        env = patch.dict(os.environ, {"APP_ENV": "local", "FOMO_PASSKEY_ISOLATED_STAGE": "1"})
        env.start()
        self.addCleanup(env.stop)
        self.token = create_refresh_token({"jti": "one-browser-session", "sub": "42", "role": "admin"})
        self.other_token = create_refresh_token({"jti": "other-browser-session", "sub": "42", "role": "admin"})
        account = {
            "id": 42, "role": "admin", "is_active": True, "email_verified_at": datetime.now(timezone.utc),
            "password_hash": hash_password(_PASSWORD),
        }
        def session(token):
            return {
                "user_id": 42, "token_hash": hash_token(token),
                "expires_at": datetime.now(timezone.utc) + timedelta(minutes=5),
                "revoked_at": None, "rotated_at": None,
            }
        self.db = _DBFixture(account, {
            "one-browser-session": session(self.token), "other-browser-session": session(self.other_token),
        })
        self.redis = _RedisFixture()
        app = FastAPI()
        app.include_router(api.create_isolated_admin_passkey_router(
            session_factory=lambda: self.db, redis=self.redis, admin_ids=frozenset({42}),
        ))
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=_ORIGIN)
        self.addAsyncCleanup(self.client.aclose)

    async def post(self, action, payload, *, token=None, origin=_ORIGIN, csrf=_CSRF, mode="web"):
        return await self.client.post(
            _PATH + action,
            headers={
                "Origin": origin, "X-CSRF-Token": csrf, "X-Tradamind-Client": mode,
                "Cookie": f"refresh_token={token or self.token}; csrf_token={_CSRF}",
            },
            json=payload,
        )

    async def _begin(self):
        response = await self.post("/begin", {"password": _PASSWORD})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["options"]["rp"]["id"], "fomoofficer.com")
        return {"password": _PASSWORD, "challenge_handle": response.json()["challenge_handle"], "credential": {}}

    async def test_staged_routes_refuse_production_and_do_not_mount(self):
        with patch.dict(os.environ, {"APP_ENV": "production"}):
            with self.assertRaises(RuntimeError):
                self.api.create_isolated_admin_passkey_router(
                    session_factory=lambda: self.db, redis=self.redis, admin_ids=frozenset({42}),
                )
            response = await self.post("/begin", {"password": _PASSWORD})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.redis.items, {})

    async def test_requires_canonical_browser_valid_csrf_and_current_admin(self):
        for headers in (
            {"origin": "https://tradamind.com"},
            {"csrf": "different-csrf-token"},
            {"mode": "native"},
        ):
            response = await self.post("/begin", {"password": _PASSWORD}, **headers)
            self.assertEqual(response.status_code, 403)
        self.db.account["role"] = "user"
        response = await self.post("/begin", {"password": _PASSWORD})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.redis.items, {})

    async def test_finish_requires_same_session_and_verifies_password_again(self):
        finish = await self._begin()
        self.assertEqual((await self.post("/finish", finish, token=self.other_token)).status_code, 403)
        self.assertEqual((await self.post("/finish", dict(finish, password="wrong"))).status_code, 403)
        verification = SimpleNamespace(
            credential_id=b"fixture-id", credential_public_key=b"fixture-public", sign_count=2,
            credential_device_type=SimpleNamespace(value="single_device"), credential_backed_up=False,
        )
        with patch.object(self.enrollment, "verify_registration_response", return_value=verification):
            success = await self.post("/finish", finish)
            self.assertEqual(success.status_code, 200, success.text)
            self.assertEqual(success.json(), {"enrolled": True})
            self.assertEqual((await self.post("/finish", finish)).status_code, 403)
        self.assertEqual(self.db.credentials[b"fixture-id"]["user_id"], 42)
        self.assertEqual(self.db.commits, 2)

    async def test_session_revocation_prevents_finish_before_credential_work(self):
        finish = await self._begin()
        self.db.sessions["one-browser-session"]["revoked_at"] = datetime.now(timezone.utc)
        with patch.object(self.enrollment, "verify_registration_response") as verifier:
            self.assertEqual((await self.post("/finish", finish)).status_code, 403)
        verifier.assert_not_called()
        self.assertEqual(self.db.credentials, {})

    async def test_operator_page_stages_webauthn_without_external_requests(self):
        response = await self.client.get(_PATH + "/operator")
        self.assertEqual(response.status_code, 200)
        self.assertIn("navigator.credentials.create({publicKey})", response.text)
        self.assertIn("credential.toJSON()", response.text)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertIn("frame-ancestors 'none'", response.headers["content-security-policy"])
        self.assertNotIn("__CSP_NONCE__", response.text)
        with patch.dict(os.environ, {"APP_ENV": "production"}):
            self.assertEqual((await self.client.get(_PATH + "/operator")).status_code, 404)

    async def test_real_verifier_refuses_incomplete_response(self):
        finish = await self._begin()
        self.assertEqual((await self.post("/finish", finish)).status_code, 403)
        self.assertEqual(self.db.credentials, {})
        self.assertEqual(self.redis.items, {})
