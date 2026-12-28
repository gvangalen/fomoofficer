"""Build a short-lived diagnostic grant inside the trusted deployment shell.

This boundary uses only the standard library. Protected account identifiers
never go to stdout; the resulting environment file remains Operations-private.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import shlex
import sys

KEYS = (
    "FINN_LIVE_DIAGNOSTIC_ENABLED",
    "FINN_LIVE_DIAGNOSTIC_QA_PUBLIC_KEY",
    "FINN_LIVE_DIAGNOSTIC_UNTIL_UTC",
    "FINN_LIVE_DIAGNOSTIC_EXCLUDED_OWNER_IDS",
    "FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS",
)
ACTIVATION_SECONDS = 3600


def build_settings(env: dict[str, str], now: datetime | None = None) -> dict[str, str]:
    result = dict(zip(KEYS, ("0", "", "", "", "3")))
    cap = env.get("LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS", "3")
    if cap not in {"3", "12"}:
        raise ValueError("diagnostic_owner_window_cap_invalid")
    request = env.get("LIVE_DIAGNOSTIC_REQUEST", "0")
    if request not in {"0", "1"}:
        raise ValueError("diagnostic_request_invalid")
    if request == "0":
        if cap != "3":
            raise ValueError("diagnostic_owner_window_cap_requires_activation")
        return result
    if env.get("APP_ENV") != "production":
        raise ValueError("diagnostic_environment_invalid")
    if env.get("READ_COACH_QA_CANARY_REQUEST", "0") != "0":
        raise ValueError("diagnostic_route_request_invalid")
    if not re.fullmatch(r"[0-9a-f]{40}", env.get("TRADAMIND_BUILD_COMMIT_SHA", "")):
        raise ValueError("diagnostic_release_invalid")
    public = env.get("LIVE_DIAGNOSTIC_QA_PUBLIC_KEY", "")
    try:
        decoded = base64.b64decode(public, validate=True)
    except (ValueError, TypeError):
        raise ValueError("diagnostic_recipient_invalid") from None
    if (len(decoded) != 32 or not any(decoded)
            or base64.b64encode(decoded).decode("ascii") != public):
        raise ValueError("diagnostic_recipient_invalid")
    excluded = []
    for name in ("FINN_QA_USER_ID", "FINN_BUILD_SMOKE_USER_ID"):
        value = env.get(name, "")
        if not re.fullmatch(r"[1-9][0-9]{0,9}", value) or int(value) > 2147483647:
            raise ValueError("diagnostic_exclusion_unavailable")
        excluded.append(value)
    if len(set(excluded)) != 2:
        raise ValueError("diagnostic_exclusion_unavailable")
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("diagnostic_clock_invalid")
    until = (instant.astimezone(timezone.utc) + timedelta(seconds=ACTIVATION_SECONDS))
    return dict(zip(KEYS, (
        "1", public, until.isoformat(timespec="seconds").replace("+00:00", "Z"),
        ",".join(excluded), cap,
    )))


def write_settings(path: Path, settings: dict[str, str]) -> None:
    if path.name != ".live_diagnostic_metadata.env" or path.is_symlink():
        raise ValueError("diagnostic_metadata_path_invalid")
    if set(settings) != set(KEYS):
        raise ValueError("diagnostic_metadata_keys_invalid")
    if path.exists() and (not path.is_file() or path.stat().st_uid != os.getuid()):
        raise ValueError("diagnostic_metadata_owner_invalid")
    temporary = path.with_name(path.name + f".tmp.{os.getpid()}")
    fd = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY
                 | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            for key in KEYS:
                handle.write(f"export {key}={shlex.quote(settings[key])}\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        write_settings(args.output, build_settings(dict(os.environ)))
    except Exception:
        print("Private diagnostic activation configuration was rejected.", file=sys.stderr)
        return 1
    print("Private diagnostic activation configuration prepared.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
