import logging
from celery import shared_task

from backend.services.portfolio_snapshot_service import snapshot_all_for_user

logger = logging.getLogger(__name__)


# =====================================================
# 📊 PORTFOLIO SNAPSHOT TASK
# =====================================================
@shared_task
def run_portfolio_snapshot(user_id: int):
    """
    Maakt een portfolio snapshot voor een specifieke gebruiker.

    Wordt aangeroepen via:
    dispatcher.dispatch_for_all_users
    """

    paper_error = None
    try:
        snapshot_all_for_user(user_id, bucket="1h")

        logger.info(
            f"📊 Portfolio snapshot succesvol | user_id={user_id}"
        )

    except Exception as e:
        paper_error = str(e)
        logger.exception(
            f"❌ Portfolio snapshot mislukt | user_id={user_id}"
        )
    live_captured = False
    live_error = None
    try:
        from backend.infrastructure.database import async_session_factory, run_celery_coroutine
        from backend.services.live_portfolio_history_service import capture_if_due

        async def capture():
            async with async_session_factory() as session:
                return await capture_if_due(session, user_id)

        live_captured = run_celery_coroutine(capture())
    except Exception:
        live_error = "capture_failed"
        logger.exception("Live portfolio snapshot mislukt | user_id=%s", user_id)
    return {"status": "error" if paper_error else "partial" if live_error else "ok",
            "user_id": user_id, "live_captured": live_captured,
            **({"error": paper_error} if paper_error else {}),
            **({"live_error": live_error} if live_error else {})}


@shared_task(name="backend.celery_task.portfolio_snapshot_task.reconcile_paper_position_risk",
             autoretry_for=(Exception,), retry_backoff=True,
             retry_kwargs={"max_retries": 3})
def reconcile_paper_position_risk(user_id: int):
    """Retryable Paper and Live feed observer; no portfolio or trade mutation."""
    from backend.celery_task.finn_v2_task import _run_async
    from backend.infrastructure.database import async_session_factory
    from backend.services.finn_coach_feed_service import FinnCoachFeedService

    async def review():
        async with async_session_factory() as session:
            feed = FinnCoachFeedService(session)
            created = await feed.reconcile_paper_position_risks(user_id=user_id)
            created += await feed.reconcile_paper_cash_alert(user_id=user_id)
            # Preserve Paper notifications even when the broker read stalls or fails.
            await session.commit()
            created += await feed.reconcile_bitvavo_deposits(user_id=user_id)
            await session.commit()
            created += await feed.reconcile_live_portfolio_events(user_id=user_id)
            await session.commit()
            return len(created)

    created_count = _run_async(review())
    return {"status": "ok", "user_id": user_id, "created_count": created_count}
