"""Resource wrappers for the ``products`` OpenAPI tag (17 operations)."""

from __future__ import annotations

from uuid import UUID

from izimarket._endpoints.products import (
    build_add_product_variant,
    build_bulk_create_products,
    build_bulk_update_products,
    build_copy_variant_texts,
    build_create_product,
    build_create_product_group,
    build_delete_product,
    build_disband_product_group,
    build_get_product,
    build_get_product_group,
    build_list_products,
    build_publish_product,
    build_replace_product_group,
    build_set_product_price,
    build_set_product_quantity,
    build_unpublish_product,
    build_update_product,
)
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket.models.product_bulk import (
    ProductBulkCreate,
    ProductBulkCreateResult,
    ProductBulkResult,
    ProductBulkUpdate,
)
from izimarket.models.product_groups import (
    ProductGroup,
    ProductGroupWrite,
    ProductVariantCreate,
    VariantTextsCopy,
    VariantTextsResult,
)
from izimarket.models.products import (
    ProductCreate,
    ProductDetail,
    ProductPage,
    ProductPrice,
    ProductPublish,
    ProductQuantity,
    ProductSort,
    ProductStatus,
    ProductUpdate,
)
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse


class RawProductsResource(SyncResource):
    """Raw-metadata counterpart to :class:`ProductsResource`."""

    def list(
        self,
        *,
        page: int | None = None,
        status: ProductStatus | str | None = None,
        game: str | None = None,
        search: str | None = None,
        sort: ProductSort | str | None = None,
    ) -> ApiResponse[ProductPage]:
        """List products with response metadata."""
        return self._transport.execute_raw(
            build_list_products(
                page=page,
                status=status,
                game=game,
                search=search,
                sort=sort,
            )
        )

    def create(
        self,
        body: ProductCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ProductDetail]:
        """Create a product with response metadata."""
        return self._transport.execute_raw(
            build_create_product(body, idempotency_key=idempotency_key)
        )

    def bulk_update(self, body: ProductBulkUpdate) -> ApiResponse[ProductBulkResult]:
        """Bulk-update products with response metadata."""
        return self._transport.execute_raw(build_bulk_update_products(body))

    def bulk_create(
        self,
        body: ProductBulkCreate,
        *,
        idempotency_key: str,
    ) -> ApiResponse[ProductBulkCreateResult]:
        """Bulk-create products with response metadata."""
        return self._transport.execute_raw(
            build_bulk_create_products(body, idempotency_key=idempotency_key)
        )

    def create_group(
        self,
        body: ProductGroupWrite,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ProductGroup]:
        """Create a product group with response metadata."""
        return self._transport.execute_raw(
            build_create_product_group(body, idempotency_key=idempotency_key)
        )

    def get_group(self, group: UUID) -> ApiResponse[ProductGroup]:
        """Fetch a product group with response metadata."""
        return self._transport.execute_raw(build_get_product_group(group))

    def replace_group(
        self,
        group: UUID,
        body: ProductGroupWrite,
    ) -> ApiResponse[ProductGroup]:
        """Replace a product group with response metadata."""
        return self._transport.execute_raw(build_replace_product_group(group, body))

    def disband_group(self, group: UUID) -> ApiResponse[None]:
        """Disband a product group with response metadata."""
        return self._transport.execute_raw(build_disband_product_group(group))

    def get(self, product: UUID) -> ApiResponse[ProductDetail]:
        """Fetch a single product with response metadata."""
        return self._transport.execute_raw(build_get_product(product))

    def update(
        self,
        product: UUID,
        body: ProductUpdate,
    ) -> ApiResponse[ProductDetail]:
        """Update a product with response metadata."""
        return self._transport.execute_raw(build_update_product(product, body))

    def delete(self, product: UUID) -> ApiResponse[None]:
        """Delete a product with response metadata."""
        return self._transport.execute_raw(build_delete_product(product))

    def add_variant(
        self,
        product: UUID,
        body: ProductVariantCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ProductDetail]:
        """Add a variant to a product with response metadata."""
        return self._transport.execute_raw(
            build_add_product_variant(product, body, idempotency_key=idempotency_key)
        )

    def copy_variant_texts(
        self,
        product: UUID,
        body: VariantTextsCopy | None = None,
    ) -> ApiResponse[VariantTextsResult]:
        """Copy texts across group variants with response metadata."""
        return self._transport.execute_raw(build_copy_variant_texts(product, body))

    def publish(
        self,
        product: UUID,
        body: ProductPublish | None = None,
    ) -> ApiResponse[ProductDetail]:
        """Publish a product with response metadata."""
        return self._transport.execute_raw(build_publish_product(product, body))

    def unpublish(self, product: UUID) -> ApiResponse[ProductDetail]:
        """Unpublish a product with response metadata."""
        return self._transport.execute_raw(build_unpublish_product(product))

    def set_price(
        self,
        product: UUID,
        body: ProductPrice,
    ) -> ApiResponse[ProductDetail]:
        """Set a product price with response metadata."""
        return self._transport.execute_raw(build_set_product_price(product, body))

    def set_quantity(
        self,
        product: UUID,
        body: ProductQuantity,
    ) -> ApiResponse[ProductDetail]:
        """Set a product quantity with response metadata."""
        return self._transport.execute_raw(build_set_product_quantity(product, body))


