"""First-time, operator-only mailbox binding. No HTTP endpoint and no messages sent."""
import getpass
import json
import os
import stat
import sys
import tempfile
import warnings
from pathlib import Path

from cryptography.fernet import Fernet
from sqlalchemy import text

from backend.services import support_mail as mail
from backend.services import support_settings as settings


def select_owner(conn, address):
    if not mail.safe_address(address):
        raise ValueError()
    return conn.execute(text("""
        SELECT id FROM users WHERE lower(email) = :address AND role = 'admin'
          AND is_active IS TRUE AND email_verified_at IS NOT NULL AND deletion_requested_at IS NULL
          AND email_verification_blocked_at IS NULL
    """), {'address': address.lower()}).scalar_one()


def install(owner, password):
    if (os.getenv('APP_ENV') != 'production' or any(k.startswith('SUPPORT_') for k in os.environ)
            or not isinstance(password, str) or not password.isascii() or not password.isprintable()
            or not 1 <= len(password.strip()) <= 256 or password != password.strip()
            or type(owner) is not int or not 0 < owner <= 2147483647):
        raise ValueError()
    folder = settings.DIRECTORY
    folder.mkdir(mode=0o700, exist_ok=True)
    metadata = folder.lstat()
    path = folder / settings.PROFILE
    if (folder.resolve() != folder or not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid()
            or stat.S_IMODE(metadata.st_mode) != 0o700 or os.path.lexists(path)):
        raise ValueError()
    # Probe the dedicated connection without fetching, flagging or sending mail.
    box = mail.Mailbox('support@fomoofficer.com', 'mail.mijndomein.nl', 'mail.mijndomein.nl',
                       'support@fomoofficer.com', password, password, True)
    mail.check_login(box, outgoing=True)
    value = dict(owner=owner, password=password, key=Fernet.generate_key().decode('ascii'),
                 release=True, poll=False)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        file = Path(temp) / 'new'
        with file.open('xb') as output:
            os.fchmod(output.fileno(), 0o600)
            output.write(json.dumps(value).encode('ascii'))
            output.flush()
            os.fsync(output.fileno())
        # Atomic create-only. Never replace a live identity, cursor or content key.
        os.link(file, path)
        file.unlink()


def main():
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise ValueError()
    from backend.infrastructure.database import sync_engine
    warnings.simplefilter('error', getpass.GetPassWarning)
    print('FOMO Beheer · alleen support@fomoofficer.com. Geen automatische verzending.')
    print('Voer je eigen eerder geverifieerde FOMO-beheeradres in. Dit account krijgt als enige toegang.')
    address = getpass.getpass('Mijn eigen beheeradres (verborgen): ').strip()
    with sync_engine.connect().execution_options(hide_parameters=True) as db:
        with db.begin():
            db.execute(text('SET TRANSACTION READ ONLY'))
            owner = select_owner(db, address)
    print('Gecontroleerd beheerdersaccount. Het appwachtwoord geeft de server toegang tot deze postbus.')
    print('Zodra je koppelt kun je zelf mail ophalen. Je keurt elk antwoord apart goed en verstuurt het zelf.')
    password = getpass.getpass('Appwachtwoord postbus (verborgen, nooit je domeinwachtwoord): ')
    if input('Typ KOPPELEN voor deze postbus en je eigen beheeraccount: ') != 'KOPPELEN':
        return 2
    install(owner, password)
    print('support_binding_ready')
    return 0


if __name__ == '__main__':
    os.umask(0o077)
    try:
        raise SystemExit(main())
    except (Exception, KeyboardInterrupt):
        print('Koppeling gestopt. Controleer account, appwachtwoord en bestaande configuratie.', file=sys.stderr)
        raise SystemExit(1) from None
