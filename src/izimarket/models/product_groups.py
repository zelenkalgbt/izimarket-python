"""Product group and variant models for the ``products`` OpenAPI tag."""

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
from izimarket.models.products import OpenProductStatus


class VariantTextOutcome(StrEnum):
    """Per-neighbour result of ``POST /products/{product}/variants/texts``."""

    APPLIED = "applied"
    UNCHANGED = "unchanged"
    STALE = "stale"
    REFUSED = "refused"


OpenVariantTextOutcome = Annotated[
    VariantTextOutcome | str,
    BeforeValidator(make_open_enum_validator(VariantTextOutcome)),
]


class ProductGroupAxis(ResponseModel):
    """Grouping axis metadata inside :class:`ProductGroup`."""

    key: str
    name: str


class ProductGroupMember(ResponseModel):
    """Single product entry belonging to a :class:`ProductGroup`."""

    id: UUID
    title: str
    status: OpenProductStatus
    value: int | None
    value_label: str | None


class ProductGroup(ResponseModel):
    """Product variant group returned by group endpoints."""

    id: UUID
    subcategory_id: int
    axis: ProductGroupAxis
    products: list[ProductGroupMember]
    created_at: datetime


class ProductGroupWrite(RequestModel):
    """Request body for creating or replacing a product group."""

    product_ids: list[UUID]


class ProductVariantCreate(RequestModel):
    """Request body for ``POST /products/{product}/variants``."""

    value: int
    price_minor: int
    quantity: int
    cost_minor: int | None = None
    min_order_quantity: int | None = None


class VariantVersionRef(RequestModel):
    """Expected neighbour product version for ``copy_variant_texts``."""

    id: UUID
    version: int


class VariantTextsCopy(RequestModel):
    """Optional request body for ``POST /products/{product}/variants/texts``."""

    versions: list[VariantVersionRef] | None = None


class VariantTextsItemResult(ResponseModel):
    """Per-neighbour result row in :class:`VariantTextsResult`."""

    product_id: UUID
    outcome: OpenVariantTextOutcome
    version: int
    status: OpenProductStatus
    error: dict[str, Any] | None


class VariantTextsResult(ResponseModel):
    """Response payload for ``POST /products/{product}/variants/texts``."""

    product_id: UUID
    group_id: UUID
    applied: int
    results: list[VariantTextsItemResult]
