"""
Retry with exponential backoff for external API calls.
Reduces failure rate when hitting rate limits or transient errors.
"""

from __future__ import annotations

import logging
import time
from typing import Callable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

# Defaults: 3 attempts, 1s base delay, 10s max delay
DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_BASE_DELAY = 1.0
DEFAULT_MAX_DELAY = 10.0


def with_retry(
    fn: Callable[[], T],
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    base_delay: float = DEFAULT_BASE_DELAY,
    max_delay: float = DEFAULT_MAX_DELAY,
    retryable_exceptions: tuple[type[Exception], ...] = (Exception,),
) -> T:
    """
    Call fn(); on failure, retry with exponential backoff.

    Args:
        fn: No-arg callable that may raise.
        max_attempts: Total attempts (including first).
        base_delay: Initial delay in seconds.
        max_delay: Cap on delay between attempts.
        retryable_exceptions: Exception types to retry; others propagate.

    Returns:
        Result of fn().

    Raises:
        Last exception if all attempts fail.
    """
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return fn()
        except retryable_exceptions as e:
            last_exc = e
            if attempt == max_attempts - 1:
                raise
            delay = min(base_delay * (2 ** attempt), max_delay)
            logger.warning(
                "Attempt %s/%s failed, retrying in %.1fs: %s",
                attempt + 1,
                max_attempts,
                delay,
                e,
            )
            time.sleep(delay)
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("with_retry: unexpected state")
