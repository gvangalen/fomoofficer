"""Manually mount in an isolated test/staging ASGI app only; never in the main app."""

import json
import os
import secrets
from datetime import datetime, timezone
from hmac import compare_digest, digest as hmac_digest

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from webauthn.helpers.exceptions import WebAuthnException

from backend.infrastructure.repositories.admin_passkey_repository import AdminPasskeyRepository
from backend.services.admin_passkey_assertion import AdminPasskeyConfirmation
from backend.services.admin_passkey_challenges import (
    ChallengeContext,
    ChallengePurpose,
    PilotChallengeStore,
    PilotPolicy,
    PilotUnavailable,
)
from backend.services.admin_passkey_enrollment import AdminPasskeyEnrollment, EnrollmentIdentity
from backend.services.isolated_passkey_site import IsolatedPasskeySite
from backend.utils.auth_utils import decode_token, hash_token, verify_password
from backend.utils.rate_limit import SharedRateLimiter, client_ip


_BODY_LIMIT = 48_000
_TOKEN_LIMIT = 8_192
_COOKIE_NAME = "csrf_token"
_CSRF_HEADER = "x-csrf-token"
_LOCK_ACCOUNT = text("""
    SELECT id, role, is_active, email_verified_at, password_hash
    FROM users WHERE id = :user_id FOR UPDATE
""")
_LOCK_SESSION = text("""
    SELECT user_id, token_hash, expires_at, rotated_at, revoked_at
    FROM auth_refresh_sessions
    WHERE jti = :jti AND user_id = :user_id FOR UPDATE
""")


