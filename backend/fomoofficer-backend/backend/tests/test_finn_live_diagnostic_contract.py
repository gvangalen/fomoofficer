"""Pure owner/recipient and encrypted evidence boundaries."""

import base64
import asyncio
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from backend.services.finn_live_diagnostic_contract import (
    eligible_owner, excluded_owner_ids, is_diagnostic_test_email, session_key,
)
from backend.services.finn_live_diagnostic_store import encrypt_event
from backend.services.finn_live_diagnostic_sdk import (
    DiagnosticCallBuffer, _safe_json, capture_calls, instrument_client,
)


def _recipient(monkeypatch):
    private = X25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_QA_PUBLIC_KEY", base64.b64encode(public).decode())
    return private


def _decrypt(private, record):
    envelope = json.loads(record)
    shared = private.exchange(X25519PublicKey.from_public_bytes(base64.b64decode(
        envelope["ephemeral_public_key"])))
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
               info=b"finn-live-diagnostic-v1").derive(shared)
    aad = (f"{envelope['run_id']}:{envelope['lease_id']}:"
           f"{envelope['sequence']}:{envelope['recipient_fingerprint']}").encode()
    return json.loads(AESGCM(key).decrypt(base64.b64decode(envelope["nonce"]),
                                       base64.b64decode(envelope["ciphertext"]), aad))


def test_owner_consent_requires_server_flags_verified_user_and_exclusion(monkeypatch):
    private = _recipient(monkeypatch)
    assert private is not None
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_EXCLUDED_OWNER_IDS", "5,6")
    monkeypatch.setenv("TRADAMIND_BUILD_COMMIT_SHA", "a" * 40)
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_UNTIL_UTC",
                       (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat())
    args = dict(owner_id=7, role="user", active=True, verified=True,
                email="ordinary@qa.example")
    assert eligible_owner(**args) is False
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_UNTIL_UTC",
                       (datetime.now(timezone.utc) + timedelta(hours=4)).isoformat())
    assert eligible_owner(**args) is False
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_ENABLED", "1")
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_UNTIL_UTC",
                       (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat())
    # No cohort-wide fallback, even under a valid activation.
    from backend.services import finn_live_diagnostic_contract as policy
    import hashlib
    monkeypatch.delenv("FINN_LIVE_DIAGNOSTIC_BOUND_OWNER_ID", raising=False)
    monkeypatch.setattr(policy, "QA_RECIPIENT_SHA256",
                        hashlib.sha256(policy.recipient_public_key()).hexdigest())
    monkeypatch.setattr(policy, "OWNER_EMAIL_SHA256", hashlib.sha256(args["email"].encode()).hexdigest())
    assert not eligible_owner(**args)
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_BOUND_OWNER_ID", "7")
    assert eligible_owner(**args) is True
    assert not eligible_owner(**{**args, "owner_id": 8})
    assert not eligible_owner(**{**args, "owner_id": True})
    for email in ("ordinary@example.com", "ordinary@sub.example.net",
                  "ordinary@EXAMPLE.ORG"):
        assert is_diagnostic_test_email(email) is True
        assert eligible_owner(**{**args, "email": email}) is False
    for email in ("ordinary@notexample.com", "ordinary@example.com.evil"):
        assert eligible_owner(**{**args, "email": email}) is False
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_BOUND_OWNER_ID", "5")
    assert eligible_owner(**{**args, "owner_id": 5}) is False
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_BOUND_OWNER_ID", "7")
    assert eligible_owner(**{**args, "email": "ordinary@real.invalid-site.com"}) is False
    assert eligible_owner(**{**args, "role": "admin"}) is False
    assert eligible_owner(**{**args, "verified": False}) is False
    assert eligible_owner(**{**args, "active": False}) is False
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_EXCLUDED_OWNER_IDS", "5, 6")
    assert excluded_owner_ids() is None
    assert eligible_owner(**args) is False


@pytest.mark.parametrize("address", [
    "owner@example", "owner@sub.example", "owner@invalid", "owner@sub.invalid",
    "owner@test", "owner@deep.sub.test", "Owner@EXAMPLE.COM",
    "owner+tag@example.net", "owner@deep.sub.example.org",
])
def test_diagnostic_reserved_email_accepts_exact_namespaces(address):
    assert is_diagnostic_test_email(address) is True


