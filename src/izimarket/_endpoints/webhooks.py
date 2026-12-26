"""Endpoint builders for the ``webhooks`` management OpenAPI tag."""

from __future__ import annotations

from uuid import UUID

from izimarket._http.request import RequestSpec, ResponseKind
from izimarket._protocol.constants import API_PREFIX
from izimarket.models.webhooks import (
    PingResult,
    WebhookDelivery,
    WebhookDeliveryDetail,
    WebhookDeliveryPage,
    WebhookDeliveryStatus,
    WebhookEndpoint,
    WebhookEndpointPut,
    WebhookEventType,
)


def build_get_webhook() -> RequestSpec[WebhookEndpoint]:
    """Build ``GET /api/public/v1/webhook``."""
    return RequestSpec(
        method="GET",
        path="/webhook",
        api_prefix=API_PREFIX,
        parser=WebhookEndpoint.model_validate,
    )


def build_put_webhook(body: WebhookEndpointPut) -> RequestSpec[WebhookEndpoint]:
    """Build ``PUT /api/public/v1/webhook``."""
    return RequestSpec(
        method="PUT",
        path="/webhook",
        api_prefix=API_PREFIX,
        json_body=body,
        parser=WebhookEndpoint.model_validate,
    )


def build_delete_webhook() -> RequestSpec[None]:
    """Build ``DELETE /api/public/v1/webhook``."""
    return RequestSpec(
        method="DELETE",
        path="/webhook",
        api_prefix=API_PREFIX,
        expected_statuses=frozenset({204}),
        response_kind=ResponseKind.EMPTY,
        parser=lambda _: None,
    )


def build_ping_webhook() -> RequestSpec[PingResult]:
    """Build ``POST /api/public/v1/webhook/ping``."""
    return RequestSpec(
        method="POST",
        path="/webhook/ping",
        api_prefix=API_PREFIX,
        parser=PingResult.model_validate,
    )


def build_list_webhook_deliveries(
    *,
    status: WebhookDeliveryStatus | str | None = None,
    type: WebhookEventType | str | None = None,
    page: int | None = None,
) -> RequestSpec[WebhookDeliveryPage]:
    """Build ``GET /api/public/v1/webhook/deliveries``."""
    return RequestSpec(
        method="GET",
        path="/webhook/deliveries",
        api_prefix=API_PREFIX,
        params={
            "status": status,
            "type": type,
            "page": page,
        },
        parser=WebhookDeliveryPage.model_validate,
    )


def build_get_webhook_delivery(delivery: UUID) -> RequestSpec[WebhookDeliveryDetail]:
    """Build ``GET /api/public/v1/webhook/deliveries/{delivery}``."""
    return RequestSpec(
        method="GET",
        path=f"/webhook/deliveries/{delivery}",
        api_prefix=API_PREFIX,
        parser=WebhookDeliveryDetail.model_validate,
    )


def build_redeliver_webhook_delivery(delivery: UUID) -> RequestSpec[WebhookDelivery]:
    """Build ``POST /api/public/v1/webhook/deliveries/{delivery}/redeliver``."""
    return RequestSpec(
        method="POST",
        path=f"/webhook/deliveries/{delivery}/redeliver",
        api_prefix=API_PREFIX,
        expected_statuses=frozenset({202}),
        parser=WebhookDelivery.model_validate,
    )
