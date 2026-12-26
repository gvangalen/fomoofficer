from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[4]
BACKEND_ROOT = REPO_ROOT / "backend" / "fomoofficer-backend" / "backend"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_main_has_standard_security_headers_and_no_env_value_prints():
    source = _read(BACKEND_ROOT / "main.py")

    assert "async def security_headers_middleware" in source
    assert 'response.headers["X-Frame-Options"] = "DENY"' in source
    assert 'response.headers["X-Content-Type-Options"] = "nosniff"' in source
    assert 'response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"' in source
    assert 'response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"' in source
    assert 'response.headers["Content-Security-Policy"]' in source
    assert 'response.headers["Strict-Transport-Security"]' in source
    assert 'print("ENV FRONTEND_URL' not in source
    assert 'print("ENV DB_HOST' not in source


def test_auth_api_returns_generic_client_messages():
    source = _read(BACKEND_ROOT / "api" / "auth_api.py")

    assert "Registratie mislukt." in source
    assert "Ongeldige inloggegevens." in source
    assert "Ongeldige refresh token." in source
    assert "Interne authenticatiefout." in source
    assert "detail=f\"Internal Server Error: {str(e)}\"" not in source


def test_report_api_no_longer_returns_raw_internal_errors():
    source = _read(BACKEND_ROOT / "api" / "report_api.py")

    assert "def _report_value_error" in source
    assert "Rapport niet gevonden." in source
    assert "Ongeldige rapportaanvraag." in source
    assert "Rapportverwerking mislukt." in source
    assert "detail=str(e)" not in source


def test_exchange_api_hides_provider_error_details(monkeypatch, caplog):
    import asyncio
    from types import SimpleNamespace
    import pytest
    from fastapi import HTTPException
    from backend.services import broker_connection_service as connection

    marker = "PRIVATE-BROKER-KEY-AND-ACCOUNT-MARKER"
    reached = []
    class Session:
        rollbacks = 0
        async def rollback(self):
            self.rollbacks += 1
        async def commit(self):
            pytest.fail("An unverified connection must not commit")
    class Repository:
        def __init__(self, _session): pass
        async def lock_owner(self, user_id): assert user_id == 17
        async def list_accounts(self, user_id):
            assert user_id == 17
            return []
        async def create(self, **fields):
            assert fields["user_id"] == 17
            return {"broker_connection_id": 21, "broker_credential_version": 1, "broker_credential_id": 5}
    async def open_client():
        reached.append(True)
        raise RuntimeError(marker)
    async def resolve(_session, **fields):
        assert fields == {"user_id": 17, "connection_id": 21, "credential_version": 1, "credential_id": 5}
        return SimpleNamespace(open_client=open_client)
    monkeypatch.setattr(connection, "BrokerAccountRepository", Repository)
    monkeypatch.setattr(connection, "resolve_broker_credential", resolve)
    monkeypatch.setattr(connection.EncryptionUtils, "encrypt", staticmethod(lambda _value: "synthetic-encrypted"))
    session = Session()
    with pytest.raises(HTTPException) as exc:
        asyncio.run(connection.connect_broker(session, user_id=17, broker_name="bitvavo", region="eu",
            display_label="Synthetic", api_key="local-placeholder", api_secret="local-placeholder"))
    assert reached == [True]
    assert exc.value.status_code == 400
    assert exc.value.detail["code"] == "BROKER_CONNECTION_UNVERIFIED"
    assert marker not in str(exc.value.detail) and marker not in caplog.text
    assert session.rollbacks == 1
