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
