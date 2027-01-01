"""One bounded support intake/expiry pass for a separate, opt-in timer. Never send."""
import asyncio
import sys

from backend.infrastructure.database import async_session_factory
from backend.services.support_inbox import housekeeping


async def run():
    async with async_session_factory() as db:
        return await housekeeping(db)


if __name__ == '__main__':
    try:
        counts = asyncio.run(run())
    except Exception:
        print('support_maintenance_failed', file=sys.stderr)
        raise SystemExit(1) from None
    print('support_maintenance_ok', counts['imported'], counts['skipped'], counts['deleted'])
