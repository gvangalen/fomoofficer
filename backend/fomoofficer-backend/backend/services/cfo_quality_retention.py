"""Bounded expiration; no transcript access, no permanent case archive."""
from datetime import datetime,timedelta,timezone
from sqlalchemy import text

async def expire_quality_reviews(db, *, now=None):
    cutoff=(now or datetime.now(timezone.utc))-timedelta(days=90)
    expired=(await db.execute(text('''UPDATE cfo_quality_review_batches SET cases_json=NULL,expired_at=NOW()
 WHERE imported_at<:cutoff AND expired_at IS NULL RETURNING batch_id'''),{'cutoff':cutoff})).all()
    deleted=0
    # Delete expired leaves first so append-only revision lineage cannot lose a
    # still-retained child's parent. Deferred ancestors expire on later passes.
    for _ in range(100):
        rows=(await db.execute(text('''DELETE FROM cfo_quality_review_batches
 WHERE batch_id IN(SELECT b.batch_id FROM cfo_quality_review_batches b
 WHERE b.imported_at<:cutoff AND NOT EXISTS(SELECT 1 FROM cfo_quality_review_batches n WHERE n.supersedes_batch_id=b.batch_id)
 ORDER BY imported_at,batch_id LIMIT 100) RETURNING batch_id'''),{'cutoff':cutoff})).all()
        deleted+=len(rows)
        if not rows:break
    return {'payloads_expired':len(expired),'batches_deleted':deleted}