@pytest.mark.parametrize("address", [
    "owner@notexample.com", "owner@fooexample.com", "owner@example.com.evil",
    "owner@example.co", "owner@foo.test.evil", "owner@-example.com",
    "owner@example..com", "owner@.example.com", "owner@example.com.",
    "owner@@example.com", "@example.com", "owner@", "owner @example.com",
    " owner@example.com", "owner@example.com ", "owner@foo_example.com",
    "owner@exampⅼe.com", "öwner@example.com", "owner@ｅxample.com",
    "owner@ordinary.com", "owner@com", None, 7,
])
def test_diagnostic_reserved_email_rejects_malformed_and_spoofs(address):
    assert is_diagnostic_test_email(address) is False


def test_session_key_rejects_missing_identity():
    assert session_key(7, "sid") == session_key(7, "sid")
    assert session_key(7, "sid") == session_key(7, "another-sid")
    assert session_key(7, "sid") != session_key(8, "sid")
    assert "sid" not in session_key(7, "sid")
    with pytest.raises(ValueError):
        session_key(0, "sid")
    with pytest.raises(ValueError):
        session_key(7, "")


def test_denied_own_consent_reason_preserves_gate_and_private_values(monkeypatch):
    from fastapi import HTTPException, Request
    from backend.api import finn_live_diagnostic_api as api

    request = Request({"type": "http", "headers": [(b"authorization", b"Bearer private-token")]})
    monkeypatch.setattr(api, "decode_token", lambda _token: {
        "type": "access", "sub": "7", "role": "user", "sid": "private-sid"})
    calls = []

    async def denied(**kwargs):
        calls.append(("guard", kwargs))
        return False

    async def reason(**kwargs):
        calls.append(("reason", kwargs))
        return "CAPTURE_INACTIVE"

    monkeypatch.setattr(api, "session_active", denied)
    monkeypatch.setattr(api, "consent_denial_reason", reason)
    with pytest.raises(HTTPException) as raised:
        asyncio.run(api._owner(request, {"id": 7, "role": "user"}, None,
                               consent_reason=True))
    assert raised.value.status_code == 403
    assert raised.value.detail == {"code": "diagnostic_consent_denied",
                                   "reason": "CAPTURE_INACTIVE"}
    assert [name for name, _ in calls] == ["guard", "reason"]
    assert "private-sid" not in json.dumps(raised.value.detail)
    calls.clear()
    with pytest.raises(HTTPException) as old:
        asyncio.run(api._owner(request, {"id": 7, "role": "user"}, None))
    assert old.value.status_code == 403
    assert old.value.detail == "Diagnostic session unavailable"
    assert [name for name, _ in calls] == ["guard"]

    async def broken_reason(**_kwargs):
        raise RuntimeError("synthetic private diagnostic failure")

    monkeypatch.setattr(api, "consent_denial_reason", broken_reason)
    with pytest.raises(HTTPException) as unavailable:
        asyncio.run(api._owner(request, {"id": 7, "role": "user"}, None,
                               consent_reason=True))
    assert unavailable.value.detail == {"code": "diagnostic_consent_denied",
                                        "reason": "SESSION_UNAVAILABLE"}
    assert "synthetic private" not in json.dumps(unavailable.value.detail)
    with pytest.raises(HTTPException) as claims:
        asyncio.run(api._owner(request, {"id": 7, "role": "admin"}, None,
                               consent_reason=True))
    assert claims.value.status_code == 403
    assert claims.value.detail == {"code": "diagnostic_consent_denied",
                                   "reason": "OWNER_CLAIMS_UNAVAILABLE"}
    with pytest.raises(HTTPException) as old_claims:
        asyncio.run(api._owner(request, {"id": 7, "role": "admin"}, None))
    assert old_claims.value.status_code == 403
    assert old_claims.value.detail == "Diagnostic owner unavailable"


def test_accepted_own_consent_does_not_run_reason_diagnostic(monkeypatch):
    from fastapi import Request
    from backend.api import finn_live_diagnostic_api as api

    request = Request({"type": "http", "headers": [(b"authorization", b"Bearer private-token")]})
    monkeypatch.setattr(api, "decode_token", lambda _token: {
        "type": "access", "sub": "7", "role": "user", "sid": "own-sid"})

    async def active(**_kwargs):
        return True

    async def forbidden_reason(**_kwargs):
        pytest.fail("accepted consent must not issue a diagnostic query")

    class Result:
        def scalar_one_or_none(self):
            return SimpleNamespace(role="user", is_active=True,
                                   email_verified_at=datetime.now(timezone.utc),
                                   email="owner@diagnostic.test", email_verification_blocked_at=None, deletion_requested_at=None)

    class DB:
        async def execute(self, _query):
            return Result()

    monkeypatch.setattr(api, "session_active", active)
    monkeypatch.setattr(api, "consent_denial_reason", forbidden_reason)
    monkeypatch.setattr(api, "eligible_owner", lambda **_kwargs: True)
    assert asyncio.run(api._owner(request, {"id": 7, "role": "user"}, DB(),
                                  consent_reason=True)) == (7, "own-sid")


