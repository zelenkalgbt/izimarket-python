"""Explicit, opt-in retry helpers.

The SDK clients never retry or sleep automatically. Callers opt in explicitly
by wrapping an individual operation (typically an idempotent request) with
:func:`call_with_retry` or :func:`async_call_with_retry`.
"""

from __future__ import annotations

import asyncio
import math
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TypeVar

from izimarket.errors import IziMarketAPIError, TransportError
from izimarket.types import RetryAfter

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """Configuration for explicit retry execution."""

    max_attempts: int = 3
    retry_on_statuses: frozenset[int] = frozenset({429, 503})
    retry_on_transport: bool = True
    base_delay: float = 0.5
    max_delay: float = 60.0
    respect_retry_after: bool = True

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1.")
        if not math.isfinite(self.base_delay) or not math.isfinite(self.max_delay):
            raise ValueError("Retry delays must be finite numbers.")
        if self.base_delay < 0 or self.max_delay < 0:
            raise ValueError("Retry delays must be non-negative.")


def _retry_after_seconds(
    retry_after: RetryAfter | None,
    *,
    now: datetime,
) -> float | None:
    if retry_after is None:
        return None
    if retry_after.seconds is not None:
        return float(max(0, retry_after.seconds))
    if retry_after.retry_at is not None:
        return max(0.0, (retry_after.retry_at - now).total_seconds())
    return None


def _backoff_delay(attempt: int, *, policy: RetryPolicy) -> float:
    if policy.base_delay == 0.0 or policy.max_delay == 0.0:
        return 0.0
    if policy.base_delay >= policy.max_delay:
        return policy.max_delay
    exp = max(0, attempt - 1)
    try:
        scaled = math.ldexp(policy.base_delay, exp)
    except OverflowError:
        return policy.max_delay
    return min(scaled, policy.max_delay)


def compute_retry_delay(
    attempt: int,
    *,
    policy: RetryPolicy,
    retry_after: RetryAfter | None = None,
    now: datetime | None = None,
) -> float:
    """Compute the wait duration in seconds before retrying after ``attempt``."""
    delay = _backoff_delay(attempt, policy=policy)
    if policy.respect_retry_after:
        server_delay = _retry_after_seconds(
            retry_after,
            now=now if now is not None else datetime.now(UTC),
        )
        if server_delay is not None:
            delay = min(server_delay, policy.max_delay)
    return delay


def _should_retry(exc: BaseException, policy: RetryPolicy) -> RetryAfter | bool | None:
    if isinstance(exc, IziMarketAPIError):
        if exc.status_code in policy.retry_on_statuses:
            return exc.retry_after
        return False
    if isinstance(exc, TransportError) and policy.retry_on_transport:
        return None
    return False


def call_with_retry(
    operation: Callable[[], T],
    *,
    policy: RetryPolicy | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Execute ``operation`` synchronously using an explicit :class:`RetryPolicy`."""
    active_policy = policy if policy is not None else RetryPolicy()
    for attempt in range(1, active_policy.max_attempts + 1):
        try:
            return operation()
        except (IziMarketAPIError, TransportError) as exc:
            decision = _should_retry(exc, active_policy)
            if decision is False or attempt >= active_policy.max_attempts:
                raise
            retry_after = decision if isinstance(decision, RetryAfter) else None
            delay = compute_retry_delay(
                attempt,
                policy=active_policy,
                retry_after=retry_after,
            )
            sleep(delay)
    raise AssertionError("Unreachable retry loop termination.")  # pragma: no cover


async def async_call_with_retry(
    operation: Callable[[], Awaitable[T]],
    *,
    policy: RetryPolicy | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> T:
    """Execute ``operation`` asynchronously using an explicit :class:`RetryPolicy`."""
    active_policy = policy if policy is not None else RetryPolicy()
    for attempt in range(1, active_policy.max_attempts + 1):
        try:
            return await operation()
        except (IziMarketAPIError, TransportError) as exc:
            decision = _should_retry(exc, active_policy)
            if decision is False or attempt >= active_policy.max_attempts:
                raise
            retry_after = decision if isinstance(decision, RetryAfter) else None
            delay = compute_retry_delay(
                attempt,
                policy=active_policy,
                retry_after=retry_after,
            )
            await sleep(delay)
    raise AssertionError("Unreachable retry loop termination.")  # pragma: no cover


__all__ = [
    "RetryPolicy",
    "async_call_with_retry",
    "call_with_retry",
    "compute_retry_delay",
]
