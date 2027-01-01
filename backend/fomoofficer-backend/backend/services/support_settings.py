"""Production-only Mijndomein profile. Never load a general application secret."""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path

from cryptography.fernet import Fernet

DIRECTORY = Path.home() / '.secrets' / 'fomo-support'
PROFILE = 'mijndomein.json'


def _read_private():
    """Never follow links, accept shared files or blend a partial profile with env."""
    flags = os.O_RDONLY | os.O_NOFOLLOW
    directory = os.open(DIRECTORY, flags | os.O_DIRECTORY)
    try:
        folder = os.fstat(directory)
        if folder.st_uid != os.getuid() or stat.S_IMODE(folder.st_mode) != 0o700:
            raise ValueError()
        fd = os.open(PROFILE, flags | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1
                    or stat.S_IMODE(info.st_mode) != 0o600 or not 1 <= info.st_size <= 4096):
                raise ValueError()
            value = json.loads(stream.read(4097))
        if (type(value) is not dict or set(value) != {'owner', 'password', 'key', 'release', 'poll'}
                or type(value['owner']) is not int or not 0 < value['owner'] <= 2147483647
                or type(value['release']) is not bool or type(value['poll']) is not bool
                or not isinstance(value['password'], str) or not value['password'].isascii()
                or not value['password'].isprintable() or not value['password'].strip()
                or not isinstance(value['key'], str)):
            raise ValueError()
        Fernet(value['key'].encode('ascii'))
        return dict(OWNER_USER_ID=str(value['owner']), PROVIDER='mijndomein', ENABLED='true',
                    CONTENT_KEY=value['key'], MAILBOX_APP_PASSWORD=value['password'],
                    SEND_ENABLED='true' if value['release'] else 'false',
                    POLL_ENABLED='true' if value['poll'] else 'false')
    finally:
        os.close(directory)


def setting(name):
    if os.getenv('APP_ENV') == 'production' and not any(k.startswith('SUPPORT_') for k in os.environ):
        try:
            return _read_private().get(name, '')
        except (OSError, ValueError, UnicodeError, TypeError):
            return ''
    return os.getenv('SUPPORT_' + name, '')