def test_consent_token_failures_and_late_owner_race_stay_closed(monkeypatch):
    from fastapi import HTTPException, Request
    from backend.api import finn_live_diagnostic_api as api

    no_token = Request({"type": "http", "headers": []})
    with pytest.raises(HTTPException) as missing:
        api._ordinary_sid(no_token, 7, consent_reason=True)
    assert missing.value.status_code == 403
    assert missing.value.detail == {"code": "diagnostic_consent_denied",
                                    "reason": "SESSION_UNAVAILABLE"}

    bearer = Request({"type": "http", "headers": [(b"authorization", b"Bearer malformed-token")]})
    with pytest.raises(HTTPException) as malformed:
        api._ordinary_sid(bearer, 7, consent_reason=True)
    assert malformed.value.status_code == 403
    assert malformed.value.detail == missing.value.detail
    monkeypatch.setattr(api, "decode_token", lambda _token: {
        "type": "access", "sub": "7", "role": "user"})
    with pytest.raises(HTTPException) as no_sid:
        api._ordinary_sid(bearer, 7, consent_reason=True)
    assert no_sid.value.status_code == 403
    assert no_sid.value.detail == missing.value.detail
    monkeypatch.setattr(api, "decode_token", lambda _token: {
        "type": "access", "sub": "8", "role": "user", "sid": "foreign-sid"})
    with pytest.raises(HTTPException) as foreign:
        api._ordinary_sid(bearer, 7, consent_reason=True)
    assert foreign.value.status_code == 403
    assert foreign.value.detail == missing.value.detail

    monkeypatch.setattr(api, "decode_token", lambda _token: {
        "type": "access", "sub": "7", "role": "user", "sid": "own-sid"})

    async def active(**_kwargs):
        return True

    class Gone:
        def scalar_one_or_none(self):
            return None

    class DB:
        async def execute(self, _query):
            return Gone()

    monkeypatch.setattr(api, "session_active", active)
    with pytest.raises(HTTPException) as raced:
        asyncio.run(api._owner(bearer, {"id": 7, "role": "user"}, DB(),
                               consent_reason=True))
    assert raced.value.status_code == 404
    assert raced.value.detail == {"code": "diagnostic_consent_denied",
                                  "reason": "OWNER_NOT_ELIGIBLE"}
    with pytest.raises(HTTPException) as old:
        asyncio.run(api._owner(bearer, {"id": 7, "role": "user"}, DB()))
    assert old.value.status_code == 404
    assert old.value.detail == "Diagnostic unavailable"


def test_consent_denial_reason_requires_valid_persisted_owner_before_config(monkeypatch):
    from backend.infrastructure import database
    from backend.services import finn_live_diagnostic_contract as contract
    from backend.services import finn_live_diagnostic_store as store

    row = SimpleNamespace(user_id=7, revoked_at=None, rotated_at=None,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=5),
        role="user", is_active=True, email_verified_at=datetime.now(timezone.utc),
        email="private-owner@diagnostic.test", email_verification_blocked_at=None, deletion_requested_at=None)

    class Result:
        def one_or_none(self):
            return row

    class Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            pass

        async def execute(self, _query):
            return Result()

    monkeypatch.setattr(database, "async_session_factory", Session)
    monkeypatch.setattr(store, "enabled", lambda: False)
    monkeypatch.setattr(contract, "activation_seconds", lambda: 0)
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "CAPTURE_INACTIVE"
    row.revoked_at = datetime.now(timezone.utc)
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "SESSION_UNAVAILABLE"
    row.revoked_at = None
    row.email = "private-owner@ordinary.com"
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "OWNER_TEST_DOMAIN_UNAVAILABLE"
    row.email = "private-owner@example.com"
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "CAPTURE_INACTIVE"
    row.email = "private-owner@notexample.com"
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "OWNER_TEST_DOMAIN_UNAVAILABLE"
    row.email = "private-owner@diagnostic.test"
    row.email_verified_at = None
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "OWNER_ACCOUNT_UNAVAILABLE"
    row.email_verified_at = datetime.now(timezone.utc)
    row.is_active = False
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "OWNER_ACCOUNT_UNAVAILABLE"
    row.is_active = True
    row.user_id = 8
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "SESSION_UNAVAILABLE"
    row.user_id = 7
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="")) == "SESSION_UNAVAILABLE"
    monkeypatch.setattr(store, "enabled", lambda: True)
    monkeypatch.setattr(contract, "activation_seconds", lambda: 120)
    monkeypatch.setattr(contract, "recipient_public_key", lambda: None)
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "CAPTURE_CONFIG_UNAVAILABLE"
    monkeypatch.setattr(contract, "recipient_public_key", lambda: b"synthetic-public-key")
    monkeypatch.setattr(contract, "source_sha", lambda: "a" * 40)
    monkeypatch.setattr(contract, "excluded_owner_ids", lambda: {7})
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "OWNER_RESERVED"
    monkeypatch.setattr(contract, "excluded_owner_ids", lambda: None)
    assert asyncio.run(store.consent_denial_reason(owner_id=7, session_id="own-sid")) == "CAPTURE_CONFIG_UNAVAILABLE"


