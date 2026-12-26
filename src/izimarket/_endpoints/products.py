"""Endpoint builders for the ``products`` OpenAPI tag (17 operations)."""

from __future__ import annotations

from uuid import UUID

from izimarket._endpoints import optional_headers
from izimarket._http.request import RequestSpec, ResponseKind
from izimarket._protocol.constants import API_PREFIX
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
from izimarket.types import UNSET


def build_list_products(
    *,
    page: int | None = None,
    status: ProductStatus | str | None = None,
    game: str | None = None,
    search: str | None = None,
    sort: ProductSort | str | None = None,
) -> RequestSpec[ProductPage]:
    """Build ``GET /api/public/v1/products``."""
    return RequestSpec(
        method="GET",
        path="/products",
        api_prefix=API_PREFIX,
        params={
            "page": page,
            "status": status,
            "game": game,
            "search": search,
            "sort": sort,
        },
        parser=ProductPage.model_validate,
    )


def build_create_product(
    body: ProductCreate,
    *,
    idempotency_key: str | None = None,
) -> RequestSpec[ProductDetail]:
    """Build ``POST /api/public/v1/products``."""
    return RequestSpec(
        method="POST",
        path="/products",
        api_prefix=API_PREFIX,
        json_body=body,
        headers=optional_headers(idempotency_key=idempotency_key),
        expected_statuses=frozenset({201}),
        parser=ProductDetail.model_validate,
    )


def build_bulk_update_products(
    body: ProductBulkUpdate,
) -> RequestSpec[ProductBulkResult]:
    """Build ``POST /api/public/v1/products/bulk-update``."""
    return RequestSpec(
        method="POST",
        path="/products/bulk-update",
        api_prefix=API_PREFIX,
        json_body=body,
        parser=ProductBulkResult.model_validate,
    )


def build_bulk_create_products(
    body: ProductBulkCreate,
    *,
    idempotency_key: str,
) -> RequestSpec[ProductBulkCreateResult]:
    """Build ``POST /api/public/v1/products/bulk-create``.

    Per the operation description and ``422`` example in
    ``izimarket-openapi.json``, ``Idempotency-Key`` is required.
    """
    return RequestSpec(
        method="POST",
        path="/products/bulk-create",
        api_prefix=API_PREFIX,
        json_body=body,
        headers=optional_headers(idempotency_key=idempotency_key),
        parser=ProductBulkCreateResult.model_validate,
    )


def build_create_product_group(
    body: ProductGroupWrite,
    *,
    idempotency_key: str | None = None,
) -> RequestSpec[ProductGroup]:
    """Build ``POST /api/public/v1/products/groups``."""
    return RequestSpec(
        method="POST",
        path="/products/groups",
        api_prefix=API_PREFIX,
        json_body=body,
        headers=optional_headers(idempotency_key=idempotency_key),
        expected_statuses=frozenset({201}),
        parser=ProductGroup.model_validate,
    )


def build_get_product_group(group: UUID) -> RequestSpec[ProductGroup]:
    """Build ``GET /api/public/v1/products/groups/{group}``."""
    return RequestSpec(
        method="GET",
        path=f"/products/groups/{group}",
        api_prefix=API_PREFIX,
        parser=ProductGroup.model_validate,
    )


def build_replace_product_group(
    group: UUID,
    body: ProductGroupWrite,
) -> RequestSpec[ProductGroup]:
    """Build ``PUT /api/public/v1/products/groups/{group}``."""
    return RequestSpec(
        method="PUT",
        path=f"/products/groups/{group}",
        api_prefix=API_PREFIX,
        json_body=body,
        parser=ProductGroup.model_validate,
    )


def build_disband_product_group(group: UUID) -> RequestSpec[None]:
    """Build ``DELETE /api/public/v1/products/groups/{group}``."""
    return RequestSpec(
        method="DELETE",
        path=f"/products/groups/{group}",
        api_prefix=API_PREFIX,
        expected_statuses=frozenset({204}),
        response_kind=ResponseKind.EMPTY,
        parser=lambda _: None,
    )


def build_get_product(product: UUID) -> RequestSpec[ProductDetail]:
    """Build ``GET /api/public/v1/products/{product}``."""
    return RequestSpec(
        method="GET",
        path=f"/products/{product}",
        api_prefix=API_PREFIX,
        parser=ProductDetail.model_validate,
    )


def build_update_product(
    product: UUID,
    body: ProductUpdate,
) -> RequestSpec[ProductDetail]:
    """Build ``PATCH /api/public/v1/products/{product}``."""
    return RequestSpec(
        method="PATCH",
        path=f"/products/{product}",
        api_prefix=API_PREFIX,
        json_body=body,
        parser=ProductDetail.model_validate,
    )


def build_delete_product(product: UUID) -> RequestSpec[None]:
    """Build ``DELETE /api/public/v1/products/{product}``."""
    return RequestSpec(
        method="DELETE",
        path=f"/products/{product}",
        api_prefix=API_PREFIX,
        expected_statuses=frozenset({204}),
        response_kind=ResponseKind.EMPTY,
        parser=lambda _: None,
    )


def build_add_product_variant(
    product: UUID,
    body: ProductVariantCreate,
    *,
    idempotency_key: str | None = None,
) -> RequestSpec[ProductDetail]:
    """Build ``POST /api/public/v1/products/{product}/variants``."""
    return RequestSpec(
        method="POST",
        path=f"/products/{product}/variants",
        api_prefix=API_PREFIX,
        json_body=body,
        headers=optional_headers(idempotency_key=idempotency_key),
        expected_statuses=frozenset({201}),
        parser=ProductDetail.model_validate,
    )


def build_copy_variant_texts(
    product: UUID,
    body: VariantTextsCopy | None = None,
) -> RequestSpec[VariantTextsResult]:
    """Build ``POST /api/public/v1/products/{product}/variants/texts``."""
    return RequestSpec(
        method="POST",
        path=f"/products/{product}/variants/texts",
        api_prefix=API_PREFIX,
        json_body=UNSET if body is None else body,
        parser=VariantTextsResult.model_validate,
    )


def build_publish_product(
    product: UUID,
    body: ProductPublish | None = None,
) -> RequestSpec[ProductDetail]:
    """Build ``POST /api/public/v1/products/{product}/publish``."""
    return RequestSpec(
        method="POST",
        path=f"/products/{product}/publish",
        api_prefix=API_PREFIX,
        json_body=UNSET if body is None else body,
        parser=ProductDetail.model_validate,
    )


def build_unpublish_product(product: UUID) -> RequestSpec[ProductDetail]:
    """Build ``POST /api/public/v1/products/{product}/unpublish``."""
    return RequestSpec(
        method="POST",
        path=f"/products/{product}/unpublish",
        api_prefix=API_PREFIX,
        parser=ProductDetail.model_validate,
    )


def build_set_product_price(
    product: UUID,
    body: ProductPrice,
) -> RequestSpec[ProductDetail]:
    """Build ``PUT /api/public/v1/products/{product}/price``."""
    return RequestSpec(
        method="PUT",
        path=f"/products/{product}/price",
        api_prefix=API_PREFIX,
        json_body=body,
        parser=ProductDetail.model_validate,
    )


def build_set_product_quantity(
    product: UUID,
    body: ProductQuantity,
) -> RequestSpec[ProductDetail]:
    """Build ``PUT /api/public/v1/products/{product}/quantity``."""
    return RequestSpec(
        method="PUT",
        path=f"/products/{product}/quantity",
        api_prefix=API_PREFIX,
        json_body=body,
        parser=ProductDetail.model_validate,
    )