_OPERATOR_HTML = r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>FOMO Officer isolated passkey tester</title>
<h1>Isolated passkey enrollment</h1>
<p>Use only a designated synthetic admin in the isolated staging browser. No sign-in method is changed.</p>
<form id="enroll"><label>Current password <input id="password" type="password" autocomplete="current-password" maxlength="128" required></label>
<button id="submit" type="submit">Enroll a device</button>
<button id="confirm" type="submit">Confirm with enrolled device</button></form>
<p id="status" role="status" aria-live="polite"></p>
<script nonce="__CSP_NONCE__">
const form = document.getElementById("enroll");
const field = document.getElementById("password");
const submit = document.getElementById("submit");
const confirmButton = document.getElementById("confirm");
const statusLine = document.getElementById("status");
function readCsrf() {
  const values = document.cookie.split("; ").filter(entry => entry.startsWith("csrf_token="));
  if (values.length !== 1) throw Error("No browser session");
  return values[0].slice("csrf_token=".length);
}
function fromBase64Url(value) {
  const b64 = value.replace(/-/g, "+").replace(/_/g, "/");
  return Uint8Array.from(atob(b64.padEnd(Math.ceil(b64.length / 4) * 4, "=")), ch => ch.charCodeAt(0));
}
function toBase64Url(value) {
  return btoa(String.fromCharCode(...new Uint8Array(value)))
    .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function asPublicKey(options, confirm) {
  const method = confirm ? "parseRequestOptionsFromJSON" : "parseCreationOptionsFromJSON";
  if (typeof PublicKeyCredential[method] === "function") return PublicKeyCredential[method](options);
  const credentials = values => (values || []).map(x => ({...x, id: fromBase64Url(x.id)}));
  const result = {...options, challenge: fromBase64Url(options.challenge)};
  if (confirm) return {...result, allowCredentials: credentials(options.allowCredentials)};
  return {...result, user: {...options.user, id: fromBase64Url(options.user.id)},
    excludeCredentials: credentials(options.excludeCredentials)};
}
function credentialJson(credential, confirm) {
  if (typeof credential.toJSON === "function") return credential.toJSON();
  const response = credential.response;
  const data = {clientDataJSON: toBase64Url(response.clientDataJSON)};
  if (confirm) {
    data.authenticatorData = toBase64Url(response.authenticatorData);
    data.signature = toBase64Url(response.signature);
    data.userHandle = response.userHandle === null ? null : toBase64Url(response.userHandle);
  } else {
    data.attestationObject = toBase64Url(response.attestationObject);
    if (typeof response.getTransports === "function") data.transports = response.getTransports();
  }
  return {id: credential.id, rawId: toBase64Url(credential.rawId), type: credential.type,
    response: data, authenticatorAttachment: credential.authenticatorAttachment,
    clientExtensionResults: credential.getClientExtensionResults()};
}
async function post(action, csrf, body) {
  const response = await fetch("/api/staging/admin-passkeys/" + action, {
    method: "POST", credentials: "same-origin", redirect: "error", cache: "no-store",
    headers: {"Content-Type": "application/json", "X-CSRF-Token": csrf, "X-Tradamind-Client": "web"},
    body: JSON.stringify(body)
  });
  if (!response.ok) throw Error("Enrollment rejected");
  return response.json();
}
form.addEventListener("submit", async event => {
  event.preventDefault();
  if (submit.disabled) return;
  const confirm = event.submitter === confirmButton;
  submit.disabled = true;
  confirmButton.disabled = true;
  let password = field.value;
  field.value = "";
  try {
    if (!window.isSecureContext || !window.PublicKeyCredential || !navigator.credentials) {
      statusLine.textContent = "This test needs a browser with WebAuthn and trusted HTTPS.";
      return;
    }
    const csrf = readCsrf();
    statusLine.textContent = "Open your authenticator to continue.";
    const begun = await post(confirm ? "confirm-begin" : "begin", csrf, {password});
    const publicKey = asPublicKey(begun.options, confirm);
    const credential = confirm ? await navigator.credentials.get({publicKey}) : await navigator.credentials.create({publicKey});
    if (!credential) throw Error("No credential");
    const result = await post(confirm ? "confirm-finish" : "finish", csrf, {
      password, challenge_handle: begun.challenge_handle, credential: credentialJson(credential, confirm)
    });
    statusLine.textContent = result.confirmed ? "Passkey confirmed this synthetic staging check." : result.enrolled ? "Credential enrolled in isolated staging." : "Enrollment was not completed.";
  } catch {
    statusLine.textContent = "Enrollment was not completed. Check the synthetic account session and try again.";
  } finally {
    password = "";
    submit.disabled = false;
    confirmButton.disabled = false;
  }
});
</script></html>"""


def _stage_enabled() -> bool:
    return (
        os.getenv("APP_ENV") in {"local", "staging"}
        and os.getenv("FOMO_PASSKEY_ISOLATED_STAGE") == "1"
    )


def _denied() -> HTTPException:
    return HTTPException(403, "Passkey enrollment unavailable")


def _check_browser(request: Request, site: IsolatedPasskeySite) -> str:
    if not _stage_enabled() or os.getenv("FOMO_PASSKEY_STAGE_ORIGIN") != site.origin:
        raise HTTPException(404)
    if (
        f"{request.url.scheme}://{request.url.netloc}" != site.origin
        or request.headers.getlist("origin") != [site.origin]
        or request.headers.get("x-tradamind-client", "").lower() not in ("", "web")
    ):
        raise _denied()
    csrf = request.cookies.get(_COOKIE_NAME, "")
    supplied = request.headers.getlist(_CSRF_HEADER)
    if (
        not csrf or len(csrf) > 256 or len(supplied) != 1
        or not compare_digest(csrf.encode("utf-8"), supplied[0].encode("utf-8"))
    ):
        raise _denied()
    token = request.cookies.get("refresh_token")
    if not token or len(token) > _TOKEN_LIMIT:
        raise _denied()
    return token


async def _body(request: Request, *, finish: bool) -> dict:
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        raise HTTPException(415, "Expected JSON")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > _BODY_LIMIT:
            raise HTTPException(413, "Request too large")
        raw.extend(chunk)
    try:
        body = json.loads(raw)
    except (ValueError, RecursionError):
        raise HTTPException(400, "Invalid request") from None
    expected = {"password", "challenge_handle", "credential"} if finish else {"password"}
    if (
        not isinstance(body, dict) or set(body) != expected
        or not isinstance(body["password"], str) or not 1 <= len(body["password"]) <= 128
        or (finish and (
            not isinstance(body["challenge_handle"], str) or len(body["challenge_handle"]) != 32
            or not isinstance(body["credential"], dict)
        ))
    ):
        raise HTTPException(400, "Invalid request")
    return body


def _refresh_claims(token: str) -> tuple[int, str]:
    try:
        claims = decode_token(token)  # Rejects test/fixture token modes.
        if claims.get("type") != "refresh":
            raise ValueError
        user_id, jti = int(claims["sub"]), claims["jti"]
        if user_id <= 0 or not isinstance(jti, str) or not 1 <= len(jti) <= 128:
            raise ValueError
        return user_id, jti
    except (ValueError, TypeError, KeyError, OverflowError):
        raise _denied() from None


async def _locked_identity(db, *, user_id: int, jti: str, token: str, password: str, policy: PilotPolicy, purpose: ChallengePurpose):
    # Establish lock order account then refresh; use the same transaction for the final INSERT.
    account = (await db.execute(_LOCK_ACCOUNT, {"user_id": user_id})).mappings().one_or_none()
    if not account or not account["is_active"] or account["email_verified_at"] is None:
        raise _denied()
    policy.authorize(user_id=user_id, role=account["role"], origin=policy.origin)
    session = (await db.execute(_LOCK_SESSION, {"user_id": user_id, "jti": jti})).mappings().one_or_none()
    digest = hash_token(token)
    if (
        not session or session["user_id"] != user_id
        or not compare_digest(session["token_hash"], digest)
        or session["revoked_at"] is not None or session["rotated_at"] is not None
    ):
        raise _denied()
    now = datetime.now(timezone.utc)
    expiry = session["expires_at"]
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    if expiry <= now:
        raise _denied()
    try:
        verified = await run_in_threadpool(verify_password, password, account["password_hash"])
    except (ValueError, TypeError):
        verified = False
    if not verified:
        raise _denied()
    # Password resets and refresh revocations are separate transactions in
    # ordinary auth. Changing the password invalidates this exact ceremony
    # even before the old refresh row is revoked.
    binding = hmac_digest(
        token.encode("utf-8"),
        b"fomo-passkey-ceremony-v1:" + account["password_hash"].encode("utf-8"),
        "sha256",
    ).hex()
    return ChallengeContext(user_id, account["role"], policy.origin, binding, purpose)


def create_isolated_admin_passkey_router(*, session_factory, redis, admin_ids: frozenset[int]) -> APIRouter:
    """A deliberate test harness mount, with its own DB/Redis. No prod registration."""
    if not _stage_enabled() or not admin_ids or any(type(i) is not int or i <= 0 for i in admin_ids):
        raise RuntimeError("The isolated passkey pilot cannot be mounted")
    site = IsolatedPasskeySite.from_origin(os.getenv("FOMO_PASSKEY_STAGE_ORIGIN", ""))
    policy = PilotPolicy(enabled=True, admin_ids=admin_ids, origin=site.origin, rp_id=site.rp_id)
    challenges = PilotChallengeStore(redis, policy=policy)
    throttle = SharedRateLimiter(10, 300, "isolated-passkey-enrollment")
    router = APIRouter(prefix="/api/staging/admin-passkeys")

    async def enroll(request: Request, *, finish: bool, purpose: ChallengePurpose = "enroll"):
        token = _check_browser(request, site)
        await run_in_threadpool(throttle.check_rate_limit, f"ip:{client_ip(request)}")
        user_id, jti = _refresh_claims(token)
        await run_in_threadpool(throttle.check_rate_limit, f"user:{user_id}")
        body = await _body(request, finish=finish)
        try:
            async with session_factory() as db, db.begin():
                context = await _locked_identity(
                    db, user_id=user_id, jti=jti, token=token, password=body["password"], policy=policy, purpose=purpose,
                )
                storage = AdminPasskeyRepository(db)
                if purpose == "verify":
                    confirmation = AdminPasskeyConfirmation(challenges, storage)
                    if finish:
                        subject = await storage.get_subject_handle(user_id)
                        if subject is None:
                            raise _denied()
                        await confirmation.finish(
                            context, user_handle=subject,
                            challenge_handle=body["challenge_handle"], credential=body["credential"],
                        )
                        response = {"confirmed": True}
                    else:
                        options = await confirmation.begin(context)
                        response = {"challenge_handle": options.challenge_handle, "options": json.loads(options.options_json)}
                else:
                    subject = await storage.get_or_create_subject_handle(user_id)
                    identity = EnrollmentIdentity(
                        context, subject, "FOMO Officer admin", datetime.now(timezone.utc),
                    )
                    service = AdminPasskeyEnrollment(challenges, storage)
                    if finish:
                        await service.finish(identity, challenge_handle=body["challenge_handle"], credential=body["credential"])
                        response = {"enrolled": True}
                    else:
                        options = await service.begin(identity)
                        response = {"challenge_handle": options.challenge_handle, "options": json.loads(options.options_json)}
            # Transaction has committed before returning a success response.
            return response
        except (PilotUnavailable, WebAuthnException):
            raise _denied() from None
        except IntegrityError:
            raise HTTPException(409, "Passkey enrollment could not be completed") from None

    @router.get("/operator", response_class=HTMLResponse)
    async def operator(request: Request):
        if (not _stage_enabled() or os.getenv("FOMO_PASSKEY_STAGE_ORIGIN") != site.origin
                or f"{request.url.scheme}://{request.url.netloc}" != site.origin):
            raise HTTPException(404)
        nonce = secrets.token_urlsafe(24)
        return HTMLResponse(_OPERATOR_HTML.replace("__CSP_NONCE__", nonce), headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                f"default-src 'none'; script-src 'nonce-{nonce}'; connect-src 'self'; "
                "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
            ),
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
        })

    @router.post("/begin")
    async def begin(request: Request):
        return await enroll(request, finish=False)

    @router.post("/finish")
    async def finish(request: Request):
        return await enroll(request, finish=True)

    @router.post("/confirm-begin")
    async def confirm_begin(request: Request):
        return await enroll(request, finish=False, purpose="verify")

    @router.post("/confirm-finish")
    async def confirm_finish(request: Request):
        return await enroll(request, finish=True, purpose="verify")

    return router