def test_diagnostic_routes_use_actual_app_cookie_csrf_middleware():
    from fastapi.testclient import TestClient
    from backend.main import app

    path = "/api/assistant/v2/live-diagnostic/consent"
    client = TestClient(app)
    cross_origin = {"Origin": "https://untrusted.example"}
    missing = client.post(path, headers=cross_origin,
                          cookies={"access_token": "synthetic-invalid-token"})
    mismatch = client.post(path, headers={**cross_origin, "X-CSRF-Token": "wrong"},
                           cookies={"access_token": "synthetic-invalid-token",
                                    "csrf_token": "synthetic-csrf"})
    matched = client.post(path, headers={**cross_origin, "X-CSRF-Token": "synthetic-csrf"},
                          cookies={"access_token": "synthetic-invalid-token",
                                   "csrf_token": "synthetic-csrf"})
    bearer = client.post(path, headers={**cross_origin,
                                       "Authorization": "Bearer synthetic-invalid-token"})
    assert missing.status_code == mismatch.status_code == 403
    assert matched.status_code == bearer.status_code == 401


def test_encrypted_record_round_trip_and_context_tamper(monkeypatch):
    private = _recipient(monkeypatch)
    event = {"kind": "sdk_request", "input": [{"role": "user", "content": "own test"}]}
    record = encrypt_event(event, run_id="run-opaque", lease_id="lease-opaque", sequence=1)
    assert "own test" not in record
    assert _decrypt(private, record) == event
    envelope = json.loads(record)
    envelope["sequence"] = 2
    with pytest.raises(Exception):
        _decrypt(private, json.dumps(envelope))


def test_auth_sid_is_excluded_but_chat_session_id_remains(monkeypatch):
    private = _recipient(monkeypatch)
    auth_sid = "private-auth-sid-synthetic"
    chat_session_id = "ordinary-chat-session-synthetic"
    event = {"kind": "api_entry", "submitted": {"session_id": chat_session_id}}
    encrypted = encrypt_event(event, run_id="run-opaque", lease_id="lease-opaque",
                              sequence=1, forbidden_values=(auth_sid,))
    assert _decrypt(private, encrypted)["submitted"]["session_id"] == chat_session_id
    assert auth_sid not in encrypted
    with pytest.raises(ValueError):
        encrypt_event({"text": auth_sid}, run_id="run-opaque", lease_id="lease-opaque",
                      sequence=2, forbidden_values=(auth_sid,))


def test_nonfinite_and_oversize_plaintext_rejected(monkeypatch):
    _recipient(monkeypatch)
    with pytest.raises(ValueError):
        encrypt_event({"x": float("nan")}, run_id="run", lease_id="lease", sequence=1)
    with pytest.raises(ValueError):
        encrypt_event({"x": "x" * (512 * 1024)}, run_id="run", lease_id="lease", sequence=1)


