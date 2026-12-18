import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location("broker_gate", ROOT / "ops/deploy/check_backend_broker_version.py")
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


@pytest.mark.parametrize("version", ["6.2.0", "7.2.17", "8.12.2"])
def test_supported_broker(version):
    closed = []
    client = SimpleNamespace(info=lambda section: {"redis_version": version}, close=lambda: closed.append(True))
    assert gate.check_broker_version("redis://test", lambda *a, **k: client) == version
    assert closed == [True]


@pytest.mark.parametrize("version", ["6.0.16", "5.0.14", "", "unknown"])
def test_unsupported_or_unknown_broker_fails_closed(version):
    client = SimpleNamespace(info=lambda section: {"redis_version": version}, close=lambda: None)
    with pytest.raises(RuntimeError, match="Redis >=6.2 required"):
        gate.check_broker_version("redis://test", lambda *a, **k: client)


def test_connection_error_does_not_expose_credentials():
    def factory(*args, **kwargs):
        raise RuntimeError("redis://private-user:private-password@private-host")
    with pytest.raises(RuntimeError) as error:
        gate.check_broker_version("redis://test", factory)
    assert "private-" not in str(error.value)


def test_deploy_checks_server_before_frontend_install():
    source = (ROOT / "ops/deploy/bootstrap_runtime_dependencies.sh").read_text()
    assert source.index("check_backend_broker_version.py") < source.index("frontend_needs_install=false")


def test_gate_selects_the_same_broker_as_celery(monkeypatch):
    monkeypatch.delenv("CELERY_BROKER_URL", raising=False)
    monkeypatch.setenv("REDIS_URL", "redis://different-cache:6379/0")
    assert gate.configured_broker_url() == "redis://localhost:6379/0"
    monkeypatch.setenv("CELERY_BROKER_URL", "redis://actual-broker:6379/2")
    assert gate.configured_broker_url() == "redis://actual-broker:6379/2"
    monkeypatch.setenv("CELERY_BROKER_URL", "")
    assert gate.configured_broker_url() == ""


def test_celery_startup_does_not_log_broker_credentials():
    import os
    import subprocess
    import sys

    secret = "synthetic-broker-password-must-not-be-logged"
    result = subprocess.run(
        [sys.executable, "-c", "from backend.celery_task.celery_app import celery_app"],
        cwd=ROOT / "backend/fomoofficer-backend",
        env={**os.environ, "CELERY_BROKER_URL": f"redis://synthetic-user:{secret}@127.0.0.1:6379/0"},
        text=True, capture_output=True, timeout=30,
    )
    assert result.returncode == 0
    assert secret not in result.stdout + result.stderr
