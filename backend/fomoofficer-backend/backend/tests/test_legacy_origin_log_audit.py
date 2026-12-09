import datetime as dt
import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[4] / "ops/qa/legacy_origin_log_audit.py"
spec = importlib.util.spec_from_file_location("legacy_origin_log_audit", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def test_log_must_be_isolated_to_old_vhost():
    old = "# configuration file /etc/nginx/sites-enabled/old:\nserver {\nlisten 443 ssl;\nserver_name tradamind.com;\naccess_log /var/log/nginx/old.log;\n}\n"
    new = "# configuration file /etc/nginx/sites-enabled/new:\nserver {\nlisten 443 ssl;\nserver_name fomoofficer.com;\naccess_log /var/log/nginx/new.log;\n}\n"
    assert audit.configured_log(old + new) == Path("/var/log/nginx/old.log")
    assert audit.configured_log(old.replace("old.log", "new.log") + new) is None
    assert audit.configured_log(old.replace("access_log /var/log/nginx/old.log;", "") + new) is None
    shared_file = (
        "# configuration file /etc/nginx/nginx.conf:\n"
        "http { access_log /var/log/nginx/shared.log;\n"
        "server { listen 443 ssl; server_name tradamind.com; }\n"
        "server { listen 443 ssl; server_name fomoofficer.com; }\n}\n"
    )
    assert audit.configured_log(shared_file) is None
    other_vhost_log = old.replace("access_log /var/log/nginx/old.log;", "") + new.replace("new.log", "old.log")
    assert audit.configured_log(other_vhost_log) is None
    assert audit.configured_log(old.replace("server_name tradamind.com;", "# server_name tradamind.com;")) is None
    split_www = (
        "# configuration file /etc/nginx/sites-enabled/www:\n"
        "server {\nlisten 443 ssl;\nserver_name www.tradamind.com;\n"
        "access_log /var/log/nginx/www.log;\n}\n"
    )
    assert audit.configured_log(old + split_www) is None
    split_ipv6 = (
        "# configuration file /etc/nginx/sites-enabled/old-ipv6:\n"
        "server {\nlisten [::]:443 ssl;\nserver_name tradamind.com;\n"
        "access_log /var/log/nginx/old-ipv6.log;\n}\n"
    )
    assert audit.configured_log(old + split_ipv6) is None
    wildcard = split_www.replace("www.tradamind.com", "*.tradamind.com")
    assert audit.configured_log(old + wildcard) is None
    regex_www = split_www.replace("www.tradamind.com", r"~^www\.tradamind\.com$")
    assert audit.configured_log(old + regex_www) is None
    obfuscated_regex = split_www.replace("www.tradamind.com", r"~^www\.trada[m]ind\.com$")
    assert audit.configured_log(old + obfuscated_regex) is None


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
    assert result == {"status": "short_observation", "lookback_days": 7,
                      "first_observed_day": "2026-12-08", "last_observed_day": "2026-12-08",
                      "other_api_requests_observed": 1, "health_requests_observed": 1,
                      "web_requests_observed": 1}
    assert "secret" not in str(result)
    log.write_text('custom log format without a request line\n', encoding="utf-8")
    assert audit.summarize(log, now=now) == {"status": "unsupported_log_format"}
    log.write_text('', encoding="utf-8")
    assert audit.summarize(log, now=now) == {"status": "no_recent_log_entries"}


def test_diagnostic_shape_uses_only_fixed_categories():
    config = (
        "# configuration file /etc/nginx/sites-enabled/fomoofficer:\n"
        "server {\nlisten 80;\nserver_name tradamind.com www.tradamind.com;\n}\n"
        "server {\nlisten 443 ssl;\nserver_name tradamind.com www.tradamind.com;\n"
        "location /api/ { proxy_pass http://127.0.0.1:8000/private?token=secret; }\n"
        "}\n"
        "server {\nlisten 443 ssl;\nserver_name fomoofficer.com www.fomoofficer.com;\n}\n"
    )
    shape = audit.diagnostic_shape(config)
    assert shape == {
        "old_https_vhosts": 1,
        "old_https_shapes": [{
            "source_kind": "fomoofficer_site", "apex_name": True,
            "www_name": True, "other_name": False, "top_access_logs": 0,
            "nested_access_logs": 0, "api_location_present": True,
        }],
        "old_http_vhosts": 1, "new_https_vhosts": 1,
        "unclassified_old_reference": False,
    }
    assert "secret" not in str(shape)
    assert "127.0.0.1" not in str(shape)
    new_vhost_legacy_log = config.replace(
        "server_name fomoofficer.com www.fomoofficer.com;",
        "server_name fomoofficer.com www.fomoofficer.com;\n"
        "access_log /var/log/nginx/tradamind-access.log;",
    )
    with_legacy_log = audit.diagnostic_shape(new_vhost_legacy_log)
    assert with_legacy_log["old_https_vhosts"] == 1
    assert with_legacy_log["new_https_vhosts"] == 1
    assert with_legacy_log["unclassified_old_reference"] is True


def test_privacy_minimal_category_log_is_counted_without_request_details(tmp_path):
    now = dt.datetime(2026, 12, 9, 6, tzinfo=dt.timezone.utc)
    log = tmp_path / "category.log"
    log.write_text(
        "2026-12-09T05:30:00+00:00 api\n"
        "2026-12-09T05:31:00+00:00 health\n"
        "2026-12-09T05:32:00+00:00 web\n",
        encoding="utf-8",
    )
    result = audit.summarize(log, now=now)
    assert result["status"] == "short_observation"
    assert result["other_api_requests_observed"] == 1
    assert result["health_requests_observed"] == 1
    assert result["web_requests_observed"] == 1
    log.write_text("2026-12-09T05:30:00+00:00 api /private?token=secret\n", encoding="utf-8")
    assert audit.summarize(log, now=now) == {"status": "unsupported_log_format"}
