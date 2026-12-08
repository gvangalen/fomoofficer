import datetime as dt
import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[4] / "ops/qa/legacy_origin_log_audit.py"
spec = importlib.util.spec_from_file_location("legacy_origin_log_audit", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def test_log_must_be_isolated_to_old_vhost():
    old = "# configuration file /etc/nginx/sites-enabled/old:\nserver {\nserver_name tradamind.com;\naccess_log /var/log/nginx/old.log;\n}\n"
    new = "# configuration file /etc/nginx/sites-enabled/new:\nserver {\nserver_name fomoofficer.com;\naccess_log /var/log/nginx/new.log;\n}\n"
    assert audit.configured_log(old + new) == Path("/var/log/nginx/old.log")
    assert audit.configured_log(old.replace("old.log", "new.log") + new) is None
    assert audit.configured_log(old.replace("access_log /var/log/nginx/old.log;", "") + new) is None


def test_summary_emits_only_counts_and_bounds(tmp_path):
    now = dt.datetime(2026, 12, 8, 21, tzinfo=dt.timezone.utc)
    log = tmp_path / "old.log"
    log.write_text(
        '127.0.0.1 - - [08/Dec/2026:20:00:00 +0000] "GET /api/private?token=secret HTTP/1.1" 200 1\n'
        '127.0.0.1 - - [08/Dec/2026:20:00:01 +0000] "GET /api/health HTTP/1.1" 200 1\n'
        '127.0.0.1 - - [08/Dec/2026:20:00:02 +0000] "GET /report HTTP/1.1" 302 1\n'
        '127.0.0.1 - - [01/Dec/2026:20:00:00 +0000] "GET /api/old HTTP/1.1" 200 1\n',
        encoding="utf-8",
    )
    result = audit.summarize(log, now=now)
    assert result == {"status": "measured", "window_days": 7,
                      "other_api_requests": 1, "health_requests": 1, "web_requests": 1}
    assert "secret" not in str(result)
    log.write_text('custom log format without a request line\n', encoding="utf-8")
    assert audit.summarize(log, now=now) == {"status": "unsupported_log_format"}
