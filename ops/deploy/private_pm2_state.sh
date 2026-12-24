#!/usr/bin/env bash
# Operations-only state: never export probe payloads into deployment artifacts.
set +x
prepare_private_pm2_state() {
  umask 077
  export PM2_HOME="${PM2_HOME:-$HOME/.pm2}"
  python3 - "$PM2_HOME" <<'PY_PRIVATE'
import os, stat, sys
from pathlib import Path
p = Path(sys.argv[1])
try:
    if not p.is_absolute():
        raise ValueError()
    if not p.exists() and not p.is_symlink():
        p.mkdir(mode=0o700)
    s = p.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid != os.getuid():
        raise ValueError()
    p.chmod(0o700)
    for name in ('dump.pm2', 'dump.pm2.bak'):
        f = p / name
        if f.exists() or f.is_symlink():
            s = f.lstat()
            if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_nlink != 1:
                raise ValueError()
            f.chmod(0o600)
except (OSError, ValueError):
    raise SystemExit('PM2 private-state boundary failed') from None
PY_PRIVATE
}
init_private_pm2_probes() {
  prepare_private_pm2_state || return 1
  PM2_PROBE_DIR="$(mktemp -d "${TMPDIR:-/tmp}/fomo-pm2-probes.XXXXXX")" || return 1
  chmod 700 "$PM2_PROBE_DIR"
}
private_pm2_inventory() {
  set +x
  PM2_INVENTORY_FILE="$(mktemp "$PM2_PROBE_DIR/inventory.XXXXXX")" || return 1
  export PM2_INVENTORY_FILE
  chmod 600 "$PM2_INVENTORY_FILE"
  pm2 jlist >"$PM2_INVENTORY_FILE"
}
cleanup_private_pm2_probes() {
  if [[ -n "${PM2_PROBE_DIR:-}" ]]; then
    rm -rf -- "$PM2_PROBE_DIR"
    unset PM2_PROBE_DIR PM2_INVENTORY_FILE
  fi
}
save_private_pm2_state() {
  set +x
  prepare_private_pm2_state || return 1
  pm2 save --force || return 1
  prepare_private_pm2_state || return 1
  # Rotate twice so rollback/default-off cannot leave an older canary in .bak.
  pm2 save --force || return 1
  prepare_private_pm2_state
}
