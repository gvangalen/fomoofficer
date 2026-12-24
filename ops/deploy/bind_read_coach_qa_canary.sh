#!/usr/bin/env bash
# Source in the remote deploy shell after the protected environment is loaded.
# Derived binding stays only in Operations-protected server PM2 state.
# Disable inherited tracing before touching private values.
set +x

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo 'This deploy binding must be sourced.' >&2
  exit 1
fi

bind_read_coach_qa_canary() {
  local request="${1:-0}"
  local qa_id="${FINN_QA_USER_ID:-}"
  local smoke_id="${FINN_BUILD_SMOKE_USER_ID:-}"
  export FINN_READ_COACH_CANARY_ENABLED=0
  export FINN_READ_COACH_CANARY_OWNER_IDS=""
  if [[ "$request" != 0 && "$request" != 1 ]]; then
    echo 'Invalid QA canary deployment request.' >&2
    return 1
  fi
  if [[ "$request" == 1 ]]; then
    if [[ "${APP_ENV:-}" != production ]]; then
      echo 'QA canary binding is production-only.' >&2
      return 1
    fi
    if [[ ! "$qa_id" =~ ^[1-9][0-9]{0,9}$ ]] || (( 10#$qa_id > 2147483647 )); then
      echo 'Protected QA owner binding is unavailable or invalid.' >&2
      return 1
    fi
    if [[ -n "$smoke_id" ]] && { [[ ! "$smoke_id" =~ ^[1-9][0-9]{0,9}$ ]] || (( 10#$smoke_id > 2147483647 )); }; then
      echo 'Build smoke owner binding is invalid.' >&2
      return 1
    fi
    if [[ -n "$smoke_id" && "$qa_id" == "$smoke_id" ]]; then
      echo 'Protected QA owner must differ from Build smoke owner.' >&2
      return 1
    fi
    export FINN_READ_COACH_CANARY_OWNER_IDS="$qa_id"
    export FINN_READ_COACH_CANARY_ENABLED=1
  fi
  unset FINN_QA_USER_ID
  unset qa_id smoke_id
}

if ! bind_read_coach_qa_canary "${1:-0}"; then
  unset FINN_QA_USER_ID
  unset -f bind_read_coach_qa_canary
  return 1
fi
unset -f bind_read_coach_qa_canary
