#!/usr/bin/env python3
"""Preview/apply private HTTPS egress denial for the dedicated application UID.

Only TCP/443 is affected: local PostgreSQL/Redis/API traffic keeps its own
ports. This complements the mandatory destination+DNS+TLS checks in webpush.
Copy this reviewed file to a root-owned path before any privileged automation.
"""
import argparse
import shlex
import subprocess

V4 = ['0.0.0.0/8', '10.0.0.0/8', '100.64.0.0/10', '127.0.0.0/8',
      '169.254.0.0/16', '172.16.0.0/12', '192.0.0.0/24', '192.0.2.0/24',
      '192.168.0.0/16', '198.18.0.0/15', '198.51.100.0/24', '203.0.113.0/24',
      '224.0.0.0/4', '240.0.0.0/4']
V6 = ['::/128', '::1/128', '::ffff:0:0/96', '64:ff9b::/96', '64:ff9b:1::/48',
      '100::/64', '2001::/32', '2001:db8::/32', '2002::/16',
      'fc00::/7', 'fe80::/10', 'fec0::/10', 'ff00::/8']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--uid', type=int, required=True)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true')
    mode.add_argument('--remove', action='store_true')
    args = p.parse_args()
    if args.uid <= 0:
        p.error('Use the non-root application UID')
    chain = f'FOMO_PUSH_{args.uid}'
    families = [('iptables', V4), ('ip6tables', V6)]
    hook = ['OUTPUT', '-m', 'owner', '--uid-owner', str(args.uid), '-p', 'tcp', '--dport', '443', '-j', chain]
    if not (args.apply or args.remove):
        for binary, networks in families:
            print(shlex.join([binary, '-I', *hook]))
            for network in networks:
                print(shlex.join([binary, '-A', chain, '-d', network, '-j', 'REJECT']))
        return
    if __import__('os').geteuid() != 0:
        p.error('Applying or removing firewall policy requires root')
    # Serialize our own updates; never snapshot/restore unrelated firewall rules.
    import fcntl
    with open(f'/run/lock/fomo-webpush-{args.uid}.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        update_families(families, chain, hook, remove=args.remove)


def _chain_rules(binary, chain):
    result = subprocess.run([binary, '-w', '-S', chain], capture_output=True, text=True)
    if result.returncode:
        return None
    return [line for line in result.stdout.splitlines() if line.startswith('-A ')]


def _replace_chain(binary, chain, rules):
    # Flush only this named chain inside one table transaction. --noflush keeps
    # all unrelated chains/rules; COMMIT publishes the complete replacement.
    payload = '*filter\n:' + chain + ' - [0:0]\n-F ' + chain + '\n' + '\n'.join(rules) + '\nCOMMIT\n'
    subprocess.run([binary + '-restore', '-w', '--noflush'], input=payload, text=True, check=True)


def update_families(families, chain, hook, *, remove=False):
    backups = {}
    # Verify both families and tools before mutating either one.
    for binary, _ in families:
        subprocess.run([binary, '-w', '-S', 'OUTPUT'], capture_output=True, check=True)
        subprocess.run([binary + '-restore', '--version'], capture_output=True, check=True)
        backups[binary] = (_chain_rules(binary, chain),
                           subprocess.run([binary, '-w', '-C', *hook], capture_output=True).returncode == 0)
    try:
        for binary, networks in families:
            old_rules, hooked = backups[binary]
            if remove:
                if hooked:
                    subprocess.run([binary, '-w', '-D', *hook], check=True)
                if old_rules is not None:
                    subprocess.run([binary, '-w', '-F', chain], check=True)
                    subprocess.run([binary, '-w', '-X', chain], check=True)
            else:
                rules = ['-A ' + chain + ' -d ' + network + ' -j REJECT' for network in networks]
                _replace_chain(binary, chain, rules + ['-A ' + chain + ' -j RETURN'])
                if not hooked:
                    subprocess.run([binary, '-w', '-I', *hook], check=True)
    except BaseException:
        restore_errors = []
        for binary, _ in reversed(families):
            old_rules, was_hooked = backups[binary]
            try:
                now_hooked = subprocess.run([binary, '-w', '-C', *hook], capture_output=True).returncode == 0
                if now_hooked and not was_hooked:
                    subprocess.run([binary, '-w', '-D', *hook], check=True)
                if old_rules is not None:
                    _replace_chain(binary, chain, old_rules)
                    if was_hooked and not now_hooked:
                        subprocess.run([binary, '-w', '-I', *hook], check=True)
                elif _chain_rules(binary, chain) is not None:
                    subprocess.run([binary, '-w', '-F', chain], check=True)
                    subprocess.run([binary, '-w', '-X', chain], check=True)
            except Exception as error:
                restore_errors.append(binary + ': ' + type(error).__name__)
        if restore_errors:
            raise RuntimeError('Firewall rollback requires operator recovery: ' + ', '.join(restore_errors))
        raise


if __name__ == '__main__':
    main()
