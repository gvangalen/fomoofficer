import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest


OPS = Path(__file__).resolve().parents[4] / "ops/qa"
sys.path.insert(0, str(OPS))
spec = importlib.util.spec_from_file_location("legacy_origin_log_install", OPS / "legacy_origin_log_install.py")
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)


def test_legacy_log_format_stores_only_time_and_category():
    assert install.FORMAT_BODY.count("log_format legacy_origin_category") == 1
    assert "'$time_iso8601 $legacy_origin_category'" in install.FORMAT_BODY
    for forbidden in ("$remote_addr", "$host", "$request", "$request_uri", "$http_", "$args"):
        assert forbidden not in install.FORMAT_BODY
    assert "map $uri $legacy_origin_category" in install.FORMAT_BODY
    assert install.ACCESS_LINE.endswith("legacy_origin_category;")


def test_only_exact_old_https_server_is_modified():
    original = (
        "server {\nlisten 80;\nserver_name tradamind.com www.tradamind.com;\n}\n"
        "server {\nlisten 443 ssl;\nserver_name tradamind.com www.tradamind.com;\n"
        "location /api/ { proxy_pass http://127.0.0.1:8000; }\n}\n"
        "server {\nlisten 443 ssl;\nserver_name fomoofficer.com;\n}\n"
    )
    modified = install._modified_source(original)
    assert modified.count(install.ACCESS_LINE) == 1
    assert modified.index(install.ACCESS_LINE) > modified.index("listen 443 ssl;")
    assert modified.index(install.ACCESS_LINE) < modified.index("location /api/")
    with pytest.raises(install.PreflightError):
        install._modified_source(original.replace("www.tradamind.com", "other.example.com"))
    with pytest.raises(install.PreflightError):
        install._modified_source(original.replace("location /api/", "access_log /var/log/nginx/shared.log;\nlocation /api/"))


def test_included_location_log_cannot_bypass_category_measurement():
    source = (
        "server {\nlisten 443 ssl;\nserver_name tradamind.com www.tradamind.com;\n"
        "location /api/ { include /etc/nginx/snippets/legacy-api.conf; }\n}\n"
    )
    with pytest.raises(install.PreflightError, match="included_log_unverified"):
        install._modified_source(
            source,
            include_reader=lambda _path: "location / { access_log /var/log/nginx/raw-api.log; }",
        )
    with pytest.raises(install.PreflightError, match="included_log_unverified"):
        install._modified_source(source, include_reader=lambda _path: "access_log off;")
    safe = install._modified_source(source, include_reader=lambda _path: "proxy_set_header Host $host;")
    assert safe.count(install.ACCESS_LINE) == 1
    quoted_hash = source.replace(
        "include /etc/nginx/snippets/legacy-api.conf;",
        'set $dummy "#"; include /etc/nginx/snippets/legacy-api.conf;',
    )
    with pytest.raises(install.PreflightError, match="unsupported_quoted_comment"):
        install._modified_source(quoted_hash, include_reader=lambda _path: "access_log off;")
    escaped_hash = source.replace(
        "include /etc/nginx/snippets/legacy-api.conf;",
        r"set $dummy \#; include /etc/nginx/snippets/legacy-api.conf;",
    )
    with pytest.raises(install.PreflightError, match="unsupported_escape_syntax"):
        install._modified_source(escaped_hash, include_reader=lambda _path: "access_log off;")


def test_log_rotation_requires_daily_compressed_bounded_window():
    valid = "/var/log/nginx/*.log {\n daily\n rotate 14\n compress\n}\n"
    assert install._rotation_verified(valid)
    assert not install._rotation_verified(valid.replace("rotate 14", "rotate 30"))
    assert not install._rotation_verified(valid.replace("daily", "weekly"))
    assert not install._rotation_verified(valid.replace("compress", "delaycompress"))
    assert not install._rotation_verified(valid.replace(" rotate 14", " rotate 14\n size 100M"))
    assert not install._rotation_verified(valid.replace(" rotate 14", " rotate 14\n minsize 100M"))


def test_health_failure_restores_old_vhost_and_removes_format(tmp_path, monkeypatch):
    target = tmp_path / "old-vhost"
    target.write_bytes(b"old config")
    format_path = tmp_path / "legacy-format.conf"
    monkeypatch.setattr(install, "FORMAT_PATH", format_path)
    monkeypatch.setattr(install, "_config", lambda: "rendered config")
    monkeypatch.setattr(install, "configured_log", lambda _config: install.LOG_PATH)
    commands = []

    def fake_run(args, **_kwargs):
        commands.append(args[0])
        if args[0] == "curl":
            raise subprocess.CalledProcessError(22, args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(install.subprocess, "run", fake_run)
    with pytest.raises(install.PreflightError, match="rolled_back_after_failure"):
        install._apply(target, b"old config", b"new config")
    assert target.read_bytes() == b"old config"
    assert not format_path.exists()
    assert commands.count("systemctl") == 2
    assert commands.count("nginx") == 2


def test_redirected_old_health_triggers_rollback(tmp_path, monkeypatch):
    target = tmp_path / "old-vhost"
    target.write_bytes(b"old config")
    format_path = tmp_path / "legacy-format.conf"
    monkeypatch.setattr(install, "FORMAT_PATH", format_path)
    monkeypatch.setattr(install, "_config", lambda: "rendered config")
    monkeypatch.setattr(install, "configured_log", lambda _config: install.LOG_PATH)
    health_calls = []

    def fake_run(args, **_kwargs):
        if args[0] == "curl":
            health_calls.append(args[-1])
            status = "200" if len(health_calls) == 1 else "302"
            return subprocess.CompletedProcess(args, 0, stdout=status)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(install.subprocess, "run", fake_run)
    with pytest.raises(install.PreflightError, match="rolled_back_after_failure"):
        install._apply(target, b"old config", b"new config")
    assert len(health_calls) == 2
    assert target.read_bytes() == b"old config"
    assert not format_path.exists()
