#!/usr/bin/env bash
# Source this file so migrations and PM2 share the exact isolated interpreter.
set -euo pipefail

prepare_backend_runtime() {
  local root="${1:?repository root required}" environment="${2:-${APP_ENV:-production}}" base digest expected
  case "$environment" in production|staging) ;; *) echo 'Unsupported backend environment' >&2; return 1;; esac
  # Check the operator-provisioned runtime before creating any files/installing packages.
  base="${BACKEND_BASE_PYTHON_BIN:-python3.11}"
  "$base" -c 'import sys; assert sys.version_info >= (3, 11), "Backend requires operator-provisioned Python >=3.11"' || {
    echo 'Provision Python >=3.11 with venv support before deployment; no runtime installation was attempted.' >&2
    return 1
  }
  digest="$(sha256sum "$root/backend/fomoofficer-backend/backend/requirements.txt" | awk '{print $1}')"
  expected="$root/.venvs/backend-$environment-${digest:0:16}"
  if [ -n "${BACKEND_VENV_DIR:-}" ] && [ "$BACKEND_VENV_DIR" != "$expected" ]; then
    echo 'BACKEND_VENV_DIR must match this environment and locked dependency revision' >&2; return 1
  fi
  if [ -n "${BACKEND_PYTHON_BIN:-}" ] && [ "$BACKEND_PYTHON_BIN" != "$expected/bin/python" ]; then
    echo 'BACKEND_PYTHON_BIN must use the selected isolated runtime' >&2; return 1
  fi
  if [ -n "${CELERY_BIN:-}" ] && [ "$CELERY_BIN" != "$expected/bin/celery" ]; then
    echo 'CELERY_BIN may not select a global or different runtime' >&2; return 1
  fi
  export BACKEND_VENV_DIR="$expected"
  export BACKEND_PYTHON_BIN="$expected/bin/python"
  export PYTHONNOUSERSITE=1
  unset PYTHONHOME PYTHONPATH
  if [ ! -x "$BACKEND_PYTHON_BIN" ]; then
    if [ "${BACKEND_RUNTIME_REQUIRE_EXISTING:-0}" = 1 ]; then
      echo 'Rollback runtime missing; perform a validated forward deployment instead.' >&2; return 1
    fi
    "$base" -m venv "$expected"
  fi
  "$BACKEND_PYTHON_BIN" -c 'import sys,site; assert sys.version_info >= (3,11); assert sys.prefix != sys.base_prefix; assert not site.ENABLE_USER_SITE; import pathlib; assert pathlib.Path(sys.prefix).resolve() == pathlib.Path(sys.argv[1]).resolve()' "$expected"
  if grep -Eiq '^include-system-site-packages[[:space:]]*=[[:space:]]*true' "$expected/pyvenv.cfg"; then
    echo 'Backend runtime must not inherit global site-packages' >&2; return 1
  fi
  export PATH="$expected/bin:$PATH"
}
prepare_backend_runtime "$@"
