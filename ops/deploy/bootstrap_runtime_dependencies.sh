#!/bin/bash
set -euo pipefail

REPO_ROOT="${1:-$(cd "$(dirname "$0")/../.." && pwd)}"
STATE_DIR="${REPO_ROOT}/ops/deploy/.runtime-deps"
BACKEND_REQUIREMENTS="${REPO_ROOT}/backend/fomoofficer-backend/backend/requirements.txt"
FRONTEND_DIR="${REPO_ROOT}/frontend/fomoofficer-web"
FRONTEND_LOCKFILE="${FRONTEND_DIR}/package-lock.json"

source "${REPO_ROOT}/ops/deploy/prepare_backend_runtime.sh" "${REPO_ROOT}" "${APP_ENV:-production}"

mkdir -p "${STATE_DIR}"

backend_hash_file="${BACKEND_VENV_DIR}/.requirements.sha256"
frontend_hash_file="${STATE_DIR}/frontend-package-lock.sha256"
playwright_hash_file="${STATE_DIR}/playwright-chromium.sha256"

file_hash() {
  sha256sum "$1" | awk '{print $1}'
}

python_modules_ok() {
  "${BACKEND_PYTHON_BIN}" - <<'PY'
import importlib.util
import sys

required = ("email_validator", "playwright", "faiss")
required += ("celery", "fastapi", "starlette", "pydantic", "asyncpg", "psycopg2")
missing = [name for name in required if importlib.util.find_spec(name) is None]
sys.exit(1 if missing else 0)
PY
}

backend_hash="$(file_hash "${BACKEND_REQUIREMENTS}")"
frontend_hash="$(file_hash "${FRONTEND_LOCKFILE}")"

backend_needs_install=false
if [ ! -f "${backend_hash_file}" ] || [ "$(cat "${backend_hash_file}")" != "${backend_hash}" ]; then
  backend_needs_install=true
elif ! python_modules_ok; then
  backend_needs_install=true
fi

if [ "${backend_needs_install}" = "true" ]; then
  echo "📦 Installing backend Python dependencies..."
  "${BACKEND_PYTHON_BIN}" -m pip install --require-hashes -r "${BACKEND_REQUIREMENTS}"
  "${BACKEND_PYTHON_BIN}" -m pip check
  printf '%s\n' "${backend_hash}" > "${backend_hash_file}"
fi

# Check the actual server protocol, not merely the installed redis-py client.
"${BACKEND_PYTHON_BIN}" "${REPO_ROOT}/ops/deploy/check_backend_broker_version.py"

frontend_needs_install=false
if [ ! -d "${FRONTEND_DIR}/node_modules" ]; then
  frontend_needs_install=true
elif [ ! -f "${frontend_hash_file}" ] || [ "$(cat "${frontend_hash_file}")" != "${frontend_hash}" ]; then
  frontend_needs_install=true
fi

if [ "${frontend_needs_install}" = "true" ]; then
  echo "📦 Installing frontend Node dependencies..."
  (
    cd "${FRONTEND_DIR}"
    npm ci --no-audit --no-fund
  )
  printf '%s\n' "${frontend_hash}" > "${frontend_hash_file}"
fi

playwright_needs_install=false
if [ ! -f "${playwright_hash_file}" ] || [ "$(cat "${playwright_hash_file}")" != "${backend_hash}" ]; then
  playwright_needs_install=true
fi

playwright_runtime_ok() {
  "${BACKEND_PYTHON_BIN}" - <<'PY'
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )
    browser.close()
PY
}

# A downloaded browser binary can still fail at launch when OS libraries are
# missing. The PDF endpoint needs a working Chromium runtime, not just files.
if ! playwright_runtime_ok >/dev/null 2>&1; then
  playwright_needs_install=true
fi

if [ "${playwright_needs_install}" = "true" ]; then
  echo "🎭 Ensuring Playwright Chromium runtime is installed..."
  "${BACKEND_PYTHON_BIN}" -m playwright install chromium
  "${BACKEND_PYTHON_BIN}" -m playwright install-deps chromium
  playwright_runtime_ok
  printf '%s\n' "${backend_hash}" > "${playwright_hash_file}"
fi
