"""Resource wrappers for the ``orders`` OpenAPI tag."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from izimarket._endpoints.orders import (
    build_cancel_order,
    build_deliver_order,
    build_get_order,
    build_list_orders,
    build_refund_order,
)
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket.models.orders import (
    Order,
    OrderCancel,
    OrderDeliver,
    OrderPage,
    OrderStatus,
)
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse


class RawOrdersResource(SyncResource):
    """Raw-metadata counterpart to :class:`OrdersResource`."""

    def list(
        self,
        *,
        status: OrderStatus | str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
        product_id: UUID | None = None,
        updated_since: datetime | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ApiResponse[OrderPage]:
        """List orders with response metadata."""
        return self._transport.execute_raw(
            build_list_orders(
                status=status,
                created_from=created_from,
                created_to=created_to,
                product_id=product_id,
                updated_since=updated_since,
                cursor=cursor,
                limit=limit,
            )
        )

    def get(self, order: UUID) -> ApiResponse[Order]:
        """Fetch a single order with response metadata."""
        return self._transport.execute_raw(build_get_order(order))

    def deliver(self, order: UUID, body: OrderDeliver) -> ApiResponse[Order]:
        """Deliver an order with response metadata."""
        return self._transport.execute_raw(build_deliver_order(order, body))

    def cancel(self, order: UUID, body: OrderCancel) -> ApiResponse[Order]:
        """Cancel an order with response metadata."""
        return self._transport.execute_raw(build_cancel_order(order, body))

    def refund(self, order: UUID) -> ApiResponse[Order]:
        """Refund a disputed order with response metadata."""
        return self._transport.execute_raw(build_refund_order(order))


class OrdersResource(SyncResource):
    """Synchronous operations under the ``orders`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawOrdersResource(transport)

    def list(
        self,
        *,
        status: OrderStatus | str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
        product_id: UUID | None = None,
        updated_since: datetime | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> OrderPage:
        """List seller orders using cursor pagination."""
        return self._transport.execute(
            build_list_orders(
                status=status,
                created_from=created_from,
                created_to=created_to,
                product_id=product_id,
                updated_since=updated_since,
                cursor=cursor,
                limit=limit,
            )
        )

    def get(self, order: UUID) -> Order:
        """Fetch a single order by UUID."""
        return self._transport.execute(build_get_order(order))

    def deliver(self, order: UUID, body: OrderDeliver) -> Order:
        """Deliver goods for a paid order."""
        return self._transport.execute(build_deliver_order(order, body))

    def cancel(self, order: UUID, body: OrderCancel) -> Order:
        """Cancel an order with an explicit reason."""
        return self._transport.execute(build_cancel_order(order, body))

    def refund(self, order: UUID) -> Order:
        """Refund a disputed order."""
        return self._transport.execute(build_refund_order(order))


class AsyncRawOrdersResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncOrdersResource`."""

    async def list(
        self,
        *,
        status: OrderStatus | str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
        product_id: UUID | None = None,
        updated_since: datetime | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ApiResponse[OrderPage]:
        """List orders with response metadata."""
        return await self._transport.execute_raw(
            build_list_orders(
                status=status,
                created_from=created_from,
                created_to=created_to,
                product_id=product_id,
                updated_since=updated_since,
                cursor=cursor,
                limit=limit,
            )
        )

    async def get(self, order: UUID) -> ApiResponse[Order]:
        """Fetch a single order with response metadata."""
        return await self._transport.execute_raw(build_get_order(order))

    async def deliver(self, order: UUID, body: OrderDeliver) -> ApiResponse[Order]:
        """Deliver an order with response metadata."""
        return await self._transport.execute_raw(build_deliver_order(order, body))

    async def cancel(self, order: UUID, body: OrderCancel) -> ApiResponse[Order]:
        """Cancel an order with response metadata."""
        return await self._transport.execute_raw(build_cancel_order(order, body))

    async def refund(self, order: UUID) -> ApiResponse[Order]:
        """Refund a disputed order with response metadata."""
        return await self._transport.execute_raw(build_refund_order(order))


class AsyncOrdersResource(AsyncResource):
    """Asynchronous operations under the ``orders`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawOrdersResource(transport)

    async def list(
        self,
        *,
        status: OrderStatus | str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
        product_id: UUID | None = None,
        updated_since: datetime | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> OrderPage:
        """List seller orders using cursor pagination."""
        return await self._transport.execute(
            build_list_orders(
                status=status,
                created_from=created_from,
                created_to=created_to,
                product_id=product_id,
                updated_since=updated_since,
                cursor=cursor,
                limit=limit,
            )
        )

    async def get(self, order: UUID) -> Order:
        """Fetch a single order by UUID."""
        return await self._transport.execute(build_get_order(order))

    async def deliver(self, order: UUID, body: OrderDeliver) -> Order:
        """Deliver goods for a paid order."""
        return await self._transport.execute(build_deliver_order(order, body))

    async def cancel(self, order: UUID, body: OrderCancel) -> Order:
        """Cancel an order with an explicit reason."""
        return await self._transport.execute(build_cancel_order(order, body))

    async def refund(self, order: UUID) -> Order:
        """Refund a disputed order."""
        return await self._transport.execute(build_refund_order(order))
