"""Models for the ``stock`` OpenAPI tag."""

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


class StockUnitStatus(StrEnum):
    """Lifecycle status of an auto-delivery stock unit."""

    AVAILABLE = "available"
    SOLD = "sold"
    REPLACED = "replaced"


OpenStockUnitStatus = Annotated[
    StockUnitStatus | str,
    BeforeValidator(make_open_enum_validator(StockUnitStatus)),
]


class StockInvalidMode(StrEnum):
    """Behavior when an item in ``POST /products/{product}/stock`` is invalid."""

    REJECT = "reject"
    SKIP = "skip"


class StockRejectReason(StrEnum):
    """Reason a submitted stock line was rejected."""

    EMPTY = "empty"
    TOO_LONG = "too_long"
    DUPLICATE = "duplicate"
    ENCODING = "encoding"
    FORMAT = "format"
    MISSING_FIELD = "missing_field"
    INVALID_FIELD = "invalid_field"
    LIMIT = "limit"


OpenStockRejectReason = Annotated[
    StockRejectReason | str,
    BeforeValidator(make_open_enum_validator(StockRejectReason)),
]


class StockUnit(ResponseModel):
    """Single auto-delivery stock item."""

    id: int
    status: OpenStockUnitStatus
    content: str
    fields: dict[str, str] | None
    order_id: UUID | None
    created_at: datetime
    sold_at: datetime | None


class StockPage(ResponseModel):
    """Page of stock units.

    Note: per ``izimarket-openapi.json``, ``StockPage`` omits ``current_page``;
    callers tracking page numbers maintain the counter externally.
    """

    items: list[StockUnit]
    has_next_page: bool
    available: int
    sold: int
    matched: int | None


class StockAdd(RequestModel):
    """Request body for ``POST /products/{product}/stock``."""

    items: list[str | dict[str, Any] | None]
    delimiter: str | None = None
    on_invalid: StockInvalidMode | str | None = None


class StockRejectedItem(ResponseModel):
    """Rejected entry returned in :class:`StockAdded`."""

    line: int
    reason: OpenStockRejectReason
    product_id: UUID | None


class StockAdded(ResponseModel):
    """Response payload for ``POST /products/{product}/stock``."""

    added: int
    available: int
    rejected: list[StockRejectedItem]


class StockSelection(RequestModel):
    """Selection filter for ``POST /products/{product}/stock/bulk-delete``."""

    ids: list[int] | None = None
    all: bool | None = None
    q: str | None = None


class StockDeleted(ResponseModel):
    """Response payload for ``POST /products/{product}/stock/bulk-delete``."""

    deleted: int
    skipped: int
    available: int
