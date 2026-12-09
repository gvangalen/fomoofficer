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


OLD_NAMES = {"tradamind.com", "www.tradamind.com"}
LOG_DIRECTIVE = re.compile(r"(?m)^\s*access_log\s+([^\s;]+)")
SERVER_NAMES = re.compile(r"(?m)^\s*server_name\s+([^;]+);")
HTTPS_LISTEN = re.compile(r"(?m)^\s*listen\s+(?:443|[^;\s]+:443)(?:\s|;)")
REQUEST = re.compile(r'^\S+ \S+ \S+ \[([^\]]+)\] "[A-Z]+ ([^ ]+) HTTP/[0-9.]+"')
CATEGORY_REQUEST = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d) (health|api|web)\s*$")
MAX_FILES = 15
MAX_COMPRESSED_BYTES = 50_000_000
MAX_LINES = 1_000_000


def _server_blocks(config_body: str):
    # Strip comments before looking for directives; ambiguous brace syntax
    # fails closed rather than attributing another vhost's log to the old one.
    clean = "\n".join(line.split("#", 1)[0] for line in config_body.splitlines())
    blocks = []
    for start in re.finditer(r"\bserver\s*\{", clean):
        opening = clean.find("{", start.start())
        depth = 0
        for index in range(opening, len(clean)):
            if clean[index] == "{":
                depth += 1
            elif clean[index] == "}":
                depth -= 1
                if depth == 0:
                    block = clean[opening:index + 1]
                    top = []
                    level = 0
                    for char in block:
                        if char == "{":
                            level += 1
                            top.append(" ")
                        elif char == "}":
                            level -= 1
                            top.append(" ")
                        else:
                            top.append(char if level == 1 else " ")
                    blocks.append((block, "".join(top)))
                    break
        else:
            return []
    return blocks


def configured_log(config: str) -> Path | None:
    parts = re.split(r"(?m)^# configuration file ([^:]+):\s*$", config)
    sections = list(zip(parts[1::2], parts[2::2]))
    blocks = [block for _path, body in sections for block in _server_blocks(body)]
    old_https = []
    for full, top in blocks:
        names = SERVER_NAMES.findall(top)
        if not HTTPS_LISTEN.search(top) or not names:
            continue
        parsed_names = set(" ".join(names).split())
        if any(name.startswith("~") for name in parsed_names):
            return None  # Regex names cannot be proven disjoint from the old host.
        # Regex names may escape the dot (tradamind\\.com); any unfamiliar
        # old-brand hostname must make this single-log audit inconclusive.
        if "tradamind" in top.lower():
            if not parsed_names <= OLD_NAMES:
                return None
            old_https.append((full, top))
    if len(old_https) != 1:
        return None
    full, top = old_https[0]
    old_logs = LOG_DIRECTIVE.findall(top)
    if len(old_logs) != 1 or old_logs[0] == "off":
        return None
    if LOG_DIRECTIVE.findall(full) != old_logs:
        return None  # A location override would make the API log ambiguous.
    path = old_logs[0]
    if not path.startswith("/var/log/nginx/") or "$" in path:
        return None
    # A shared or inherited access log cannot prove which origin was used.
    if sum(LOG_DIRECTIVE.findall(body).count(path) for _name, body in sections) != 1:
        return None
    return Path(path)


