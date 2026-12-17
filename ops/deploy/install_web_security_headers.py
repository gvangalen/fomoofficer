#!/usr/bin/env python3
"""Preview by default. Apply reviewed HTTPS server includes with nginx validation."""
import argparse
import difflib
import os
from pathlib import Path
import re
import subprocess
import tempfile

INCLUDE = '    include /etc/nginx/snippets/fomo-security-headers.conf;\n'


def add_https_includes(source):
    lines = source.splitlines(keepends=True)
    result, block, depth = [], None, 0
    for line in lines:
        if block is None and re.match(r'^\s*server\s*\{\s*$', line):
            block = []
            depth = 0
        if block is None:
            result.append(line)
            continue
        block.append(line)
        depth += line.count('{') - line.count('}')
        if depth == 0:
            tls_lines = [i for i, item in enumerate(block)
                         if re.search(r'^\s*listen\s+(?:\[::\]:)?443\s+.*\bssl\b', item)]
            if tls_lines and 'snippets/fomo-security-headers.conf' not in ''.join(block):
                block.insert(tls_lines[0] + 1, INCLUDE)
            result.extend(block)
            block = None
    if block is not None:
        raise ValueError('Unbalanced nginx server block; no configuration changed')
    return ''.join(result)


def atomic_write(path, content):
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as handle:
        handle.write(content)
        temp = Path(handle.name)
    temp.chmod(mode)
    os.replace(temp, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('configs', nargs='+', type=Path, help='Explicitly reviewed nginx site files')
    parser.add_argument('--apply', action='store_true', help='Install, nginx -t, then reload; requires root')
    args = parser.parse_args()
    snippet = Path('/etc/nginx/snippets/fomo-security-headers.conf')
    source = Path(__file__).with_name('nginx') / 'security-headers.conf'
    changes = {path.resolve(): add_https_includes(path.read_text()) for path in args.configs}
    for path, content in changes.items():
        print(''.join(difflib.unified_diff(path.read_text().splitlines(True), content.splitlines(True),
                                         fromfile=str(path), tofile=str(path))), end='')
    if not args.apply:
        print('Preview only: no files changed. Apply only after reviewing all TLS sites and overrides.')
        return
    if os.geteuid() != 0:
        raise SystemExit('--apply requires root')
    backups = {path: path.read_text() if path.exists() else None for path in [*changes, snippet]}
    try:
        atomic_write(snippet, source.read_text())
        for path, content in changes.items():
            atomic_write(path, content)
        subprocess.run(['nginx', '-t'], check=True)
        subprocess.run(['systemctl', 'reload', 'nginx'], check=True)
    except BaseException:
        for path, content in backups.items():
            if content is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, content)
        subprocess.run(['nginx', '-t'], check=False)
        subprocess.run(['systemctl', 'reload', 'nginx'], check=False)
        raise


if __name__ == '__main__':
    main()
