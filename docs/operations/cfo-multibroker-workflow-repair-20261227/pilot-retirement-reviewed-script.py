#!/usr/bin/env python3
"""One separately authorized Ops retirement; never logs or restores a grant."""
import argparse, fcntl, json, os, re, stat, subprocess, tempfile
from pathlib import Path
KEY = 'FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT'
EXPECTED = '4111ba28a47ed20306bc55e18e3b8435e54453b4'
PATTERN = re.compile(rb'(?m)^([ \t]*(?:export[ \t]+)?)FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT[ \t]*=[^\r\n]*')

def replacement(data):
    matches = list(PATTERN.finditer(data))
    if len(matches) != 1:
        raise ValueError('pilot_assignment_not_unique')
    m = matches[0]
    simple = rb"[ \t]*(?:export[ \t]+)?FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT[ \t]*=(?:[0-9]+:[0-9]+|'(?:[0-9]+:[0-9]+)?'|\"(?:[0-9]+:[0-9]+)?\")[ \t]*"
    if re.fullmatch(simple, m.group(0)) is None:
        raise ValueError('pilot_assignment_not_simple_literal')
    result = data[:m.start()] + m.group(1) + KEY.encode() + b"=''" + data[m.end():]
    if data[:m.start()] != result[:m.start()] or data[m.end():] != result[m.start()+len(m.group(1))+len(KEY)+3:]:
        raise ValueError('unrelated_bytes_changed')
    return result

def effective_empty(path):
    env = dict(os.environ)
    env.pop(KEY, None)
    command = 'set +x; source "$1" >/dev/null 2>&1 || exit 41; test "${FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT+x}" = x && test -z "$FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT"'
    p = subprocess.run(['bash','--noprofile','--norc','-c',command,'pilot-check',str(path)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
    return p.returncode == 0

def retire(path, apply=False):
    parent = path.parent.lstat()
    if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid() or stat.S_IMODE(parent.st_mode) & 0o077:
        raise ValueError('protected_parent_boundary')
    with path.open('rb') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        before = os.fstat(handle.fileno())
        current = path.lstat()
        if not stat.S_ISREG(current.st_mode) or current.st_nlink != 1 or current.st_uid != os.getuid() or stat.S_IMODE(current.st_mode) != 0o600 or (current.st_dev,current.st_ino) != (before.st_dev,before.st_ino):
            raise ValueError('protected_file_boundary')
        original = handle.read()
        candidate = replacement(original)
        fd, name = tempfile.mkstemp(prefix='.pilot-retirement-',dir=path.parent)
        temp = Path(name)
        try:
            os.fchown(fd,before.st_uid,before.st_gid)
            os.fchmod(fd,0o600)
            with os.fdopen(fd,'wb') as out:
                out.write(candidate); out.flush(); os.fsync(out.fileno())
            if subprocess.run(['bash','-n',str(temp)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode or not effective_empty(temp):
                raise ValueError('candidate_effective_pilot_not_empty')
            latest = path.lstat()
            fields = ('st_dev','st_ino','st_uid','st_gid','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
            if any(getattr(latest,k) != getattr(current,k) for k in fields) or path.read_bytes() != original:
                raise ValueError('protected_file_concurrent_change')
            changed = candidate != original
            if apply and changed:
                os.replace(temp,path)
                parentfd=os.open(str(path.parent),os.O_RDONLY)
                try: os.fsync(parentfd)
                finally: os.close(parentfd)
            if apply and not effective_empty(path):
                raise ValueError('post_retirement_pilot_not_empty')
            return {'check':'exact_live_pilot_retirement','apply':apply,'changed':changed if apply else False,'candidate_effectively_empty':True,'protected_effectively_empty':effective_empty(path),'unrelated_bytes_preserved':True,'private_mode_preserved':True,'no_grant_backup_written':True}
        finally:
            temp.unlink(missing_ok=True)

if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--apply',action='store_true'); args=parser.parse_args()
    try:
        if subprocess.check_output(['git','-C','/home/ubuntu/fomoofficer','rev-parse','HEAD'],text=True).strip()!=EXPECTED:
            raise ValueError('runtime_sha_mismatch')
        print(json.dumps(retire(Path('/home/ubuntu/.secrets/trading.env'),args.apply),sort_keys=True))
    except Exception:
        raise SystemExit('exact_pilot_retirement_failed_closed') from None