class ProductsResource(SyncResource):
    """Synchronous operations under the ``products`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawProductsResource(transport)

    def list(
        self,
        *,
        page: int | None = None,
        status: ProductStatus | str | None = None,
        game: str | None = None,
        search: str | None = None,
        sort: ProductSort | str | None = None,
    ) -> ProductPage:
        """List seller products using page pagination."""
        return self._transport.execute(
            build_list_products(
                page=page,
                status=status,
                game=game,
                search=search,
                sort=sort,
            )
        )

    def create(
        self,
        body: ProductCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ProductDetail:
        """Create a new product listing."""
        return self._transport.execute(
            build_create_product(body, idempotency_key=idempotency_key)
        )

    def bulk_update(self, body: ProductBulkUpdate) -> ProductBulkResult:
        """Update prices, quantities, or minimum orders in bulk."""
        return self._transport.execute(build_bulk_update_products(body))

    def bulk_create(
        self,
        body: ProductBulkCreate,
        *,
        idempotency_key: str,
    ) -> ProductBulkCreateResult:
        """Create up to 50 products in one call (requires ``idempotency_key``)."""
        return self._transport.execute(
            build_bulk_create_products(body, idempotency_key=idempotency_key)
        )

    def create_group(
        self,
        body: ProductGroupWrite,
        *,
        idempotency_key: str | None = None,
    ) -> ProductGroup:
        """Group products sharing a subcategory and variant axis."""
        return self._transport.execute(
            build_create_product_group(body, idempotency_key=idempotency_key)
        )

    def get_group(self, group: UUID) -> ProductGroup:
        """Fetch a product group by UUID."""
        return self._transport.execute(build_get_product_group(group))

    def replace_group(self, group: UUID, body: ProductGroupWrite) -> ProductGroup:
        """Replace the full set of members in a product group."""
        return self._transport.execute(build_replace_product_group(group, body))

    def disband_group(self, group: UUID) -> None:
        """Disband a product group (``204 No Content``)."""
        return self._transport.execute(build_disband_product_group(group))

    def get(self, product: UUID) -> ProductDetail:
        """Fetch full product details by UUID."""
        return self._transport.execute(build_get_product(product))

    def update(self, product: UUID, body: ProductUpdate) -> ProductDetail:
        """Partially update a product using optimistic ``version`` locking."""
        return self._transport.execute(build_update_product(product, body))

    def delete(self, product: UUID) -> None:
        """Delete a product (``204 No Content``)."""
        return self._transport.execute(build_delete_product(product))

    def add_variant(
        self,
        product: UUID,
        body: ProductVariantCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ProductDetail:
        """Create a variant attached to an existing product."""
        return self._transport.execute(
            build_add_product_variant(product, body, idempotency_key=idempotency_key)
        )

    def copy_variant_texts(
        self,
        product: UUID,
        body: VariantTextsCopy | None = None,
    ) -> VariantTextsResult:
        """Copy title, description, and translations to sibling variants."""
        return self._transport.execute(build_copy_variant_texts(product, body))

    def publish(
        self,
        product: UUID,
        body: ProductPublish | None = None,
    ) -> ProductDetail:
        """Publish a draft or hidden product."""
        return self._transport.execute(build_publish_product(product, body))

    def unpublish(self, product: UUID) -> ProductDetail:
        """Take an active product off sale."""
        return self._transport.execute(build_unpublish_product(product))

    def set_price(self, product: UUID, body: ProductPrice) -> ProductDetail:
        """Set a product's listed price in minor units."""
        return self._transport.execute(build_set_product_price(product, body))

    def set_quantity(self, product: UUID, body: ProductQuantity) -> ProductDetail:
        """Set a product's available quantity."""
        return self._transport.execute(build_set_product_quantity(product, body))


class AsyncRawProductsResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncProductsResource`."""

    async def list(
        self,
        *,
        page: int | None = None,
        status: ProductStatus | str | None = None,
        game: str | None = None,
        search: str | None = None,
        sort: ProductSort | str | None = None,
    ) -> ApiResponse[ProductPage]:
        """List products with response metadata."""
        return await self._transport.execute_raw(
            build_list_products(
                page=page,
                status=status,
                game=game,
                search=search,
                sort=sort,
            )
        )

    async def create(
        self,
        body: ProductCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ProductDetail]:
        """Create a product with response metadata."""
        return await self._transport.execute_raw(
            build_create_product(body, idempotency_key=idempotency_key)
        )

    async def bulk_update(
        self, body: ProductBulkUpdate
    ) -> ApiResponse[ProductBulkResult]:
        """Bulk-update products with response metadata."""
        return await self._transport.execute_raw(build_bulk_update_products(body))

    async def bulk_create(
        self,
        body: ProductBulkCreate,
        *,
        idempotency_key: str,
    ) -> ApiResponse[ProductBulkCreateResult]:
        """Bulk-create products with response metadata."""
        return await self._transport.execute_raw(
            build_bulk_create_products(body, idempotency_key=idempotency_key)
        )

    async def create_group(
        self,
        body: ProductGroupWrite,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ProductGroup]:
        """Create a product group with response metadata."""
        return await self._transport.execute_raw(
            build_create_product_group(body, idempotency_key=idempotency_key)
        )

    async def get_group(self, group: UUID) -> ApiResponse[ProductGroup]:
        """Fetch a product group with response metadata."""
        return await self._transport.execute_raw(build_get_product_group(group))

    async def replace_group(
        self,
        group: UUID,
        body: ProductGroupWrite,
    ) -> ApiResponse[ProductGroup]:
        """Replace a product group with response metadata."""
        return await self._transport.execute_raw(
            build_replace_product_group(group, body)
        )

    async def disband_group(self, group: UUID) -> ApiResponse[None]:
        """Disband a product group with response metadata."""
        return await self._transport.execute_raw(build_disband_product_group(group))

    async def get(self, product: UUID) -> ApiResponse[ProductDetail]:
        """Fetch a single product with response metadata."""
        return await self._transport.execute_raw(build_get_product(product))

    async def update(
        self,
        product: UUID,
        body: ProductUpdate,
    ) -> ApiResponse[ProductDetail]:
        """Update a product with response metadata."""
        return await self._transport.execute_raw(build_update_product(product, body))

    async def delete(self, product: UUID) -> ApiResponse[None]:
        """Delete a product with response metadata."""
        return await self._transport.execute_raw(build_delete_product(product))

    async def add_variant(
        self,
        product: UUID,
        body: ProductVariantCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ProductDetail]:
        """Add a variant to a product with response metadata."""
        return await self._transport.execute_raw(
            build_add_product_variant(product, body, idempotency_key=idempotency_key)
        )

    async def copy_variant_texts(
        self,
        product: UUID,
        body: VariantTextsCopy | None = None,
    ) -> ApiResponse[VariantTextsResult]:
        """Copy texts across group variants with response metadata."""
        return await self._transport.execute_raw(
            build_copy_variant_texts(product, body)
        )

    async def publish(
        self,
        product: UUID,
        body: ProductPublish | None = None,
    ) -> ApiResponse[ProductDetail]:
        """Publish a product with response metadata."""
        return await self._transport.execute_raw(build_publish_product(product, body))

    async def unpublish(self, product: UUID) -> ApiResponse[ProductDetail]:
        """Unpublish a product with response metadata."""
        return await self._transport.execute_raw(build_unpublish_product(product))

    async def set_price(
        self,
        product: UUID,
        body: ProductPrice,
    ) -> ApiResponse[ProductDetail]:
        """Set a product price with response metadata."""
        return await self._transport.execute_raw(build_set_product_price(product, body))

    async def set_quantity(
        self,
        product: UUID,
        body: ProductQuantity,
    ) -> ApiResponse[ProductDetail]:
        """Set a product quantity with response metadata."""
        return await self._transport.execute_raw(
            build_set_product_quantity(product, body)
        )


class AsyncProductsResource(AsyncResource):
    """Asynchronous operations under the ``products`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawProductsResource(transport)

    async def list(
        self,
        *,
        page: int | None = None,
        status: ProductStatus | str | None = None,
        game: str | None = None,
        search: str | None = None,
        sort: ProductSort | str | None = None,
    ) -> ProductPage:
        """List seller products using page pagination."""
        return await self._transport.execute(
            build_list_products(
                page=page,
                status=status,
                game=game,
                search=search,
                sort=sort,
            )
        )

    async def create(
        self,
        body: ProductCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ProductDetail:
        """Create a new product listing."""
        return await self._transport.execute(
            build_create_product(body, idempotency_key=idempotency_key)
        )

    async def bulk_update(self, body: ProductBulkUpdate) -> ProductBulkResult:
        """Update prices, quantities, or minimum orders in bulk."""
        return await self._transport.execute(build_bulk_update_products(body))

    async def bulk_create(
        self,
        body: ProductBulkCreate,
        *,
        idempotency_key: str,
    ) -> ProductBulkCreateResult:
        """Create up to 50 products in one call (requires ``idempotency_key``)."""
        return await self._transport.execute(
            build_bulk_create_products(body, idempotency_key=idempotency_key)
        )

    async def create_group(
        self,
        body: ProductGroupWrite,
        *,
        idempotency_key: str | None = None,
    ) -> ProductGroup:
        """Group products sharing a subcategory and variant axis."""
        return await self._transport.execute(
            build_create_product_group(body, idempotency_key=idempotency_key)
        )

    async def get_group(self, group: UUID) -> ProductGroup:
        """Fetch a product group by UUID."""
        return await self._transport.execute(build_get_product_group(group))

    async def replace_group(self, group: UUID, body: ProductGroupWrite) -> ProductGroup:
        """Replace the full set of members in a product group."""
        return await self._transport.execute(build_replace_product_group(group, body))

    async def disband_group(self, group: UUID) -> None:
        """Disband a product group (``204 No Content``)."""
        return await self._transport.execute(build_disband_product_group(group))

    async def get(self, product: UUID) -> ProductDetail:
        """Fetch full product details by UUID."""
        return await self._transport.execute(build_get_product(product))

    async def update(self, product: UUID, body: ProductUpdate) -> ProductDetail:
        """Partially update a product using optimistic ``version`` locking."""
        return await self._transport.execute(build_update_product(product, body))

    async def delete(self, product: UUID) -> None:
        """Delete a product (``204 No Content``)."""
        return await self._transport.execute(build_delete_product(product))

    async def add_variant(
        self,
        product: UUID,
        body: ProductVariantCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ProductDetail:
        """Create a variant attached to an existing product."""
        return await self._transport.execute(
            build_add_product_variant(product, body, idempotency_key=idempotency_key)
        )

    async def copy_variant_texts(
        self,
        product: UUID,
        body: VariantTextsCopy | None = None,
    ) -> VariantTextsResult:
        """Copy title, description, and translations to sibling variants."""
        return await self._transport.execute(build_copy_variant_texts(product, body))

    async def publish(
        self,
        product: UUID,
        body: ProductPublish | None = None,
    ) -> ProductDetail:
        """Publish a draft or hidden product."""
        return await self._transport.execute(build_publish_product(product, body))

    async def unpublish(self, product: UUID) -> ProductDetail:
        """Take an active product off sale."""
        return await self._transport.execute(build_unpublish_product(product))

    async def set_price(self, product: UUID, body: ProductPrice) -> ProductDetail:
        """Set a product's listed price in minor units."""
        return await self._transport.execute(build_set_product_price(product, body))

    async def set_quantity(self, product: UUID, body: ProductQuantity) -> ProductDetail:
        """Set a product's available quantity."""
        return await self._transport.execute(build_set_product_quantity(product, body))