def test_sdk_wrapper_forwards_exact_payload_clone_and_original_result():
    class Response:
        id = "resp-1"
        status = "completed"
        output_text = "Visible answer"
        output = ()
        incomplete_details = None

    class Responses:
        def __init__(self):
            self.calls = []

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return answer

    class Client:
        def __init__(self):
            self.responses = Responses()

        def with_options(self, **_kwargs):
            return self

    answer = Response()
    raw = Client()
    wrapped = instrument_client(raw, asynchronous=True)
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    payload = {"model": "gpt-6-luna", "instructions": "Visible instruction",
               "input": [{"role": "user", "content": "own question"}], "store": False}
    async def perform():
        with capture_calls(buffer):
            return await wrapped.with_options(timeout=3).responses.create(**payload)
    actual = asyncio.run(perform())
    assert actual is answer
    assert len(raw.responses.calls) == 1
    assert raw.responses.calls[0] == payload
    assert buffer.incomplete is None
    assert [event["kind"] for event in buffer.events] == ["sdk_request", "sdk_response"]
    assert buffer.events[0]["request"] == payload
    payload["input"][0]["content"] = "mutated later"
    assert buffer.events[0]["request"]["input"][0]["content"] == "own question"


def test_sdk_wrapper_preserves_exception_once_even_when_capture_is_incomplete():
    marker = RuntimeError("original")

    class Responses:
        calls = 0

        async def create(self, **_kwargs):
            self.calls += 1
            raise marker

    class Client:
        responses = Responses()

        def with_options(self, **_kwargs):
            return self

    wrapped = instrument_client(Client(), asynchronous=True)
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    async def perform():
        with capture_calls(buffer):
            return await wrapped.responses.create(model="model", input=[{"authorization": "secret"}])
    with pytest.raises(RuntimeError) as raised:
        asyncio.run(perform())
    assert raised.value is marker
    assert wrapped._inner.responses.calls == 1
    assert buffer.incomplete == "capture_incomplete"


def test_opaque_reasoning_is_omitted_but_original_next_round_is_forwarded():
    hidden = "HIDDEN_PROVIDER_REASONING_SENTINEL"

    class Response:
        id = "resp"
        status = "completed"
        output_text = "Visible"
        output = ()
        incomplete_details = None

    class Responses:
        def __init__(self):
            self.calls = []

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return Response()

    class Client:
        def __init__(self):
            self.responses = Responses()

        def with_options(self, **_kwargs):
            return self

    raw = Client()
    wrapped = instrument_client(raw, asynchronous=True)
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    input_rows = [{"type": "function_call_output", "call_id": "c", "output": "read result"},
                  {"type": "reasoning", "encrypted_content": hidden}]

    async def perform():
        with capture_calls(buffer):
            await wrapped.responses.create(model="model", input=input_rows)
    asyncio.run(perform())
    assert raw.responses.calls[0]["input"] is input_rows
    assert raw.responses.calls[0]["input"][1]["encrypted_content"] == hidden
    assert buffer.incomplete is None
    assert buffer.events[0]["request"]["input"][0] == input_rows[0]
    assert buffer.events[0]["request"]["input"][1] == {
        "type": "reasoning", "omitted": "opaque_provider_context"}
    assert hidden not in json.dumps(buffer.events)


def test_sync_selector_capture_is_in_memory_only():
    answer = object()

    class Responses:
        calls = 0

        def create(self, **_kwargs):
            self.calls += 1
            return answer

    class Client:
        responses = Responses()

        def with_options(self, **_kwargs):
            return self

    wrapped = instrument_client(Client(), asynchronous=False)
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    with capture_calls(buffer):
        assert wrapped.with_options(timeout=3).responses.create(model="model", input="hi") is answer
    assert wrapped._inner.responses.calls == 1
    assert buffer.incomplete is None
    assert buffer.call_count == 1


def test_opaque_sdk_reasoning_object_keeps_visible_input_order():
    class OpaqueReasoning:
        type = "reasoning"
        encrypted_content = "hidden-synthetic-provider-state"

    items = [{"role": "user", "content": "visible"}, OpaqueReasoning(),
             {"type": "function_call_output", "call_id": "c", "output": "result"}]
    captured = _safe_json({"input": items})
    assert captured["input"] == [
        items[0], {"type": "reasoning", "omitted": "opaque_provider_context"}, items[2],
    ]
    assert items[1].encrypted_content == "hidden-synthetic-provider-state"
    assert "hidden-synthetic-provider-state" not in json.dumps(captured)


def test_secret_scanner_uses_real_token_boundaries():
    assert _safe_json({"label": "risk-adjusted-return-comparison"}) == {
        "label": "risk-adjusted-return-comparison"}
    for synthetic in ("sk-abcdefghijklmnopqrstu", "Bearer abcdefghijklmnopqrst",
                      "eyJabcdefghijk.abcdefghijk.abcdefghijk"):
        with pytest.raises(ValueError):
            _safe_json({"label": synthetic})


