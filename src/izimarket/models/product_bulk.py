"""Bulk product operation models with forward-compatible union fallbacks."""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import Discriminator, Tag

from izimarket.models._base import (
    UNKNOWN_VARIANT_TAG,
    RequestModel,
    ResponseModel,
    UnknownVariant,
    make_fallback_discriminator,
)
from izimarket.models.products import (
    OpenProductStatus,
    Product,
    ProductCreate,
    VariantWarning,
)


def _ok_discriminator(value: Any) -> str | None:
    flag = value.get("ok") if isinstance(value, dict) else getattr(value, "ok", None)
    if flag is True:
        return "true"
    if flag is False:
        return "false"
    return None


class ProductBulkUpdateItem(RequestModel):
    """Single row inside :class:`ProductBulkUpdate`."""

    id: UUID
    version: int | None = None
    price_minor: int | None = None
    quantity: int | None = None
    min_order_quantity: int | None = None


class ProductBulkUpdate(RequestModel):
    """Request body for ``POST /products/bulk-update``."""

    items: list[ProductBulkUpdateItem]


class ProductBulkUpdateSuccess(ResponseModel):
    """Successful row inside :class:`ProductBulkResult`."""

    id: UUID
    ok: Literal[True]
    product: Product


class ProductBulkUpdateFailure(ResponseModel):
    """Failed row inside :class:`ProductBulkResult`."""

    id: UUID
    ok: Literal[False]
    error: dict[str, Any]


ProductBulkUpdateOutcome = Annotated[
    Annotated[ProductBulkUpdateSuccess, Tag("true")]
    | Annotated[ProductBulkUpdateFailure, Tag("false")]
    | Annotated[UnknownVariant, Tag(UNKNOWN_VARIANT_TAG)],
    Discriminator(make_fallback_discriminator(_ok_discriminator, ("true", "false"))),
]


class ProductBulkResult(ResponseModel):
    """Response payload for ``POST /products/bulk-update``."""

    updated: int
    failed: int
    results: list[ProductBulkUpdateOutcome]


class ProductBulkCreateItem(ProductCreate):
    """Single product row inside :class:`ProductBulkCreate` with ``client_ref``."""

    client_ref: str | None = None


class ProductBulkCreate(RequestModel):
    """Request body for ``POST /products/bulk-create``."""

    items: list[ProductBulkCreateItem]


class ProductBulkCreateSuccess(ResponseModel):
    """Created row inside :class:`ProductBulkCreateResult`."""

    index: int
    client_ref: str | None
    ok: Literal[True]
    id: UUID
    status: OpenProductStatus
    version: int
    warnings: list[VariantWarning] | None = None


class ProductBulkCreateFailure(ResponseModel):
    """Failed or unprocessed row inside :class:`ProductBulkCreateResult`."""

    index: int
    client_ref: str | None
    ok: Literal[False]
    id: UUID | None = None
    status: OpenProductStatus | None = None
    error: dict[str, Any]


ProductBulkCreateOutcome = Annotated[
    Annotated[ProductBulkCreateSuccess, Tag("true")]
    | Annotated[ProductBulkCreateFailure, Tag("false")]
    | Annotated[UnknownVariant, Tag(UNKNOWN_VARIANT_TAG)],
    Discriminator(make_fallback_discriminator(_ok_discriminator, ("true", "false"))),
]


class ProductBulkCreateResult(ResponseModel):
    """Response payload for ``POST /products/bulk-create``."""

    created: int
    failed: int
    results: list[ProductBulkCreateOutcome]
