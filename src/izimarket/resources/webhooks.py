"""Resource wrappers for the ``webhooks`` management OpenAPI tag."""

from __future__ import annotations

from uuid import UUID

from izimarket._endpoints.webhooks import (
    build_delete_webhook,
    build_get_webhook,
    build_get_webhook_delivery,
    build_list_webhook_deliveries,
    build_ping_webhook,
    build_put_webhook,
    build_redeliver_webhook_delivery,
)
from izimarket._http.transport import AsyncTransport, SyncTransport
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
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse


class RawWebhooksResource(SyncResource):
    """Raw-metadata counterpart to :class:`WebhooksResource`."""

    def get(self) -> ApiResponse[WebhookEndpoint]:
        """Fetch the configured webhook endpoint with response metadata."""
        return self._transport.execute_raw(build_get_webhook())

    def put(self, body: WebhookEndpointPut) -> ApiResponse[WebhookEndpoint]:
        """Replace the webhook endpoint configuration with response metadata."""
        return self._transport.execute_raw(build_put_webhook(body))

    def delete(self) -> ApiResponse[None]:
        """Delete the webhook endpoint with response metadata."""
        return self._transport.execute_raw(build_delete_webhook())

    def ping(self) -> ApiResponse[PingResult]:
        """Send a test webhook ping with response metadata."""
        return self._transport.execute_raw(build_ping_webhook())

    def list_deliveries(
        self,
        *,
        status: WebhookDeliveryStatus | str | None = None,
        type: WebhookEventType | str | None = None,
        page: int | None = None,
    ) -> ApiResponse[WebhookDeliveryPage]:
        """List webhook deliveries with response metadata."""
        return self._transport.execute_raw(
            build_list_webhook_deliveries(status=status, type=type, page=page)
        )

    def get_delivery(self, delivery: UUID) -> ApiResponse[WebhookDeliveryDetail]:
        """Fetch webhook delivery details with response metadata."""
        return self._transport.execute_raw(build_get_webhook_delivery(delivery))

    def redeliver(self, delivery: UUID) -> ApiResponse[WebhookDelivery]:
        """Queue a webhook redelivery (``202``) with response metadata."""
        return self._transport.execute_raw(build_redeliver_webhook_delivery(delivery))


class WebhooksResource(SyncResource):
    """Synchronous operations under the ``webhooks`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawWebhooksResource(transport)

    def get(self) -> WebhookEndpoint:
        """Fetch the configured webhook endpoint."""
        return self._transport.execute(build_get_webhook())

    def put(self, body: WebhookEndpointPut) -> WebhookEndpoint:
        """Create or replace the webhook endpoint configuration."""
        return self._transport.execute(build_put_webhook(body))

    def delete(self) -> None:
        """Remove the configured webhook endpoint (``204 No Content``)."""
        return self._transport.execute(build_delete_webhook())

    def ping(self) -> PingResult:
        """Send a test ping event to the configured webhook endpoint."""
        return self._transport.execute(build_ping_webhook())

    def list_deliveries(
        self,
        *,
        status: WebhookDeliveryStatus | str | None = None,
        type: WebhookEventType | str | None = None,
        page: int | None = None,
    ) -> WebhookDeliveryPage:
        """List webhook delivery attempts using page pagination."""
        return self._transport.execute(
            build_list_webhook_deliveries(status=status, type=type, page=page)
        )

    def get_delivery(self, delivery: UUID) -> WebhookDeliveryDetail:
        """Fetch full details and attempts for a single delivery."""
        return self._transport.execute(build_get_webhook_delivery(delivery))

    def redeliver(self, delivery: UUID) -> WebhookDelivery:
        """Trigger a redelivery (``202 Accepted``)."""
        return self._transport.execute(build_redeliver_webhook_delivery(delivery))


class AsyncRawWebhooksResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncWebhooksResource`."""

    async def get(self) -> ApiResponse[WebhookEndpoint]:
        """Fetch the configured webhook endpoint with response metadata."""
        return await self._transport.execute_raw(build_get_webhook())

    async def put(self, body: WebhookEndpointPut) -> ApiResponse[WebhookEndpoint]:
        """Replace the webhook endpoint configuration with response metadata."""
        return await self._transport.execute_raw(build_put_webhook(body))

    async def delete(self) -> ApiResponse[None]:
        """Delete the webhook endpoint with response metadata."""
        return await self._transport.execute_raw(build_delete_webhook())

    async def ping(self) -> ApiResponse[PingResult]:
        """Send a test webhook ping with response metadata."""
        return await self._transport.execute_raw(build_ping_webhook())

    async def list_deliveries(
        self,
        *,
        status: WebhookDeliveryStatus | str | None = None,
        type: WebhookEventType | str | None = None,
        page: int | None = None,
    ) -> ApiResponse[WebhookDeliveryPage]:
        """List webhook deliveries with response metadata."""
        return await self._transport.execute_raw(
            build_list_webhook_deliveries(status=status, type=type, page=page)
        )

    async def get_delivery(self, delivery: UUID) -> ApiResponse[WebhookDeliveryDetail]:
        """Fetch webhook delivery details with response metadata."""
        return await self._transport.execute_raw(build_get_webhook_delivery(delivery))

    async def redeliver(self, delivery: UUID) -> ApiResponse[WebhookDelivery]:
        """Queue a webhook redelivery (``202``) with response metadata."""
        return await self._transport.execute_raw(
            build_redeliver_webhook_delivery(delivery)
        )


class AsyncWebhooksResource(AsyncResource):
    """Asynchronous operations under the ``webhooks`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawWebhooksResource(transport)

    async def get(self) -> WebhookEndpoint:
        """Fetch the configured webhook endpoint."""
        return await self._transport.execute(build_get_webhook())

    async def put(self, body: WebhookEndpointPut) -> WebhookEndpoint:
        """Create or replace the webhook endpoint configuration."""
        return await self._transport.execute(build_put_webhook(body))

    async def delete(self) -> None:
        """Remove the configured webhook endpoint (``204 No Content``)."""
        return await self._transport.execute(build_delete_webhook())

    async def ping(self) -> PingResult:
        """Send a test ping event to the configured webhook endpoint."""
        return await self._transport.execute(build_ping_webhook())

    async def list_deliveries(
        self,
        *,
        status: WebhookDeliveryStatus | str | None = None,
        type: WebhookEventType | str | None = None,
        page: int | None = None,
    ) -> WebhookDeliveryPage:
        """List webhook delivery attempts using page pagination."""
        return await self._transport.execute(
            build_list_webhook_deliveries(status=status, type=type, page=page)
        )

    async def get_delivery(self, delivery: UUID) -> WebhookDeliveryDetail:
        """Fetch full details and attempts for a single delivery."""
        return await self._transport.execute(build_get_webhook_delivery(delivery))

    async def redeliver(self, delivery: UUID) -> WebhookDelivery:
        """Trigger a redelivery (``202 Accepted``)."""
        return await self._transport.execute(build_redeliver_webhook_delivery(delivery))
