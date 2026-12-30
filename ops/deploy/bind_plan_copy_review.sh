#!/usr/bin/env bash
# Sourced server-side only. No account data is accepted from CI.
set +x
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo "This release binding must be sourced." >&2
  exit 1
fi
export PLAN_COPY_WRITERS=""
export PLAN_COPY_REVIEW_OWNER=""
bind_plan_copy_review() {
  local request="${1:-0}" owner="${FINN_QA_USER_ID:-}" smoke="${FINN_BUILD_SMOKE_USER_ID:-}"
  [[ "$request" == 0 ]] && return 0
  [[ "$request" == 1 && "${APP_ENV:-}" == production ]] || return 1
  [[ "$owner" =~ ^[1-9][0-9]{0,9}$ ]] && (( 10#$owner <= 2147483647 )) || return 1
  if [[ -n "$smoke" ]]; then
    [[ "$smoke" =~ ^[1-9][0-9]{0,9}$ && "$owner" != "$smoke" ]] || return 1
    (( 10#$smoke <= 2147483647 )) || return 1
  fi
  export PLAN_COPY_WRITERS=qa_only
  export PLAN_COPY_REVIEW_OWNER="$owner"
}
if ! bind_plan_copy_review "${1:-0}"; then
  unset -f bind_plan_copy_review
  echo "Protected plan review group is unavailable." >&2
  return 1
fi
unset -f bind_plan_copy_review
