"""Build a short-lived diagnostic grant inside the trusted deployment shell.

Active binding uses the existing locked backend driver in a read-only transaction.
Protected account identifiers never go to stdout. The resulting file stays private.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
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
    "FINN_LIVE_DIAGNOSTIC_BOUND_OWNER_ID",
)
ACTIVATION_SECONDS = 3600
BLIND_WINDOW_SECONDS = 110 * 60
RECIPIENT_SHA256 = "1a3cac15fc56dc4b0a7b2d2b45aa758cb2ba2eff8b6163bbda05e09c6430a287"
TARGET_SHA256 = "31df0e546ca9099f51b26597f07c22477b5b84958c8e3bc1a6cc145c423ed9fc"


def resolve_verified_target(env: dict[str, str]) -> str:
    """Active-only, read-only host lookup. No account field goes to logs."""
    import psycopg2
    from contextlib import closing

    password = env.get("DB_PASS") or env.get("DB_PASSWORD") or env.get("PGPASSWORD")
    if not password:
        raise ValueError("diagnostic_subject_unavailable")
    with closing(psycopg2.connect(
        host=env.get("DB_HOST", "127.0.0.1"),
        dbname=env.get("DB_NAME", "market_dashboard"),
        port=int(env.get("DB_PORT", "5432")),
        user=env.get("DB_USER") or env.get("PGUSER") or "postgres",
        password=password,
        connect_timeout=4, options="-c statement_timeout=3000 -c default_transaction_read_only=on",
    )) as db, db.cursor() as cur:
        cur.execute("""
            SELECT id FROM public.users
            WHERE encode(sha256(convert_to(email, 'UTF8')), 'hex') = %s
              AND role='user' AND is_active IS TRUE AND email_verified_at IS NOT NULL
              AND email_verification_blocked_at IS NULL AND deletion_requested_at IS NULL
            LIMIT 2
        """, (TARGET_SHA256,))
        rows = cur.fetchall()
        if len(rows) != 1 or type(rows[0][0]) is not int:
            raise ValueError("diagnostic_subject_unavailable")
        return str(rows[0][0])


def build_settings(env: dict[str, str], now: datetime | None = None) -> dict[str, str]:
    result = dict(zip(KEYS, ("0", "", "", "", "3", "")))
    cap = env.get("LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS", "3")
    if cap not in {"3", "12", "40"}:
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
    if hashlib.sha256(decoded).hexdigest() != RECIPIENT_SHA256:
        raise ValueError("diagnostic_recipient_not_approved")
    owner = resolve_verified_target(env)
    if (not re.fullmatch(r"[1-9][0-9]{0,9}", owner)
            or int(owner) > 2147483647 or owner in excluded):
        raise ValueError("diagnostic_subject_unavailable")
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("diagnostic_clock_invalid")
    instant = instant.astimezone(timezone.utc)
    if cap == "40":
        raw_start = env.get("LIVE_DIAGNOSTIC_REQUEST_EPOCH", "")
        if not re.fullmatch(r"[1-9][0-9]{9}", raw_start):
            raise ValueError("diagnostic_request_clock_invalid")
        issued = datetime.fromtimestamp(int(raw_start), tz=timezone.utc)
        until = issued + timedelta(seconds=BLIND_WINDOW_SECONDS)
        if issued > instant or until <= instant:
            raise ValueError("diagnostic_request_clock_expired")
    else:
        until = instant + timedelta(seconds=ACTIVATION_SECONDS)
    return dict(zip(KEYS, (
        "1", public, until.isoformat(timespec="seconds").replace("+00:00", "Z"),
        ",".join(excluded), cap, owner,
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
