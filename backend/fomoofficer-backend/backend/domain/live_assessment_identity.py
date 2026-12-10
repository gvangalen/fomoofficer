"""Canonical parent fingerprint shared by the sync worker and async preflight."""

import hashlib
import json


def exact_live_parent_hash(parents: dict) -> str:
    canonical = json.dumps(
        {key: parents[key] for key in ("bot", "strategy", "setup", "market")},
        sort_keys=True, separators=(",", ":"), default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