def test_nested_credential_keys_fail_capture_without_changing_provider_input():
    secret_value = "synthetic-private-value"
    for key in ("access_token", "refresh_token", "password", "client_secret",
                "AccessToken", "REFRESH-TOKEN", "ClientSecret", "api-key",
                "secret_phrase", "private_credential_blob", "password_reset_code",
                "client_secret_value", "authorization_header", "password_hash",
                "refresh_token_hash", "api_key_hint", "auth_header",
                "httpAuthorization", "session_cookie", "otp_code", "auth"):
        nested = {"context": {"extra": {key: secret_value}},
                  "history": [{"role": "user", "metadata": {key: secret_value}}],
                  "tool_result": {"results": [{key: secret_value}]}}
        with pytest.raises(ValueError):
            _safe_json(nested)
    assert _safe_json({"session_id": "ordinary-chat", "token_count": 14,
                       "max_output_tokens": 1000}) == {
                           "session_id": "ordinary-chat", "token_count": 14,
                           "max_output_tokens": 1000,
                       }

    class Responses:
        calls = []

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return type("Response", (), {"id": "r", "status": "completed",
                                          "output_text": "public answer", "output": (),
                                          "incomplete_details": None})()

    class Client:
        responses = Responses()

        def with_options(self, **_kwargs):
            return self

    raw = Client()
    wrapped = instrument_client(raw, asynchronous=True)
    payload = {"model": "model", "input": [{"role": "user", "content": "question",
                                            "metadata": {"access_token": secret_value}}]}
    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")

    async def perform():
        with capture_calls(buffer):
            return await wrapped.responses.create(**payload)

    answer = asyncio.run(perform())
    assert answer.output_text == "public answer"
    assert raw.responses.calls == [payload]
    assert buffer.incomplete == "capture_incomplete"
    assert secret_value not in json.dumps(buffer.events)


def test_string_encoded_tool_arguments_and_outputs_reject_private_assignments():
    wrapped = '{"access_token":"synthetic-value"}'
    for _ in range(5):
        wrapped = json.dumps(wrapped)
    for text in (
        '{"access_token":"synthetic-value"}',
        '{"result":{"client_secret":"synthetic-value"}}',
        '{"REFRESH-TOKEN":"synthetic-value"}',
        json.dumps('{"access_token":"synthetic-value"}'),
        wrapped,
        json.dumps({"message": json.dumps({"access_token": "synthetic-value"})}),
        json.dumps({"result": {"client_secret_value": "synthetic-value"}}),
        'malformed {"password":"synthetic-value"',
        'foo {\\"access_token\\":\\"synthetic-value\\"}',
        'Authorization\\": \\"synthetic-value\\"',
        'foo {' + '\\' * 9 + '"access_token' + '\\' * 9 + '": "synthetic-value"}',
        'opaque clientSecret: synthetic-value',
    ):
        with pytest.raises(ValueError):
            _safe_json({"function_call": {"arguments": text}})
        with pytest.raises(ValueError):
            _safe_json({"tool_result": {"output": text}})
    safe = '{"session_id":"ordinary-chat","max_output_tokens":1000,"token_count":8}'
    assert _safe_json({"arguments": safe})["arguments"] == safe
    deeply_wrapped = safe
    for _ in range(10):
        deeply_wrapped = json.dumps(deeply_wrapped)
    with pytest.raises(ValueError):
        _safe_json({"arguments": deeply_wrapped})
    bounded_many_nodes = json.dumps(["safe"] * 17000)
    assert len(bounded_many_nodes.encode("utf-8")) < 512 * 1024
    assert _safe_json({"arguments": bounded_many_nodes})["arguments"] == bounded_many_nodes
    work_exhaustion = json.dumps("x" * 400000)
    for _ in range(5):
        work_exhaustion = json.dumps(work_exhaustion)
    assert len(work_exhaustion.encode("utf-8")) < 512 * 1024
    with pytest.raises(ValueError, match="diagnostic_nested_json_over_budget"):
        _safe_json({"arguments": work_exhaustion})
    benign_nested = {"session_id": "ordinary-chat", "token_count": 8}
    for _ in range(24):
        benign_nested = {"rows": [benign_nested]}
    assert _safe_json({"arguments": json.dumps(benign_nested)})["arguments"] == json.dumps(benign_nested)


