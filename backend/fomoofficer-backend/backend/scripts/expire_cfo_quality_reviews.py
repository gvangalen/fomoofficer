"""Expire local quality metadata after90days, without reading chat content."""
import asyncio
from backend.infrastructure.database import async_session_factory
from backend.services.cfo_quality_retention import expire_quality_reviews
from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
from datetime import datetime,timedelta,timezone

async def main():
    async with async_session_factory() as db:
        async with db.begin():
            count=await FinnV2RunRepository(db).redact_quality_metadata_older_than(datetime.now(timezone.utc)-timedelta(days=90))
            await expire_quality_reviews(db)
    print('quality_retention_completed')

if __name__=='__main__':asyncio.run(main())
