"""One bounded support intake/expiry pass for a separate, opt-in timer. Never send."""
import argparse
import asyncio
import sys

from backend.infrastructure.database import async_session_factory
from backend.services.support_inbox import housekeeping, owner_id, Scope
from backend.services.support_mail import check_login


async def run():
    async with async_session_factory() as db:
        return await housekeeping(db)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', choices=('inbox', 'both'), help='Only test authentication. Do not import or delete.')
    args = parser.parse_args()
    try:
        if args.check:
            owner = owner_id()
            box = Scope.configured(owner, '').box if owner else None
            if not box:
                raise ValueError()
            check_login(box, outgoing=args.check == 'both')
            print('support_login_ok', args.check)
            raise SystemExit(0)
        counts = asyncio.run(run())
    except Exception:
        print('support_maintenance_failed', file=sys.stderr)
        raise SystemExit(1) from None
    print('support_maintenance_ok', counts['imported'], counts['skipped'], counts['deleted'])
