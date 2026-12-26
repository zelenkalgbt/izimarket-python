"""Resource wrappers for the ``stock`` OpenAPI tag."""

from __future__ import annotations

from uuid import UUID

from izimarket._endpoints.stock import (
    build_add_stock,
    build_bulk_delete_stock,
    build_delete_stock_item,
    build_list_stock,
)
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket.models.stock import (
    StockAdd,
    StockAdded,
    StockDeleted,
    StockPage,
    StockSelection,
    StockUnitStatus,
)
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse


class RawStockResource(SyncResource):
    """Raw-metadata counterpart to :class:`StockResource`."""

    def list(
        self,
        product: UUID,
        *,
        status: StockUnitStatus | str | None = None,
        page: int | None = None,
        per_page: int | None = None,
        q: str | None = None,
    ) -> ApiResponse[StockPage]:
        """List auto-delivery stock units with response metadata."""
        return self._transport.execute_raw(
            build_list_stock(
                product,
                status=status,
                page=page,
                per_page=per_page,
                q=q,
            )
        )

    def add(
        self,
        product: UUID,
        body: StockAdd,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[StockAdded]:
        """Append stock units with response metadata."""
        return self._transport.execute_raw(
            build_add_stock(product, body, idempotency_key=idempotency_key)
        )

    def bulk_delete(
        self,
        product: UUID,
        body: StockSelection,
    ) -> ApiResponse[StockDeleted]:
        """Bulk-delete stock units with response metadata."""
        return self._transport.execute_raw(build_bulk_delete_stock(product, body))

    def delete_item(self, product: UUID, item: int) -> ApiResponse[None]:
        """Delete a single stock unit with response metadata."""
        return self._transport.execute_raw(build_delete_stock_item(product, item))


class StockResource(SyncResource):
    """Synchronous operations under the ``stock`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawStockResource(transport)

    def list(
        self,
        product: UUID,
        *,
        status: StockUnitStatus | str | None = None,
        page: int | None = None,
        per_page: int | None = None,
        q: str | None = None,
    ) -> StockPage:
        """List auto-delivery stock units of a product."""
        return self._transport.execute(
            build_list_stock(
                product,
                status=status,
                page=page,
                per_page=per_page,
                q=q,
            )
        )

    def add(
        self,
        product: UUID,
        body: StockAdd,
        *,
        idempotency_key: str | None = None,
    ) -> StockAdded:
        """Append auto-delivery stock units to a product."""
        return self._transport.execute(
            build_add_stock(product, body, idempotency_key=idempotency_key)
        )

    def bulk_delete(
        self,
        product: UUID,
        body: StockSelection,
    ) -> StockDeleted:
        """Delete multiple stock units matching ``ids`` or ``all``/``q``."""
        return self._transport.execute(build_bulk_delete_stock(product, body))

    def delete_item(self, product: UUID, item: int) -> None:
        """Delete a single stock unit (``204 No Content``)."""
        return self._transport.execute(build_delete_stock_item(product, item))


class AsyncRawStockResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncStockResource`."""

    async def list(
        self,
        product: UUID,
        *,
        status: StockUnitStatus | str | None = None,
        page: int | None = None,
        per_page: int | None = None,
        q: str | None = None,
    ) -> ApiResponse[StockPage]:
        """List auto-delivery stock units with response metadata."""
        return await self._transport.execute_raw(
            build_list_stock(
                product,
                status=status,
                page=page,
                per_page=per_page,
                q=q,
            )
        )

    async def add(
        self,
        product: UUID,
        body: StockAdd,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[StockAdded]:
        """Append stock units with response metadata."""
        return await self._transport.execute_raw(
            build_add_stock(product, body, idempotency_key=idempotency_key)
        )

    async def bulk_delete(
        self,
        product: UUID,
        body: StockSelection,
    ) -> ApiResponse[StockDeleted]:
        """Bulk-delete stock units with response metadata."""
        return await self._transport.execute_raw(build_bulk_delete_stock(product, body))

    async def delete_item(self, product: UUID, item: int) -> ApiResponse[None]:
        """Delete a single stock unit with response metadata."""
        return await self._transport.execute_raw(build_delete_stock_item(product, item))


class AsyncStockResource(AsyncResource):
    """Asynchronous operations under the ``stock`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawStockResource(transport)

    async def list(
        self,
        product: UUID,
        *,
        status: StockUnitStatus | str | None = None,
        page: int | None = None,
        per_page: int | None = None,
        q: str | None = None,
    ) -> StockPage:
        """List auto-delivery stock units of a product."""
        return await self._transport.execute(
            build_list_stock(
                product,
                status=status,
                page=page,
                per_page=per_page,
                q=q,
            )
        )

    async def add(
        self,
        product: UUID,
        body: StockAdd,
        *,
        idempotency_key: str | None = None,
    ) -> StockAdded:
        """Append auto-delivery stock units to a product."""
        return await self._transport.execute(
            build_add_stock(product, body, idempotency_key=idempotency_key)
        )

    async def bulk_delete(
        self,
        product: UUID,
        body: StockSelection,
    ) -> StockDeleted:
        """Delete multiple stock units matching ``ids`` or ``all``/``q``."""
        return await self._transport.execute(build_bulk_delete_stock(product, body))

    async def delete_item(self, product: UUID, item: int) -> None:
        """Delete a single stock unit (``204 No Content``)."""
        return await self._transport.execute(build_delete_stock_item(product, item))
