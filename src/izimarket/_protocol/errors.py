"""Declarative refusal mapping for the IziMarket Seller Public API."""

from __future__ import annotations

from typing import Any

from izimarket.errors import (
    AccountBlockedError,
    AccountEmailError,
    APIValidationError,
    AuthenticationError,
    ConflictError,
    ForbiddenError,
    IdempotencyConflictError,
    IdempotencyInProgressError,
    IziMarketAPIError,
    MaintenanceError,
    NotFoundError,
    RateLimitError,
    SalesRestrictedError,
    ScopeMissingError,
    StaleVersionError,
    VariantExpectedError,
)
from izimarket.types import ResponseMetadata

CODE_REGISTRY: dict[str, type[IziMarketAPIError]] = {
    "public_api_key_invalid": AuthenticationError,
    "public_api_scope_missing": ScopeMissingError,
    "account_blocked": AccountBlockedError,
    "account_email_required": AccountEmailError,
    "account_email_unverified": AccountEmailError,
    "sales_restricted": SalesRestrictedError,
    "public_api_idempotency_conflict": IdempotencyConflictError,
    "message_idempotency_conflict": IdempotencyConflictError,
    "public_api_idempotency_in_progress": IdempotencyInProgressError,
    "stale_version": StaleVersionError,
    "product_variant_expected": VariantExpectedError,
    "site_maintenance": MaintenanceError,
}

# HTTP 503 is intentionally omitted: ``storage_unavailable`` is not maintenance,
# so only ``code == "site_maintenance"`` maps to MaintenanceError.
STATUS_REGISTRY: dict[int, type[IziMarketAPIError]] = {
    401: AuthenticationError,
    403: ForbiddenError,
    404: NotFoundError,
    409: ConflictError,
    422: APIValidationError,
    429: RateLimitError,
}


class ErrorMapper:
    """Map refusal envelopes and HTTP statuses to typed SDK exceptions."""

    def map_error(
        self,
        *,
        status_code: int,
        payload: Any,
        metadata: ResponseMetadata,
        raw_text: str | None = None,
    ) -> IziMarketAPIError:
        """Build the most specific :class:`IziMarketAPIError` subclass."""
        code: str | None = None
        message = raw_text or f"HTTP {status_code}"
        details: dict[str, Any] = {}

        if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
            data = payload["data"]
            raw_code = data.get("code")
            if isinstance(raw_code, str) and raw_code:
                code = raw_code
            raw_message = data.get("message")
            if isinstance(raw_message, str) and raw_message:
                message = raw_message
            details = {k: v for k, v in data.items() if k not in {"code", "message"}}

        exc_cls = (
            CODE_REGISTRY.get(code) if code is not None else None
        ) or STATUS_REGISTRY.get(status_code, IziMarketAPIError)

        return exc_cls(
            status_code=status_code,
            code=code,
            message=message,
            details=details,
            metadata=metadata,
            raw_data=payload if payload is not None else raw_text,
        )
