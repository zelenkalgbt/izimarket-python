"""Dynamic response header parser for the IziMarket Seller Public API."""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import UTC
from email.utils import parsedate_to_datetime

from izimarket.types import (
    RateLimitBucket,
    RateLimitState,
    ResponseMetadata,
    RetryAfter,
)

_RATE_LIMIT_RE = re.compile(
    r"^x-ratelimit-(?:(?P<bucket>[a-z0-9-]+)-)?(?P<field>limit|remaining|reset)$",
    re.IGNORECASE,
)


def _parse_int(raw: str | None) -> int | None:
    if raw is None:
        return None
    text = raw.strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        return None


def _parse_retry_after(raw: str | None) -> RetryAfter | None:
    if raw is None:
        return None
    text = raw.strip()
    if not text:
        return None
    if text.isdigit():
        return RetryAfter(raw=text, seconds=int(text), retry_at=None)
    try:
        dt = parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError):
        return RetryAfter(raw=text, seconds=None, retry_at=None)
    dt = dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
    return RetryAfter(raw=text, seconds=None, retry_at=dt)


class HeaderParser:
    """Extract observability, conditional, idempotency, and rate-limit headers.

    Rate-limit buckets are discovered dynamically from any header matching
    ``X-RateLimit[-<Bucket>]-(Limit|Remaining|Reset)`` so newly introduced
    server windows are preserved without SDK changes.
    """

    def parse(
        self,
        status_code: int,
        headers: Mapping[str, str],
    ) -> ResponseMetadata:
        """Build :class:`ResponseMetadata` from raw response headers."""
        lower_headers: dict[str, str] = {}
        buckets: dict[str, dict[str, int]] = {}

        for key, value in headers.items():
            lower_key = key.lower()
            lower_headers[lower_key] = value
            match = _RATE_LIMIT_RE.match(lower_key)
            if match is not None:
                parsed = _parse_int(value)
                if parsed is not None:
                    bucket_name = (match.group("bucket") or "default").lower()
                    field_name = match.group("field").lower()
                    buckets.setdefault(bucket_name, {})[field_name] = parsed

        rate_limit: RateLimitState | None = None
        if buckets:
            rate_limit = RateLimitState(
                buckets={
                    name: RateLimitBucket(
                        limit=fields.get("limit"),
                        remaining=fields.get("remaining"),
                        reset=fields.get("reset"),
                    )
                    for name, fields in buckets.items()
                }
            )

        log_id = _parse_int(lower_headers.get("x-log-id"))
        if log_id is not None and log_id < 1:
            log_id = None

        replayed_raw = lower_headers.get("idempotent-replayed")
        idempotent_replayed = (
            replayed_raw is not None and replayed_raw.strip().lower() == "true"
        )

        return ResponseMetadata(
            status_code=status_code,
            headers=dict(headers),
            log_id=log_id,
            rate_limit=rate_limit,
            retry_after=_parse_retry_after(lower_headers.get("retry-after")),
            idempotent_replayed=idempotent_replayed,
            etag=lower_headers.get("etag"),
            vary=lower_headers.get("vary"),
        )
