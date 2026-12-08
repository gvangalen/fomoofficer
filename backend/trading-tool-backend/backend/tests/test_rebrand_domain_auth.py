import asyncio
from types import SimpleNamespace

from starlette.requests import Request

from backend.api import auth_api
from backend.main import _is_trusted_same_origin_request


def _request(host: str, headers: dict[str, str] | None = None) -> Request:
    raw_headers = [(b"host", host.encode())]
    raw_headers.extend((key.lower().encode(), value.encode()) for key, value in (headers or {}).items())
    return Request({"type": "http", "scheme": "https", "method": "POST", "path": "/api/auth/login", "headers": raw_headers})


def test_cookie_domain_follows_exact_registered_host(monkeypatch):
    monkeypatch.setattr(auth_api, "is_prod_https", True)
    assert auth_api._cookie_settings_for(_request("fomoofficer.com"))["domain"] == ".fomoofficer.com"
    assert auth_api._cookie_settings_for(_request("www.tradamind.com"))["domain"] == ".tradamind.com"
    assert auth_api._cookie_settings_for(_request("notfomoofficer.com"))["domain"] is None


def test_same_site_header_cannot_override_foreign_origin():
    request = _request(
        "fomoofficer.com",
        {"origin": "https://evil.fomoofficer.com", "sec-fetch-site": "same-site"},
    )
    assert not _is_trusted_same_origin_request(request)
    assert _is_trusted_same_origin_request(
        _request("fomoofficer.com", {"origin": "https://fomoofficer.com", "sec-fetch-site": "same-origin"})
    )


def test_reset_link_uses_only_exact_public_host():
    assert auth_api._password_reset_base_url_for(_request("fomoofficer.com")) == "https://fomoofficer.com"
    assert auth_api._password_reset_base_url_for(_request("www.fomoofficer.com")) == "https://fomoofficer.com"
    assert auth_api._password_reset_base_url_for(_request("tradamind.com")) == "https://tradamind.com"
    assert auth_api._password_reset_base_url_for(_request("notfomoofficer.com")) is None
    assert auth_api._password_reset_base_url_for(_request("evil.fomoofficer.com")) is None


def test_forgot_password_passes_canonical_origin_to_mail_service(monkeypatch):
    calls = []

    class Service:
        async def request_password_reset(self, body, *, base_url):
            calls.append((body.email, base_url))

    monkeypatch.setattr(auth_api, "_apply_auth_reset_rate_limit", lambda *_: None)
    body = SimpleNamespace(email="person@example.com")
    asyncio.run(auth_api.forgot_password(body, _request("www.fomoofficer.com"), Service()))
    assert calls == [("person@example.com", "https://fomoofficer.com")]
