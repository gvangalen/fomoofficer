"""Run a disposable passkey browser harness, never the main FOMO Officer app."""

import argparse
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from getpass import getpass
import ipaddress
import os
from pathlib import Path
import runpy
import secrets
from urllib.parse import urlparse
from uuid import uuid4

from backend.services.isolated_passkey_site import IsolatedPasskeySite


_LOGIN_HTML = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Disposable passkey test</title>
<h1>Disposable passkey test</h1>
<p>Enter the temporary test password only. Do not enter your FOMO Officer password.</p>
<form id="signin"><label>Temporary test password <input id="pw" type="password" maxlength="72" autocomplete="off" required></label>
<button type="submit">Open test operator</button></form>
<p id="status" role="status"></p>
<script nonce="__CSP_NONCE__">
document.getElementById("signin").addEventListener("submit", async event => {
  event.preventDefault();
  const field = document.getElementById("pw");
  const button = event.submitter;
  button.disabled = true;
  const password = field.value;
  field.value = "";
  try {
    const response = await fetch("/fixture/sign-in", {method:"POST", credentials:"same-origin",
      headers:{"Content-Type":"application/json"}, body:JSON.stringify({password}), redirect:"error", cache:"no-store"});
    if (!response.ok) throw Error();
    location.replace("/api/staging/admin-passkeys/operator");
  } catch {
    document.getElementById("status").textContent = "Could not open the disposable test operator.";
    button.disabled = false;
  }
});
</script></html>"""


def _validate_private_bind(value: str) -> str:
    ip = ipaddress.ip_address(value)
    zones = (
        "127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
        "100.64.0.0/10", "fc00::/7",
    )
    if not any(ip in ipaddress.ip_network(zone) for zone in zones):
        raise ValueError("The disposable harness may bind only to a chosen private address")
    return str(ip)


def create_disposable_app(*, site: IsolatedPasskeySite, pg_url: str, redis_url: str, password: str):
    """Owned test services only; create a random database schema and one synthetic admin."""
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.concurrency import run_in_threadpool
    from fastapi.responses import HTMLResponse, JSONResponse
    from redis.asyncio import Redis
    from sqlalchemy import text
    from sqlalchemy.engine import make_url
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from backend.api.isolated_admin_passkeys import _body, create_isolated_admin_passkey_router
    from backend.infrastructure.models import AuthRefreshSession, User
    from backend.utils.auth_utils import create_refresh_token, hash_password, hash_token, verify_password
    from backend.utils.rate_limit import SharedRateLimiter

    if os.getenv("FOMO_PASSKEY_DISPOSABLE_HARNESS") != "1":
        raise RuntimeError("Explicit disposable-harness opt-in is required")
    if os.getenv("APP_ENV") not in {"local", "staging"}:
        raise RuntimeError("The test harness is never available in production")
    pg = make_url(pg_url)
    red = urlparse(redis_url)
    if (pg.drivername, pg.host, pg.database) != ("postgresql+asyncpg", "127.0.0.1", "passkey_integration"):
        raise ValueError("Use a disposable local PostgreSQL database named passkey_integration")
    if (red.scheme, red.hostname, red.path) != ("redis", "127.0.0.1", "/15"):
        raise ValueError("Use the disposable local Redis instance and database 15")
    if not 16 <= len(password.encode("utf-8")) <= 72:
        raise ValueError("Choose a temporary fixture password between 16 and 72 bytes")
    if os.getenv("FOMO_PASSKEY_STAGE_ORIGIN") != site.origin:
        raise RuntimeError("Harness origin does not match the explicit staging setting")

    # A fresh database schema for every start. All password/API values are synthetic.
    schema = "fomo_passkey_iphone_" + uuid4().hex
    schema_sql = f'"{schema}"'
    migration = Path(__file__).resolve().parent / "migrations/2026_12_11_auth_admin_passkey_storage.py"
    admin_id = 1
    limiter = SharedRateLimiter(10, 300, "disposable-passkey-sign-in")
    password_hash = hash_password(password)
    engine = create_async_engine(pg, connect_args={
        "server_settings": {"search_path": schema, "application_name": schema},
    })
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    redis = Redis.from_url(redis_url)

    @asynccontextmanager
    async def lifespan(app):
        created = False
        try:
            if not await redis.ping():
                raise RuntimeError("Disposable Redis is unavailable")
            async with engine.begin() as conn:
                await conn.execute(text(f"CREATE SCHEMA {schema_sql}"))
            created = True
            async with engine.begin() as conn:
                await conn.run_sync(User.__table__.create)
                await conn.run_sync(AuthRefreshSession.__table__.create)
                raw = await conn.get_raw_connection()
                await raw.driver_connection.execute(runpy.run_path(str(migration))["SQL"])
            async with sessions.begin() as db:
                db.add(User(
                    id=admin_id, email=f"{schema}@example.test", is_active=True, role="admin",
                    password_hash=password_hash,
                ))
            yield
        finally:
            try:
                if created:
                    async with engine.begin() as conn:
                        await conn.execute(text(f"DROP SCHEMA {schema_sql} CASCADE"))
            finally:
                await redis.aclose()
                await engine.dispose()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.include_router(create_isolated_admin_passkey_router(
        session_factory=sessions, redis=redis, admin_ids=frozenset({admin_id}),
    ))

    def check_origin(request):
        if request.scope["scheme"] != "https" or f"https://{request.url.netloc}" != site.origin:
            raise HTTPException(404)

    @app.get("/", response_class=HTMLResponse)
    async def index(request: Request):
        check_origin(request)
        nonce = secrets.token_urlsafe(24)
        return HTMLResponse(_LOGIN_HTML.replace("__CSP_NONCE__", nonce), headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                f"default-src 'none'; script-src 'nonce-{nonce}'; connect-src 'self'; "
                "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
            ),
            "Referrer-Policy": "no-referrer",
        })

    @app.post("/fixture/sign-in")
    async def login(request: Request):
        check_origin(request)
        if request.headers.getlist("origin") != [site.origin]:
            raise HTTPException(403, "Disposable sign-in unavailable")
        await run_in_threadpool(limiter.check_rate_limit, "only-synthetic-admin")
        body = await _body(request, finish=False)
        try:
            verified = await run_in_threadpool(verify_password, body["password"], password_hash)
        except (ValueError, TypeError):
            verified = False
        if not verified:
            raise HTTPException(403, "Disposable sign-in unavailable")
        jti = uuid4().hex
        token = create_refresh_token({"sub": str(admin_id), "jti": jti, "role": "admin"})
        async with sessions.begin() as db:
            db.add(AuthRefreshSession(
                user_id=admin_id, jti=jti, token_hash=hash_token(token),
                expires_at=(datetime.now(timezone.utc) + timedelta(minutes=30)).replace(tzinfo=None),
            ))
        response = JSONResponse({"ok": True}, headers={"Cache-Control": "no-store"})
        for name, value in (("refresh_token", token), ("csrf_token", secrets.token_urlsafe(32))):
            response.set_cookie(name, value, max_age=1800, secure=True, httponly=name=="refresh_token", samesite="strict")
        return response

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True, help="Exact non-production https://test-name[:port]")
    parser.add_argument("--bind", default="127.0.0.1", help="Explicit private listen IP; never bind wildcard")
    parser.add_argument("--cert", type=Path, required=True, help="Existing trusted test-only TLS certificate")
    parser.add_argument("--key", type=Path, required=True, help="Existing test-only TLS private key")
    args = parser.parse_args()
    if os.getenv("APP_ENV") == "production" or os.getenv("FOMO_PASSKEY_DISPOSABLE_HARNESS") != "1":
        parser.error("Use a separate process with the disposable harness opt-in")
    site = IsolatedPasskeySite.from_origin(args.origin)
    bind = _validate_private_bind(args.bind)
    if not args.cert.is_file() or not args.key.is_file():
        parser.error("A test-only certificate and key are required")
    # Set before importing the auth helpers. A fresh key prevents any token from
    # another environment from being accepted, and is never persisted/shared.
    os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(48)
    os.environ["APP_ENV"] = "local"
    os.environ["FOMO_PASSKEY_STAGE_ORIGIN"] = site.origin
    os.environ["FOMO_PASSKEY_ISOLATED_STAGE"] = "1"
    temporary_password = os.getenv("FOMO_HARNESS_PASSWORD") or getpass("Temporary test password: ")
    app = create_disposable_app(
        site=site, pg_url=os.environ["FOMO_HARNESS_PG_DSN"],
        redis_url=os.environ["FOMO_HARNESS_REDIS_URL"], password=temporary_password,
    )
    import uvicorn
    uvicorn.run(
        app, host=bind, port=urlparse(site.origin).port or 443,
        ssl_certfile=str(args.cert), ssl_keyfile=str(args.key), access_log=False, proxy_headers=False,
    )


if __name__ == "__main__":
    main()
