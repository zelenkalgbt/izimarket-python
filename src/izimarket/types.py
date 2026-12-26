"""Version-agnostic core types shared across SDK generations."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Generic, TypeAlias, TypeVar

T = TypeVar("T")


class UnsetType(Enum):
    """Sentinel type distinguishing an omitted argument from explicit ``None``."""

    UNSET = "UNSET"

    def __repr__(self) -> str:
        return "UNSET"


UNSET: UnsetType = UnsetType.UNSET
Unset: TypeAlias = UnsetType


@dataclass(frozen=True, slots=True)
class RateLimitBucket:
    """Snapshot of a single rate-limit window parsed from response headers."""

    limit: int | None = None
    remaining: int | None = None
    reset: int | None = None


@dataclass(frozen=True, slots=True)
class RateLimitState:
    """Parsed rate-limit windows keyed dynamically by normalized bucket name.

    Base ``X-RateLimit-*`` headers map to ``"default"``; prefixed headers such
    as ``X-RateLimit-Write-*`` or ``X-RateLimit-Orders-*`` map to ``"write"``
    and ``"orders"``. Any future server bucket is captured automatically under
    its lowercased name.
    """

    buckets: Mapping[str, RateLimitBucket] = field(default_factory=dict)

    @property
    def default(self) -> RateLimitBucket | None:
        """Return the base seller window (``X-RateLimit-*``), if present."""
        return self.buckets.get("default")

    @property
    def write(self) -> RateLimitBucket | None:
        """Return the write window (``X-RateLimit-Write-*``), if present."""
        return self.buckets.get("write")

    @property
    def orders(self) -> RateLimitBucket | None:
        """Return the orders window (``X-RateLimit-Orders-*``), if present."""
        return self.buckets.get("orders")


@dataclass(frozen=True, slots=True)
class RetryAfter:
    """Parsed ``Retry-After`` header preserving the raw wire value.

    Per RFC 9110, servers may send either delay-seconds or an HTTP-date.
    """

    raw: str
    seconds: int | None = None
    retry_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class ResponseMetadata:
    """Explicit transport and API observability metadata for a single response."""

    status_code: int
    headers: Mapping[str, str] = field(default_factory=dict)
    log_id: int | None = None
    rate_limit: RateLimitState | None = None
    retry_after: RetryAfter | None = None
    idempotent_replayed: bool = False
    etag: str | None = None
    vary: str | None = None


@dataclass(frozen=True, slots=True)
class ApiResponse(Generic[T]):
    """Parsed payload paired with explicit response metadata (returned by ``.raw``)."""

    data: T
    metadata: ResponseMetadata


@dataclass(frozen=True, slots=True)
class ConditionalResponse(Generic[T]):
    """Result for conditional ``If-None-Match`` requests supporting ``304``.

    When ``not_modified`` is ``True``, ``data`` is ``None`` while ``etag`` and
    other metadata from the ``304 Not Modified`` response remain preserved.
    """

    data: T | None
    not_modified: bool
    metadata: ResponseMetadata

    @property
    def etag(self) -> str | None:
        """Shortcut to ``metadata.etag``."""
        return self.metadata.etag

    @property
    def vary(self) -> str | None:
        """Shortcut to ``metadata.vary``."""
        return self.metadata.vary


def strip_unset(value: Any) -> Any:
    """Recursively remove ``UNSET`` keys from mappings while keeping ``None``."""
    if isinstance(value, Mapping):
        return {
            key: strip_unset(item) for key, item in value.items() if item is not UNSET
        }
    if isinstance(value, list):
        return [strip_unset(item) for item in value if item is not UNSET]
    if isinstance(value, tuple):
        return tuple(strip_unset(item) for item in value if item is not UNSET)
    return value