def test_byte_bounded_capture_keeps_depth_event_and_aggregate_limits():
    near_limit = "x" * (480 * 1024)
    assert _safe_json({"input": near_limit})["input"] == near_limit
    nested = "safe"
    for _ in range(65):
        nested = [nested]
    with pytest.raises(ValueError, match="diagnostic_nested_json_over_budget"):
        _safe_json({"arguments": json.dumps(nested)})

    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    for _ in range(8):
        buffer.request({"model": "synthetic", "input": "x" * (300 * 1024)})
    assert buffer.incomplete == "capture_incomplete"
    assert buffer.incomplete_stage == "sdk_request"
    assert buffer.incomplete_class == "buffer_byte_budget"
    assert buffer.byte_count <= 2 * 1024 * 1024


def test_export_requires_exact_lease_owner_run_source_and_recipient(monkeypatch):
    from backend.services import finn_live_diagnostic_store as store

    owner = 7
    sid = "synthetic-auth-sid"
    lease = "a" * 32
    run_id = "finn-v2-run-" + "b" * 32
    conversation = "finn-v2-conv-" + "c" * 32
    sha = "d" * 40
    _recipient(monkeypatch)
    fp = store.recipient_fingerprint()
    record = store.encrypt_event({"kind": "api_entry", "submitted": {"session_id": "chat"}},
                                 run_id=run_id, lease_id=lease, sequence=1)
    record = record.encode()
    data = {
        store._index_key(lease): json.dumps({"owner_id": owner, "session_id": sid,
            "lease_id": lease, "source_sha": sha, "recipient_fingerprint": fp}).encode(),
        store._lease_state_key(lease): json.dumps({"owner_id": owner, "session_id": sid,
            "lease_id": lease, "source_sha": sha, "recipient_fingerprint": fp,
            "conversation_id": conversation, "run_ids": [run_id],
            "owner_window_max_runs": 3, "stopped": True}).encode(),
        store._run_key(run_id): json.dumps({"owner_id": owner, "session_id": sid,
            "lease_id": lease, "run_id": run_id, "conversation_id": conversation,
            "source_sha": sha, "recipient_fingerprint": fp,
            "capture_status": "complete", "receipt_count": 1,
            "api_entry_count": 1, "summary_count": 1}).encode(),
    }

    class Redis:
        async def get(self, key):
            return data.get(key)

        async def lrange(self, key, _start, _stop):
            return [record] if key == store._events_key(run_id) else []

    monkeypatch.setattr(store, "_redis", lambda: Redis())
    monkeypatch.setattr(store, "enabled", lambda: True)
    monkeypatch.setattr(store, "source_sha", lambda: sha)
    monkeypatch.setattr(store, "recipient_fingerprint", lambda: fp)

    async def active(**kwargs):
        return kwargs == {"owner_id": owner, "session_id": sid}

    monkeypatch.setattr(store, "session_active", active)
    export_args = dict(lease_ref=lease, expected_source_sha=sha,
                       expected_recipient_fingerprint=fp)
    # The historical fixture used an archived, stopped consent. It must now be denied.
    state_key = store._lease_state_key(lease)
    with pytest.raises(ValueError, match="diagnostic_export_lease_invalid"):
        asyncio.run(store.export_snapshot(**export_args))
    # Keep the original synthetic two-turn regression independently of the
    # currently deployed consent manifest. A third turn must still be denied.
    from backend.services import finn_live_diagnostic_contract as policy
    monkeypatch.setattr(policy, "CONSENT_SERIES", (("first", "second"),))
    active = {**json.loads(data[state_key]), "stopped": False}
    for invalid in (active, {**active, "series_index": True}, {**active, "series_index": 4},
                    {**active, "series_index": 0, "run_ids": ["one", "two", "three"]}):
        data[state_key] = data[store.session_key(owner, sid)] = json.dumps(invalid).encode()
        with pytest.raises(ValueError, match="diagnostic_export_lease_invalid"):
            asyncio.run(store.export_snapshot(**export_args))
    open_state = json.dumps({**active, "series_index": 0}).encode()
    data[state_key] = data[store.session_key(owner, sid)] = open_state
    snapshot = asyncio.run(store.export_snapshot(
        lease_ref=lease, expected_source_sha=sha,
        expected_recipient_fingerprint=fp,
    ))
    assert snapshot["lease_reference"] == lease
    assert snapshot["run_count"] == snapshot["event_count"] == 1
    assert snapshot["capture_status"] == "complete"
    assert snapshot["runs"][0]["ciphertext_records"] == [record.decode()]
    assert sid not in json.dumps(snapshot)
    assert "owner_id" not in json.dumps(snapshot)
    for extra in ({"plaintext": "synthetic"}, {"version": True}, {"nonce": "bad"},
                  {"ephemeral_public_key": "AA=="}, {"sequence": -1}, {"sequence": True},
                  {"ciphertext": "invalid!"}, {"sequence": 2**64}):
        with monkeypatch.context() as m:
            async def altered(*_):
                return [json.dumps({**json.loads(record), **extra}, separators=(",", ":")).encode()]
            m.setattr(Redis, "lrange", altered)
            with pytest.raises(ValueError, match="diagnostic_export_record_invalid"):
                asyncio.run(store.export_snapshot(**export_args))

    with monkeypatch.context() as m:
        async def stopped(*_):
            data[state_key] = json.dumps({**json.loads(open_state), "stopped": True}).encode()
            return [record]
        m.setattr(Redis, "lrange", stopped)
        with pytest.raises(ValueError, match="diagnostic_export_owner_unavailable"):
            asyncio.run(store.export_snapshot(**export_args))
        data[state_key] = open_state
    data[store._run_key(run_id)] = json.dumps({**json.loads(data[store._run_key(run_id)]),
                                               "receipt_count": 0}).encode()
    no_receipt = asyncio.run(store.export_snapshot(
        lease_ref=lease, expected_source_sha=sha,
        expected_recipient_fingerprint=fp,
    ))
    assert no_receipt["capture_status"] == "incomplete"
    assert no_receipt["runs"][0]["capture_status"] == "incomplete"
    data[store._run_key(run_id)] = json.dumps({**json.loads(data[store._run_key(run_id)]),
                                               "receipt_count": 1,
                                               "api_entry_count": 0}).encode()
    entry_failed_after_claim = asyncio.run(store.export_snapshot(
        lease_ref=lease, expected_source_sha=sha,
        expected_recipient_fingerprint=fp,
    ))
    assert entry_failed_after_claim["capture_status"] == "incomplete"
    with pytest.raises(ValueError):
        asyncio.run(store.export_snapshot(
            lease_ref=lease, expected_source_sha="f" * 40,
            expected_recipient_fingerprint=fp,
        ))
    data[store._run_key(run_id)] = json.dumps({**json.loads(data[store._run_key(run_id)]),
                                               "owner_id": owner + 1}).encode()
    with pytest.raises(ValueError):
        asyncio.run(store.export_snapshot(
            lease_ref=lease, expected_source_sha=sha,
            expected_recipient_fingerprint=fp,
        ))


