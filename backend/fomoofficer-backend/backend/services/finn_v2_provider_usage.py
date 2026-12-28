"""Record bounded metadata for direct CFO Responses calls, never their content."""
import asyncio
from contextvars import copy_context
import logging
from threading import BoundedSemaphore
import time

from backend.services.ai_usage_observability_service import (
    ai_usage_context, classify_request_source, get_ai_usage_context,
    get_app_env, get_user_email_snapshot, log_openai_usage_from_context,
)

logger = logging.getLogger(__name__)
_pending_usage = BoundedSemaphore(64)


async def observed_responses_create(client, **request):
    """Meter direct SDK calls (the structured-selector helper meters itself)."""
    started = time.monotonic()
    response = await client.responses.create(**request)
    context = get_ai_usage_context() or {}
    usage = getattr(response, "usage", None)
    # Test doubles and nonbillable result objects need not carry provider usage.
    input_tokens = getattr(usage, "input_tokens", None)
    output_tokens = getattr(usage, "output_tokens", None)
    if context.get("user_id") is not None and type(input_tokens) is int and type(output_tokens) is int:
        elapsed = round((time.monotonic() - started) * 1000)
        model = str(getattr(response, "model", None) or request.get("model") or "unknown")
        def record():
            try:
                source = context.get("request_source")
                if not source:
                    email = get_user_email_snapshot(context["user_id"])
                    source = classify_request_source(
                        user_email=email, app_env=get_app_env(), run_kind=context.get("run_kind"),
                    ) if email else "unclassified"
                with ai_usage_context(purpose="finn_v2_responses", request_source=source):
                    log_openai_usage_from_context(
                        model=model, prompt_tokens=max(0, input_tokens),
                        completion_tokens=max(0, output_tokens), response_time_ms=elapsed,
                    )
            except Exception as exc:
                logger.warning("CFO provider usage recording failed (%s)", type(exc).__name__)
            finally:
                _pending_usage.release()

        # A telemetry database stall must not consume the provider response deadline.
        if not _pending_usage.acquire(blocking=False):
            logger.warning("CFO provider usage recording queue full")
            return response
        try:
            future = asyncio.get_running_loop().run_in_executor(None, copy_context().run, record)
            future.add_done_callback(lambda f: f.exception() if not f.cancelled() else None)
        except Exception as exc:
            _pending_usage.release()
            logger.warning("CFO provider usage recording failed (%s)", type(exc).__name__)
    return response
