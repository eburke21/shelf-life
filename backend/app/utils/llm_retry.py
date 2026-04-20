"""Retry helper for transient Anthropic API errors."""

import asyncio
import logging
from collections.abc import Awaitable, Callable

import anthropic

logger = logging.getLogger(__name__)

# HTTP status codes that warrant a retry (transient server-side issues).
# 429 = rate limited, 500/502/503 = server errors, 529 = Anthropic overloaded.
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 529}


async def call_with_retry[T](
    coro_factory: Callable[[], Awaitable[T]],
    *,
    max_attempts: int = 2,
    base_delay: float = 0.3,
) -> T:
    """Invoke a coroutine factory with exponential-backoff retries.

    Retries only for transient Anthropic errors (HTTP status in
    RETRYABLE_STATUS_CODES). Permanent errors (400 bad request, 401 auth,
    invalid JSON, etc.) propagate immediately. Total wait between attempts is
    `base_delay * 3 ** attempt` (default: 300ms, then 900ms).

    The factory is required (rather than passing the coroutine directly) because
    coroutines can only be awaited once — a retry needs a fresh awaitable.
    """
    last_error: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return await coro_factory()
        except anthropic.APIStatusError as e:
            last_error = e
            is_retryable = e.status_code in RETRYABLE_STATUS_CODES
            is_last_attempt = attempt == max_attempts - 1
            if not is_retryable or is_last_attempt:
                raise
            delay = base_delay * (3**attempt)
            logger.warning(
                "Anthropic API returned %s — retrying in %.2fs (attempt %d/%d)",
                e.status_code,
                delay,
                attempt + 1,
                max_attempts,
            )
            await asyncio.sleep(delay)
    # Unreachable: loop either returns or raises, but mypy doesn't know that.
    assert last_error is not None
    raise last_error