def diagnostic_shape(config: str) -> dict:
    """Describe only allowlisted Nginx structure, never config or log contents."""
    parts = re.split(r"(?m)^# configuration file ([^:]+):\s*$", config)
    sections = list(zip(parts[1::2], parts[2::2]))
    old_https = []
    old_http = 0
    new_https = 0
    unclassified_old_reference = False
    for source, body in sections:
        for full, top in _server_blocks(body):
            names = " ".join(SERVER_NAMES.findall(top)).split()
            has_old = any("tradamind" in name.lower() for name in names)
            if "tradamind" in top.lower() and not has_old:
                unclassified_old_reference = True
            has_new = "fomoofficer.com" in names or "www.fomoofficer.com" in names
            if has_old and HTTPS_LISTEN.search(top):
                if source == "/etc/nginx/sites-enabled/fomoofficer":
                    source_kind = "fomoofficer_site"
                elif source == "/etc/nginx/sites-enabled/default":
                    source_kind = "default_site"
                else:
                    source_kind = "other"
                top_logs = LOG_DIRECTIVE.findall(top)
                old_https.append({
                    "source_kind": source_kind,
                    "apex_name": "tradamind.com" in names,
                    "www_name": "www.tradamind.com" in names,
                    "other_name": any(name not in OLD_NAMES for name in names),
                    "top_access_logs": min(len(top_logs), 3),
                    "nested_access_logs": min(len(LOG_DIRECTIVE.findall(full)) - len(top_logs), 3),
                    "api_location_present": bool(re.search(r"\blocation\s+(?:\^~\s+)?/api/", full)),
                })
            elif has_old and re.search(r"(?m)^\s*listen\s+(?:80|[^;\s]+:80)(?:\s|;)", top):
                old_http += 1
            if has_new and HTTPS_LISTEN.search(top):
                new_https += 1
    return {
        "old_https_vhosts": min(len(old_https), 3),
        "old_https_shapes": old_https[:3],
        "old_http_vhosts": min(old_http, 3),
        "new_https_vhosts": min(new_https, 3),
        "unclassified_old_reference": unclassified_old_reference,
    }


def summarize(log_path: Path, *, now: dt.datetime) -> dict:
    files = [log_path, *sorted(log_path.parent.glob(log_path.name + ".*"))]
    files = [path for path in files if path.is_file()]
    if (not files or len(files) > MAX_FILES
            or any(path.is_symlink() or path.stat().st_size > MAX_COMPRESSED_BYTES for path in files)):
        return {"status": "incomplete_log_window"}
    counts = Counter()
    earliest = now - dt.timedelta(days=7)
    lines = 0
    first_observed = None
    last_observed = None
    for path in files:
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                lines += 1
                if lines > MAX_LINES:
                    return {"status": "incomplete_log_window"}
                category_match = CATEGORY_REQUEST.match(line)
                if category_match:
                    try:
                        stamp = dt.datetime.fromisoformat(category_match[1])
                    except ValueError:
                        return {"status": "unsupported_log_format"}
                    category = "other_api" if category_match[2] == "api" else category_match[2]
                else:
                    match = REQUEST.match(line)
                    if not match:
                        return {"status": "unsupported_log_format"}
                    try:
                        stamp = dt.datetime.strptime(match[1], "%d/%b/%Y:%H:%M:%S %z")
                    except ValueError:
                        return {"status": "unsupported_log_format"}
                    path_only = match[2].split("?", 1)[0]
                    if path_only in {"/api/health", "/api/system/health"}:
                        category = "health"
                    elif path_only.startswith("/api/"):
                        category = "other_api"
                    else:
                        category = "web"
                if not earliest <= stamp <= now:
                    continue
                first_observed = stamp if first_observed is None else min(first_observed, stamp)
                last_observed = stamp if last_observed is None else max(last_observed, stamp)
                counts[category] += 1
    if first_observed is None or last_observed is None:
        return {"status": "no_recent_log_entries"}
    sufficiently_spread = (first_observed <= earliest + dt.timedelta(days=1)
                           and last_observed >= now - dt.timedelta(days=1))
    return {"status": "sampled" if sufficiently_spread else "short_observation",
            "lookback_days": 7,
            "first_observed_day": first_observed.date().isoformat(),
            "last_observed_day": last_observed.date().isoformat(),
            "other_api_requests_observed": counts["other_api"],
            "health_requests_observed": counts["health"],
            "web_requests_observed": counts["web"]}


def main() -> None:
    config = subprocess.run(["nginx", "-T"], capture_output=True, text=True, check=True).stdout
    log_path = configured_log(config)
    if log_path is None:
        result = {"status": "no_isolated_legacy_log", "shape": diagnostic_shape(config)}
    else:
        result = summarize(log_path, now=dt.datetime.now(dt.timezone.utc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
