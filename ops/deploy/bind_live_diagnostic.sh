#!/usr/bin/env bash
# Source only after the trusted release checkout and protected env load.
set +x
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo 'This diagnostic binding must be sourced.' >&2
  exit 1
fi
diagnostic_python=python3
if [[ "${LIVE_DIAGNOSTIC_REQUEST:-0}" == 1 ]]; then
  diagnostic_digest="$(sha256sum backend/fomoofficer-backend/backend/requirements.txt | cut -c1-16)"
  diagnostic_python="$PWD/.venvs/backend-production-$diagnostic_digest/bin/python"
  test -x "$diagnostic_python" || return 1
fi
if ! "$diagnostic_python" -I -B ./ops/deploy/live_diagnostic_config.py \
  --output ./ops/deploy/.live_diagnostic_metadata.env; then
  return 1
fi
# The writer accepts only fixed keys and canonical quoted values and writes
# mode0600 atomically. No values are echoed by this source boundary.
source ./ops/deploy/.live_diagnostic_metadata.env
