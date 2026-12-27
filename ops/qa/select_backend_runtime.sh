#!/usr/bin/env bash
# Read-only selection of the already deployed, locked production interpreter.
set +x
set -euo pipefail
# Interpreter selection must not import user-site or a stale Python home/path.
export PYTHONNOUSERSITE=1
unset PYTHONHOME PYTHONPATH

root="${1:?repository root required}"
root="$(cd "$root" && pwd -P)"
requirements="$root/backend/fomoofficer-backend/backend/requirements.txt"
digest="$(sha256sum "$requirements" | awk '{print $1}')"
expected="$root/.venvs/backend-production-${digest:0:16}"
if [ ! -x "$expected/bin/python" ] || [ ! -f "$expected/.requirements.sha256" ] \
    || [ "$(cat "$expected/.requirements.sha256")" != "$digest" ]; then
  echo 'qa_complete_backend_runtime_unavailable' >&2
  exit 1
fi
export APP_ENV=production
export BACKEND_RUNTIME_REQUIRE_EXISTING=1
source "$root/ops/deploy/prepare_backend_runtime.sh" "$root" production
if [ "$BACKEND_PYTHON_BIN" != "$expected/bin/python" ]; then
  echo 'qa_backend_runtime_mismatch' >&2
  exit 1
fi
printf '%s\n' "$BACKEND_PYTHON_BIN"
