"""Models for the ``webhooks`` management OpenAPI tag.

Note: ``izimarket-openapi.json`` defines only management endpoints and does not
include incoming webhook payload schemas or signature algorithm details.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any
from uuid import UUID

from pydantic import BeforeValidator

from izimarket.models._base import (
    RequestModel,
    ResponseModel,
    make_open_enum_validator,
)


class WebhookEventType(StrEnum):
    """Documented webhook event types accepted by ``PUT /webhook``."""

    PRODUCT_STATUS_CHANGED = "product.status_changed"
    PRODUCT_MODERATION_APPROVED = "product.moderation.approved"
    PRODUCT_MODERATION_REJECTED = "product.moderation.rejected"
    PRODUCT_REMOVED = "product.removed"
    PRODUCT_RESTORED = "product.restored"
    PRODUCT_NEEDS_UPDATE = "product.needs_update"
    PRODUCT_RELOCATED = "product.relocated"
    PRODUCT_PRICE_CHANGED = "product.price_changed"
    PRODUCT_STOCK_DEPLETED = "product.stock.depleted"
    PRODUCT_STOCK_LOW = "product.stock.low"
    PRODUCT_STOCK_REPLENISHED = "product.stock.replenished"
    ORDER_CREATED = "order.created"
    ORDER_DELIVERED = "order.delivered"
    ORDER_REDELIVERED = "order.redelivered"
    ORDER_DISPUTED = "order.disputed"
    ORDER_COMPLETED = "order.completed"
    ORDER_REFUNDED = "order.refunded"
    ORDER_PAYOUT_RELEASED = "order.payout_released"
    ORDER_DELIVERY_REQUESTED = "order.delivery_requested"
    MESSAGE_CREATED = "message.created"
    ACCOUNT_WARNING = "account.warning"
    ACCOUNT_RESTRICTED = "account.restricted"
    ACCOUNT_RESTRICTION_LIFTED = "account.restriction_lifted"


class WebhookDeliveryStatus(StrEnum):
    """Delivery status of a webhook event."""

    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    DEAD = "dead"


OpenWebhookDeliveryStatus = Annotated[
    WebhookDeliveryStatus | str,
    BeforeValidator(make_open_enum_validator(WebhookDeliveryStatus)),
]


class PingFailure(StrEnum):
    """Failure code returned by ``POST /webhook/ping``."""

    UNRESOLVABLE = "unresolvable"
    PRIVATE_ADDRESS = "private_address"
    TIMEOUT = "timeout"
    CONNECTION_FAILED = "connection_failed"
    RESPONSE_TOO_LARGE = "response_too_large"
    EGRESS_UNAVAILABLE = "egress_unavailable"


OpenPingFailure = Annotated[
    PingFailure | str,
    BeforeValidator(make_open_enum_validator(PingFailure)),
]


class WebhookAttemptFailure(StrEnum):
    """Failure code recorded on a webhook delivery attempt."""

    UNRESOLVABLE = "unresolvable"
    PRIVATE_ADDRESS = "private_address"
    TIMEOUT = "timeout"
    CONNECTION_FAILED = "connection_failed"
    SIGNING_KEY_MISSING = "signing_key_missing"
    EGRESS_UNAVAILABLE = "egress_unavailable"
    RESPONSE_TOO_LARGE = "response_too_large"
    RESPONSE_INVALID = "response_invalid"


OpenWebhookAttemptFailure = Annotated[
    WebhookAttemptFailure | str,
    BeforeValidator(make_open_enum_validator(WebhookAttemptFailure)),
]


class WebhookAttemptOutcome(StrEnum):
    """Outcome recorded for ``order.delivery_requested`` attempts."""

    DELIVERED = "delivered"
    AWAITING_CALLBACK = "awaiting_callback"
    OUT_OF_STOCK = "out_of_stock"
    REFUSED = "refused"
    IGNORED = "ignored"
    STALE = "stale"


OpenWebhookAttemptOutcome = Annotated[
    WebhookAttemptOutcome | str,
    BeforeValidator(make_open_enum_validator(WebhookAttemptOutcome)),
]


class WebhookEndpoint(ResponseModel):
    """Configured webhook endpoint returned by ``GET /webhook`` and ``PUT /webhook``."""

    url: str
    events: list[str]
    enabled: bool
    disabled_reason: str | None
    failing_since: datetime | None
    created_at: datetime
    updated_at: datetime


class WebhookEndpointPut(RequestModel):
    """Full-replacement payload for ``PUT /webhook``."""

    url: str
    events: list[WebhookEventType | str] | None = None
    enabled: bool | None = None


class PingResult(ResponseModel):
    """Outcome of ``POST /webhook/ping``."""

    event_id: UUID
    delivered: bool
    response_status: int | None
    duration_ms: int
    failure: OpenPingFailure | None
    response_body: str | None


class WebhookLastAttempt(ResponseModel):
    """Summary of the latest delivery attempt nested inside :class:`WebhookDelivery`."""

    response_status: int | None
    duration_ms: int
    failure: OpenWebhookAttemptFailure | None
    outcome: OpenWebhookAttemptOutcome | None
    created_at: datetime


class WebhookDelivery(ResponseModel):
    """Webhook delivery log entry."""

    id: UUID
    event_id: UUID
    type: str
    status: OpenWebhookDeliveryStatus
    attempts: int
    url: str
    occurred_at: datetime
    created_at: datetime
    last_attempt_at: datetime | None
    next_attempt_at: datetime | None
    delivered_at: datetime | None
    last_attempt: WebhookLastAttempt | None


class WebhookDeliveryPage(ResponseModel):
    """Page-paginated list of webhook deliveries."""

    items: list[WebhookDelivery]
    has_next_page: bool
    current_page: int


class WebhookAttempt(ResponseModel):
    """Detailed single delivery attempt record."""

    attempt: int
    url: str
    response_status: int | None
    duration_ms: int
    failure: OpenWebhookAttemptFailure | None
    response_body: str | None
    outcome: OpenWebhookAttemptOutcome | None
    created_at: datetime


class WebhookEventEnvelope(ResponseModel):
    """Event envelope stored in :class:`WebhookDeliveryDetail`."""

    id: UUID
    type: str
    api_version: str
    occurred_at: datetime
    data: dict[str, Any]


class WebhookDeliveryDetail(ResponseModel):
    """Full delivery log record with event payload and attempt history."""

    delivery: WebhookDelivery
    event: WebhookEventEnvelope
    attempts: list[WebhookAttempt]
