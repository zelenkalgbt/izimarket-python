"""Sync and async unit tests for explicit opt-in retry helpers."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

import pytest

from izimarket.errors import (
    APITimeoutError,
    APIValidationError,
    RateLimitError,
)
from izimarket.retry import (
    RetryPolicy,
    _should_retry,
    async_call_with_retry,
    call_with_retry,
    compute_retry_delay,
)
from izimarket.types import ResponseMetadata, RetryAfter


def test_retry_policy_validation_and_delay_calculation() -> None:
    with pytest.raises(ValueError):
        RetryPolicy(max_attempts=0)
    with pytest.raises(ValueError):
        RetryPolicy(base_delay=-1)
    with pytest.raises(ValueError, match="finite"):
        RetryPolicy(base_delay=math.nan)
    with pytest.raises(ValueError, match="finite"):
        RetryPolicy(max_delay=math.inf)

    policy = RetryPolicy(base_delay=1.0, max_delay=10.0, respect_retry_after=True)
    assert compute_retry_delay(1, policy=policy) == 1.0
    assert compute_retry_delay(3, policy=policy) == 4.0
    assert compute_retry_delay(10, policy=policy) == 10.0
    # Huge attempt counts must cap at max_delay instead of raising OverflowError.
    assert (
        compute_retry_delay(
            1100,
            policy=RetryPolicy(max_attempts=2000, base_delay=0.5, max_delay=60.0),
        )
        == 60.0
    )
    assert compute_retry_delay(3, policy=RetryPolicy(base_delay=0.0)) == 0.0
    assert (
        compute_retry_delay(3, policy=RetryPolicy(base_delay=20.0, max_delay=5.0))
        == 5.0
    )
    assert (
        compute_retry_delay(
            1,
            policy=policy,
            retry_after=RetryAfter(raw="unparseable"),
        )
        == 1.0
    )
    assert (
        compute_retry_delay(
            1,
            policy=RetryPolicy(
                base_delay=1.0,
                max_delay=10.0,
                respect_retry_after=False,
            ),
            retry_after=RetryAfter(raw="9", seconds=9),
        )
        == 1.0
    )
    assert (
        compute_retry_delay(
            1, policy=policy, retry_after=RetryAfter(raw="7", seconds=7)
        )
        == 7.0
    )
    assert (
        compute_retry_delay(
            1, policy=policy, retry_after=RetryAfter(raw="99", seconds=99)
        )
        == 10.0
    )
    now = datetime(2026, 12, 26, 12, 0, 0, tzinfo=UTC)
    assert (
        compute_retry_delay(
            1,
            policy=policy,
            retry_after=RetryAfter(
                raw="http-date", retry_at=now + timedelta(seconds=5)
            ),
            now=now,
        )
        == 5.0
    )


def test_call_with_retry_respects_retry_after_and_stops_on_non_retryable() -> None:
    sleeps: list[float] = []
    attempts = 0

    def flaky() -> str:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            meta = ResponseMetadata(
                status_code=429,
                retry_after=RetryAfter(raw="3", seconds=3),
            )
            raise RateLimitError(
                status_code=429,
                code="too_many_requests",
                message="slow down",
                metadata=meta,
            )
        if attempts == 2:
            raise APITimeoutError("timeout")
        return "ok"

    result = call_with_retry(
        flaky,
        policy=RetryPolicy(max_attempts=3, base_delay=0.5),
        sleep=sleeps.append,
    )
    assert result == "ok"
    assert sleeps == [3.0, 1.0]

    val_attempts = 0

    def bad_input() -> str:
        nonlocal val_attempts
        val_attempts += 1
        raise APIValidationError(
            status_code=422,
            code="validation_failed",
            message="invalid",
        )

    with pytest.raises(APIValidationError):
        call_with_retry(bad_input, sleep=sleeps.append)
    assert val_attempts == 1
    assert _should_retry(RuntimeError("boom"), RetryPolicy()) is False
    assert (
        _should_retry(
            APITimeoutError("timeout"),
            RetryPolicy(retry_on_transport=False),
        )
        is False
    )


@pytest.mark.anyio
async def test_async_call_with_retry() -> None:
    sleeps: list[float] = []
    attempts = 0

    async def flaky() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            raise RateLimitError(
                status_code=429,
                code="too_many_requests",
                message="slow",
                metadata=ResponseMetadata(
                    status_code=429,
                    retry_after=RetryAfter(raw="2", seconds=2),
                ),
            )
        return "done"

    async def record_sleep(delay: float) -> None:
        sleeps.append(delay)

    assert (
        await async_call_with_retry(
            flaky,
            policy=RetryPolicy(max_attempts=2),
            sleep=record_sleep,
        )
        == "done"
    )
    assert sleeps == [2.0]

    async def always_bad() -> str:
        raise APIValidationError(
            status_code=422,
            code="validation_failed",
            message="invalid",
        )

    with pytest.raises(APIValidationError):
        await async_call_with_retry(
            always_bad,
            policy=RetryPolicy(max_attempts=2),
            sleep=record_sleep,
        )
