"""Guarded, manual Nginx installation of a privacy-minimal old-origin log.

Run only via the pinned production workflow. Output is fixed status codes; no
Nginx configuration, source path, request, address, or secret is printed.
"""

import argparse
import os
import re
import stat
import subprocess
import tempfile
from pathlib import Path

from legacy_origin_log_audit import (
    HTTPS_LISTEN,
    LOG_DIRECTIVE,
    OLD_NAMES,
    SERVER_NAMES,
    _server_blocks,
    configured_log,
    diagnostic_shape,
)


LOG_PATH = Path("/var/log/nginx/legacy-origin-category.log")
FORMAT_PATH = Path("/etc/nginx/conf.d/legacy-origin-category.conf")
FORMAT_BODY = """map $uri $legacy_origin_category {
    default web;
    ~^/api/(health|system/health)$ health;
    ~^/api/ api;
}
log_format legacy_origin_category '$time_iso8601 $legacy_origin_category';
"""
ACCESS_LINE = f"    access_log {LOG_PATH} legacy_origin_category;"


class PreflightError(Exception):
    def __init__(self, status: str):
        self.status = status


def _config() -> str:
    result = subprocess.run(["nginx", "-T"], text=True, capture_output=True, check=True)
    return result.stdout


def _source_for_old_https(config: str) -> Path:
    parts = re.split(r"(?m)^# configuration file ([^:]+):\s*$", config)
    sections = list(zip(parts[1::2], parts[2::2]))
    matches = []
    for source, body in sections:
        for full, top in _server_blocks(body):
            names = " ".join(SERVER_NAMES.findall(top)).split()
            if HTTPS_LISTEN.search(top) and any("tradamind" in name.lower() for name in names):
                matches.append((source, names, full, top))
    if len(matches) != 1 or set(matches[0][1]) != OLD_NAMES:
        raise PreflightError("ambiguous_old_vhost")
    source = Path(matches[0][0])
    if source.parent != Path("/etc/nginx/sites-enabled") or not source.is_file():
        raise PreflightError("unapproved_source_location")
    target = source.resolve(strict=True)
    if target.parent not in (Path("/etc/nginx/sites-available"), Path("/etc/nginx/sites-enabled")):
        raise PreflightError("unapproved_source_location")
    if target.is_symlink() or not target.is_file():
        raise PreflightError("unapproved_source_location")
    return target


def _server_slices(raw: str):
    # Replace comments with spaces while preserving offsets. A quoted '#'
    # makes Nginx tokenization ambiguous here, so installation fails closed.
    clean = _strip_comments_strict(raw)
    for match in re.finditer(r"\bserver\s*\{", clean):
        opening = clean.find("{", match.start())
        depth = 0
        for index in range(opening, len(clean)):
            if clean[index] == "{":
                depth += 1
            elif clean[index] == "}":
                depth -= 1
                if depth == 0:
                    yield match.start(), index + 1, raw[match.start():index + 1]
                    break


def _strip_comments_strict(raw: str) -> str:
    result = list(raw)
    quote = None
    escaped = False
    comment = False
    for index, char in enumerate(raw):
        if char in "\r\n":
            comment = False
            continue
        if comment:
            result[index] = " "
        elif escaped:
            escaped = False
        elif char == "\\":
            if not quote:
                raise PreflightError("unsupported_escape_syntax")
            escaped = True
        elif char == quote:
            quote = None
        elif char in ("'", '"'):
            quote = char
        elif char == "#":
            if quote:
                raise PreflightError("unsupported_quoted_comment")
            result[index] = " "
            comment = True
    if quote:
        raise PreflightError("unsupported_source_syntax")
    return "".join(result)


def _read_include(path: str) -> str:
    candidate = Path(path)
    if not candidate.is_absolute() or ".." in candidate.parts or "$" in path or "*" in path:
        raise PreflightError("included_log_unverified")
    try:
        resolved = candidate.resolve(strict=True)
        if (not resolved.is_file() or resolved.stat().st_size > 128_000
                or not any(resolved.is_relative_to(root) for root in
                           (Path("/etc/nginx"), Path("/etc/letsencrypt")))):
            raise PreflightError("included_log_unverified")
        return resolved.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise PreflightError("included_log_unverified") from exc


def _verify_includes(block: str, reader=_read_include, seen=None) -> None:
    seen = set() if seen is None else seen
    clean = _strip_comments_strict(block)
    directives = re.findall(r"\binclude\s+([^;]+);", clean)
    if len(directives) != len(re.findall(r"\binclude\b", clean)):
        raise PreflightError("included_log_unverified")
    for raw_token in directives:
        token = raw_token.strip()
        if not token or re.search(r"\s", token):
            raise PreflightError("included_log_unverified")
        if token in seen or len(seen) >= 8:
            raise PreflightError("included_log_unverified")
        seen.add(token)
        included = reader(token)
        if re.search(r"\baccess_log\s+[^;]+;", _strip_comments_strict(included)):
            raise PreflightError("included_log_unverified")
        _verify_includes(included, reader, seen)