def test_worker_store_failure_keeps_capture_incomplete_without_retrying_provider(monkeypatch):
    from backend.services import finn_live_diagnostic_store as store
    from backend.services.finn_live_diagnostic_worker import flush_buffer

    buffer = DiagnosticCallBuffer(7, "conv", "run", "lease")
    buffer.events.append({"kind": "sdk_request", "call_index": 1,
                          "request": {"model": "model", "input": "question"}})
    buffer.call_count = 1
    seen = []

    async def append(event, **_kwargs):
        seen.append(event["kind"])
        if event["kind"] == "sdk_request":
            raise RuntimeError("synthetic store fault")
        assert event["status"] == "incomplete"
        assert event["reason"] == "capture_store_incomplete"
        return True

    async def finalize(**kwargs):
        assert kwargs["complete"] is False
        seen.append("finalized_incomplete")

    monkeypatch.setattr(store, "append_event", append)
    monkeypatch.setattr(store, "finalize_run", finalize)
    asyncio.run(flush_buffer(buffer, lifecycle_done=True))
    assert seen == ["sdk_request", "capture_summary", "finalized_incomplete"]


def test_zero_sdk_calls_do_not_claim_model_was_not_invoked(monkeypatch):
    from backend.services import finn_live_diagnostic_store as store
    from backend.services.finn_live_diagnostic_worker import flush_buffer

    seen = []

    async def append(event, **_kwargs):
        seen.append(event)
        return True

    async def finalize(**kwargs):
        assert kwargs["complete"] is False

    monkeypatch.setattr(store, "append_event", append)
    monkeypatch.setattr(store, "finalize_run", finalize)
    asyncio.run(flush_buffer(DiagnosticCallBuffer(7, "conv", "run", "lease"),
                              lifecycle_done=True))
    assert len(seen) == 1
    assert seen[0]["kind"] == "capture_summary"
    assert seen[0]["reason"] == "model_invocation_unverified"
