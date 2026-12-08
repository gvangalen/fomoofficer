"""Bounded, aggregate-only audit of a dedicated legacy Nginx access log.

Run as root on the production host through the manual, pinned-SSH workflow.
No request line, address, cookie, query, or log path is emitted.
"""

import datetime as dt
import gzip
import json
import re
import subprocess
from collections import Counter
from pathlib import Path


OLD_SERVER = re.compile(r"\bserver_name\s+tradamind\.com(?:\s|;)")
LOG_DIRECTIVE = re.compile(r"(?m)^\s*access_log\s+([^\s;]+)")
REQUEST = re.compile(r'^\S+ \S+ \S+ \[([^\]]+)\] "[A-Z]+ ([^ ]+) HTTP/[0-9.]+"')
MAX_FILES = 15
MAX_COMPRESSED_BYTES = 50_000_000
MAX_LINES = 1_000_000


def configured_log(config: str) -> Path | None:
    parts = re.split(r"(?m)^# configuration file ([^:]+):\s*$", config)
    sections = list(zip(parts[1::2], parts[2::2]))
    old_sections = [body for _path, body in sections if OLD_SERVER.search(body)]
    if len(old_sections) != 1:
        return None
    old_logs = LOG_DIRECTIVE.findall(old_sections[0])
    if len(old_logs) != 1 or old_logs[0] == "off":
        return None
    path = old_logs[0]
    if not path.startswith("/var/log/nginx/") or "$" in path:
        return None
    # A shared or inherited access log cannot prove which origin was used.
    if sum(LOG_DIRECTIVE.findall(body).count(path) for _name, body in sections) != 1:
        return None
    return Path(path)


def summarize(log_path: Path, *, now: dt.datetime) -> dict:
    files = [log_path, *sorted(log_path.parent.glob(log_path.name + ".*"))]
    files = [path for path in files if path.is_file()]
    if (not files or len(files) > MAX_FILES
            or any(path.is_symlink() or path.stat().st_size > MAX_COMPRESSED_BYTES for path in files)):
        return {"status": "incomplete_log_window"}
    counts = Counter()
    earliest = now - dt.timedelta(days=7)
    lines = 0
    for path in files:
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                lines += 1
                if lines > MAX_LINES:
                    return {"status": "incomplete_log_window"}
                match = REQUEST.match(line)
                if not match:
                    return {"status": "unsupported_log_format"}
                try:
                    stamp = dt.datetime.strptime(match[1], "%d/%b/%Y:%H:%M:%S %z")
                except ValueError:
                    continue
                if not earliest <= stamp <= now:
                    continue
                path_only = match[2].split("?", 1)[0]
                if path_only in {"/api/health", "/api/system/health"}:
                    counts["health"] += 1
                elif path_only.startswith("/api/"):
                    counts["other_api"] += 1
                else:
                    counts["web"] += 1
    return {"status": "measured", "window_days": 7,
            "other_api_requests": counts["other_api"],
            "health_requests": counts["health"], "web_requests": counts["web"]}


def main() -> None:
    config = subprocess.run(["nginx", "-T"], capture_output=True, text=True, check=True).stdout
    log_path = configured_log(config)
    if log_path is None:
        result = {"status": "no_isolated_legacy_log"}
    else:
        result = summarize(log_path, now=dt.datetime.now(dt.timezone.utc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
