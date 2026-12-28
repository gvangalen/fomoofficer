"""Fail-closed preflight for an owner-dispatched production deploy.

This verifies the exact current main commit and its successful push CI. It
does not read protected QA fixture identity or deploy anything.
"""

from __future__ import annotations

import json
import os
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def valid_request_context(env: dict[str, str]) -> bool:
    repository = env.get("GITHUB_REPOSITORY", "")
    return bool(
        re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository)
        and env.get("GITHUB_REF") == "refs/heads/main"
        and env.get("GITHUB_ACTOR") == repository.split("/", 1)[0]
        and re.fullmatch(r"[0-9a-f]{40}", env.get("RELEASE_SHA", ""))
    )


def valid_release(release_sha: str, repository: str, branch: dict, runs: dict) -> bool:
    if ((branch.get("object") or {}).get("sha") != release_sha
            or (branch.get("object") or {}).get("type") != "commit"):
        return False
    return any(
        run.get("head_sha") == release_sha
        and run.get("head_branch") == "main"
        and run.get("event") == "push"
        and run.get("status") == "completed"
        and run.get("conclusion") == "success"
        and (run.get("head_repository") or {}).get("full_name") == repository
        for run in runs.get("workflow_runs", [])
        if isinstance(run, dict)
    )


def github_json(url: str, token: str) -> dict:
    request = Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urlopen(request, timeout=15) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError("unexpected GitHub API shape")
    return payload


def main() -> int:
    env = os.environ
    token = env.get("GITHUB_TOKEN", "")
    if not valid_request_context(env) or not token:
        print("Manual deploy preflight rejected request context.", file=sys.stderr)
        return 1
    repository = env["GITHUB_REPOSITORY"]
    release_sha = env["RELEASE_SHA"]
    base = f"https://api.github.com/repos/{repository}"
    query = urlencode({"branch": "main", "event": "push", "head_sha": release_sha,
                       "status": "success", "per_page": "100"})
    try:
        branch = github_json(f"{base}/git/ref/heads/main", token)
        runs = github_json(f"{base}/actions/workflows/ci.yml/runs?{query}", token)
    except Exception:
        print("Manual deploy preflight could not verify main CI.", file=sys.stderr)
        return 1
    if not valid_release(release_sha, repository, branch, runs):
        print("Manual deploy preflight found no matching successful main CI.", file=sys.stderr)
        return 1
    print("Manual deploy preflight verified exact main revision and push CI.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
