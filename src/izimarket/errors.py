"""Version-agnostic exception hierarchy for the IziMarket SDK.

Subclasses deliberately avoid shadowing Python builtins (``PermissionError``,
``TimeoutError``, ``ConnectionError``) and Pydantic's ``ValidationError``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from izimarket._secrets import redact_secrets
from izimarket.types import RateLimitState, ResponseMetadata, RetryAfter


class IziMarketError(Exception):
    """Base exception for all errors raised by the SDK."""


class TransportError(IziMarketError):
    """Network, TLS, protocol, or client-side HTTP transport failure."""

    def __init__(self, message: str) -> None:
        super().__init__(redact_secrets(message))


class APITimeoutError(TransportError):
    """Request exceeded the configured timeout."""


class APIConnectionError(TransportError):
    """Failed to establish or maintain a connection to the API."""


class ResponseDecodeError(IziMarketError):
    """Server response could not be decoded into the expected contract shape."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        metadata: ResponseMetadata | None = None,
    ) -> None:
        safe_message = redact_secrets(message)
        super().__init__(safe_message)
        self.message = safe_message
        self.status_code = status_code
        self.metadata = metadata
        self.log_id: int | None = metadata.log_id if metadata else None
        self.rate_limit: RateLimitState | None = (
            metadata.rate_limit if metadata else None
        )


class IziMarketAPIError(IziMarketError):
    """Structured API refusal returned by IziMarket (or fallback on HTTP >= 400)."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str | None,
        message: str,
        details: Mapping[str, Any] | None = None,
        metadata: ResponseMetadata | None = None,
        raw_data: Any = None,
    ) -> None:
        safe_message = redact_secrets(message)
        self.status_code = status_code
        self.code = code
        self.message = safe_message
        self.details: dict[str, Any] = dict(details) if details is not None else {}
        self.metadata = metadata
        self.log_id: int | None = metadata.log_id if metadata else None
        self.retry_after: RetryAfter | None = metadata.retry_after if metadata else None
        self.rate_limit: RateLimitState | None = (
            metadata.rate_limit if metadata else None
        )
        self.idempotent_replayed: bool = (
            metadata.idempotent_replayed if metadata else False
        )
        self.raw_data = raw_data

        parts = [f"HTTP {status_code}"]
        if code:
            parts.append(code)
        summary = f"{' '.join(parts)}: {safe_message}"
        if self.log_id is not None:
            summary = f"{summary} (log_id={self.log_id})"
        super().__init__(summary)

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}("
            f"status_code={self.status_code!r}, "
            f"code={self.code!r}, "
            f"message={self.message!r}, "
            f"log_id={self.log_id!r})"
        )


class AuthenticationError(IziMarketAPIError):
    """HTTP 401 — invalid, expired, or revoked API key."""


class ForbiddenError(IziMarketAPIError):
    """HTTP 403 — missing scope, blocked account, or sales restriction."""


class ScopeMissingError(ForbiddenError):
    """HTTP 403 ``public_api_scope_missing`` — key lacks a required scope."""

    @property
    def scope(self) -> str | None:
        """Return the missing scope name from ``data.scope``, if provided."""
        value = self.details.get("scope")
        return value if isinstance(value, str) else None


class AccountBlockedError(ForbiddenError):
    """HTTP 403 ``account_blocked`` — key owner account is blocked."""


class AccountEmailError(ForbiddenError):
    """HTTP 403 ``account_email_required`` or ``account_email_unverified``."""


class SalesRestrictedError(ForbiddenError):
    """HTTP 403 ``sales_restricted`` — seller has an active sales restriction."""


class NotFoundError(IziMarketAPIError):
    """HTTP 404 — requested resource was not found or belongs to another seller."""


class ConflictError(IziMarketAPIError):
    """HTTP 409 — state, version, or idempotency conflict."""


class IdempotencyConflictError(ConflictError):
    """HTTP 409 — same ``Idempotency-Key`` reused with a different request."""


class IdempotencyInProgressError(ConflictError):
    """HTTP 409 ``public_api_idempotency_in_progress`` — first request still runs."""


class StaleVersionError(ConflictError):
    """HTTP 409 ``stale_version`` — optimistic concurrency version mismatch."""


class APIValidationError(IziMarketAPIError):
    """HTTP 422 — semantic or form validation refusal."""


class VariantExpectedError(APIValidationError):
    """HTTP 422 ``product_variant_expected`` — item should be added as a variant."""

    @property
    def add_variant(self) -> Mapping[str, Any] | None:
        """Return ``data.add_variant`` hint payload when provided."""
        value = self.details.get("add_variant")
        return value if isinstance(value, Mapping) else None


class RateLimitError(IziMarketAPIError):
    """HTTP 429 — request, write, order, upload, or webhook-change window exhausted."""


class MaintenanceError(IziMarketAPIError):
    """HTTP 503 ``site_maintenance`` — API temporarily closed for maintenance."""

    @property
    def return_at(self) -> str | None:
        """Return ``data.return_at`` timestamp string when provided."""
        value = self.details.get("return_at")
        return value if isinstance(value, str) else None