def _modified_source(raw: str, include_reader=_read_include) -> str:
    _strip_comments_strict(raw)
    matches = []
    for start, end, block in _server_slices(raw):
        parsed = _server_blocks(block)
        if len(parsed) != 1:
            raise PreflightError("unsupported_source_syntax")
        top = parsed[0][1]
        names = " ".join(SERVER_NAMES.findall(top)).split()
        if HTTPS_LISTEN.search(top) and any("tradamind" in name.lower() for name in names):
            matches.append((start, end, block, top, names))
    if len(matches) != 1 or set(matches[0][4]) != OLD_NAMES:
        raise PreflightError("ambiguous_source_block")
    start, _end, block, top, _names = matches[0]
    if LOG_DIRECTIVE.findall(top) or re.search(r"\baccess_log\s+[^;]+;", _strip_comments_strict(block)):
        raise PreflightError("old_vhost_already_logs")
    _verify_includes(block, include_reader)
    name_line = re.search(r"(?m)^[ \t]*server_name[ \t]+[^;\n]+;[ \t]*", block)
    if name_line is None or len(SERVER_NAMES.findall(top)) != 1:
        raise PreflightError("unsupported_source_syntax")
    insert_at = start + name_line.end()
    return raw[:insert_at] + "\n" + ACCESS_LINE + raw[insert_at:]


def _rotation_verified(raw: str) -> bool:
    match = re.search(r"(?ms)^\s*/var/log/nginx/\*\.log\s*\{([^{}]*)\}", raw)
    if match is None:
        return False
    body = match[1]
    rotations = re.findall(r"(?m)^\s*rotate\s+(\d+)\s*$", body)
    return (len(rotations) == 1 and 7 <= int(rotations[0]) <= 14
            and bool(re.search(r"(?m)^\s*daily\s*$", body))
            and bool(re.search(r"(?m)^\s*compress\s*$", body))
            and not re.search(r"(?m)^\s*(?:size|minsize|maxsize)\b", body))


def _preflight():
    config = _config()
    shape = diagnostic_shape(config)
    if (shape["old_https_vhosts"] != 1 or shape["unclassified_old_reference"]
            or shape["old_https_shapes"][0]["other_name"]
            or shape["old_https_shapes"][0]["top_access_logs"]
            or shape["old_https_shapes"][0]["nested_access_logs"]):
        raise PreflightError("ambiguous_old_vhost")
    target = _source_for_old_https(config)
    if FORMAT_PATH.exists() or LOG_PATH.exists() or "legacy_origin_category" in config:
        raise PreflightError("measurement_already_present")
    main = Path("/etc/nginx/nginx.conf").read_text(encoding="utf-8")
    conf_include = "include /etc/nginx/conf.d/*.conf;"
    site_include = "include /etc/nginx/sites-enabled/*;"
    if conf_include not in main or site_include not in main or main.index(conf_include) >= main.index(site_include):
        raise PreflightError("include_order_unverified")
    rotation = Path("/etc/logrotate.d/nginx")
    if not rotation.is_file() or not _rotation_verified(rotation.read_text(encoding="utf-8")):
        raise PreflightError("log_rotation_unverified")
    original = target.read_bytes()
    try:
        modified = _modified_source(original.decode("utf-8")).encode("utf-8")
    except UnicodeError as exc:
        raise PreflightError("unsupported_source_syntax") from exc
    return target, original, modified


def _replace_preserving_metadata(path: Path, payload: bytes) -> None:
    metadata = path.stat()
    fd, temp_name = tempfile.mkstemp(prefix=".legacy-origin-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temp_name, stat.S_IMODE(metadata.st_mode))
        os.chown(temp_name, metadata.st_uid, metadata.st_gid)
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def _apply(target: Path, original: bytes, modified: bytes) -> None:
    if target.read_bytes() != original:
        raise PreflightError("source_changed")
    changed = False
    format_inode = None
    try:
        with FORMAT_PATH.open("x", encoding="utf-8") as handle:
            format_inode = os.fstat(handle.fileno()).st_ino
            handle.write(FORMAT_BODY)
        FORMAT_PATH.chmod(0o644)
        _replace_preserving_metadata(target, modified)
        changed = True
        subprocess.run(["nginx", "-t"], capture_output=True, check=True)
        if configured_log(_config()) != LOG_PATH:
            raise PreflightError("postcheck_failed")
        subprocess.run(["systemctl", "reload", "nginx"], capture_output=True, check=True)
        for origin in ("https://fomoofficer.com/api/health", "https://tradamind.com/api/health"):
            response = subprocess.run(
                ["curl", "--silent", "--show-error", "--max-time", "12",
                 "--output", "/dev/null", "--write-out", "%{http_code}", origin],
                capture_output=True, text=True, check=True,
            )
            if response.stdout.strip() != "200":
                raise PreflightError("postcheck_failed")
    except Exception as exc:
        try:
            if changed:
                _replace_preserving_metadata(target, original)
            if format_inode is not None:
                if FORMAT_PATH.stat().st_ino != format_inode:
                    raise PreflightError("format_changed_during_rollback")
                FORMAT_PATH.unlink()
            subprocess.run(["nginx", "-t"], capture_output=True, check=True)
            if changed:
                subprocess.run(["systemctl", "reload", "nginx"], capture_output=True, check=True)
        except Exception as rollback_exc:
            raise PreflightError("rollback_failed") from rollback_exc
        raise PreflightError("rolled_back_after_failure") from exc


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("dry_run", "apply"), required=True)
    args = parser.parse_args()
    try:
        target, original, modified = _preflight()
        if args.mode == "apply":
            _apply(target, original, modified)
        print("status=applied" if args.mode == "apply" else "status=ready_for_apply")
    except PreflightError as exc:
        print(f"status={exc.status}")
        raise SystemExit(1) from None
    except Exception:
        print("status=unexpected_failure")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
