"""QA-owned ciphertext export; no login, model request, or domain mutation."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ops" / "deploy"))
from live_diagnostic_config import KEYS


class ExportFailure(Exception):
    """Only these operator-facing, constant failure classes may leave the host."""


def failure_code(exc: Exception) -> str:
    # Never echo exception text, URLs, paths, lease keys, session or account state.
    if (type(exc) is ExportFailure and len(exc.args) == 1
            and type(exc.args[0]) is str and exc.args[0] in {
        "checkout", "tracked-tree", "interpreter", "public-api",
        "public-web", "metadata", "bootstrap", "grant",
        "protected-read", "deadline", "record-integrity", "serialization", "preflight",
    }):
        return exc.args[0]
    return "internal"


def load_metadata(path: Path) -> dict[str, str]:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, encoding="utf-8") as handle:
        info = os.fstat(handle.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 4096):
            raise ValueError("diagnostic_metadata_invalid")
        result = {}
        for line in handle:
            parts = shlex.split(line)
            if len(parts) != 2 or parts[0] != "export" or "=" not in parts[1]:
                raise ValueError("diagnostic_metadata_invalid")
            key, value = parts[1].split("=", 1)
            if key not in KEYS or key in result:
                raise ValueError("diagnostic_metadata_invalid")
            result[key] = value
    if set(result) != set(KEYS):
        raise ValueError("diagnostic_metadata_invalid")
    return result


def verify_checkout(release_sha: str) -> None:
    try:
        verify_local(release_sha)
    except ExportFailure:
        raise
    except Exception:
        raise ExportFailure("checkout") from None
    for surface, stage in (("/api/health", "public-api"), ("/build-info.json", "public-web")):
        try:
            verify_public(surface, release_sha)
        except Exception:
            raise ExportFailure(stage) from None


def verify_local(release_sha: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", release_sha):
        raise ValueError("diagnostic_release_invalid")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    marker = (ROOT / "ops/deploy/production/LAST_GOOD_COMMIT").read_text().strip()
    if head != release_sha or marker != release_sha:
        raise ValueError("diagnostic_release_mismatch")
    if subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "backend", "ops"],
                      cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        raise ExportFailure("tracked-tree")
    requirements = ROOT / "backend/fomoofficer-backend/backend/requirements.txt"
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()[:16]
    expected = ROOT / ".venvs" / f"backend-production-{digest}"
    if Path(sys.prefix).resolve() != expected.resolve():
        raise ExportFailure("interpreter")


def verify_public(surface: str, release_sha: str) -> None:
    request = Request("https://fomoofficer.com" + surface + "?release=" + release_sha,
                      headers={"Cache-Control": "no-cache", "Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        data = json.load(response)
        build = data.get("build", {}) if surface == "/api/health" else data
        if response.status != 200 or build.get("commit_sha") != release_sha:
            raise ValueError("diagnostic_public_release_mismatch")
        if surface == "/api/health" and data.get("status") != "ok":
            raise ValueError("diagnostic_public_health_invalid")


async def snapshot(args: argparse.Namespace) -> dict:
    verify_checkout(args.release_sha)
    try:
        metadata = load_metadata(ROOT / "ops/deploy/.live_diagnostic_metadata.env")
    except Exception:
        raise ExportFailure("metadata") from None
    os.environ.update(metadata)
    os.environ["TRADAMIND_BUILD_COMMIT_SHA"] = args.release_sha
    os.environ["APP_ENV"] = "production"
    logging.disable(logging.CRITICAL)
    sys.path.insert(0, str(ROOT / "backend/fomoofficer-backend"))
    try:
        from backend.services.finn_live_diagnostic_store import export_snapshot
    except Exception:
        raise ExportFailure("bootstrap") from None
    try:
        return await asyncio.wait_for(export_snapshot(
            lease_ref=args.lease_ref, expected_source_sha=args.release_sha,
            expected_recipient_fingerprint=args.recipient_fingerprint), timeout=20)
    except asyncio.TimeoutError:
        raise ExportFailure("deadline") from None
    except ValueError as exc:
        # Keep lookup, owner/session, reference and binding denials indistinguishable.
        if exc.args == ("diagnostic_export_inactive",):
            raise ExportFailure("grant") from None
        if type(exc) is ValueError and exc.args in (("diagnostic_export_event_count_invalid",),
                        ("diagnostic_export_over_budget",), ("diagnostic_export_record_invalid",)):
            raise ExportFailure("record-integrity") from None
        raise ExportFailure("protected-read") from None
    except Exception:
        raise ExportFailure("protected-read") from None


def check_empty(result: dict, args: argparse.Namespace) -> None:
    expected = {
        "version": 1, "lease_reference": args.lease_ref, "source_sha": args.release_sha,
        "recipient_fingerprint": args.recipient_fingerprint, "run_count": 0,
        "event_count": 0, "capture_status": "incomplete", "runs": [],
    }
    if (type(result) is not dict or result != expected or
            any(type(result[key]) is not int for key in ("version", "run_count", "event_count"))):
        raise ExportFailure("preflight")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--release-sha", required=True)
    parser.add_argument("--lease-ref", required=True)
    parser.add_argument("--recipient-fingerprint", required=True)
    parser.add_argument("--preflight", choices=("true", "false"), default="false")
    args = parser.parse_args()
    if (not re.fullmatch(r"[A-Za-z0-9_-]{32}", args.lease_ref)
            or not re.fullmatch(r"[0-9a-f]{64}", args.recipient_fingerprint)):
        print("Diagnostic export rejected.", file=sys.stderr)
        return 1
    try:
        result = asyncio.run(snapshot(args))
        # Run the identical protected read before each fresh conversation.
        # Neither an incomplete real capture nor an arbitrary object is an empty lease.
        if args.preflight == "true":
            check_empty(result, args)
        # Only the reviewed encrypted-store projection can reach stdout.
        try:
            payload = json.dumps(result, ensure_ascii=True, separators=(",", ":"))
        except (TypeError, ValueError):
            raise ExportFailure("serialization") from None
    except Exception as exc:
        print(f"Diagnostic export unavailable [{failure_code(exc)}]; no evidence was exported.", file=sys.stderr)
        return 1
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
