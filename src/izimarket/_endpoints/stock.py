"""Endpoint builders for the ``stock`` OpenAPI tag."""

from __future__ import annotations

from uuid import UUID

from izimarket._endpoints import optional_headers
from izimarket._http.request import RequestSpec, ResponseKind
from izimarket._protocol.constants import API_PREFIX
from izimarket.models.stock import (
    StockAdd,
    StockAdded,
    StockDeleted,
    StockPage,
    StockSelection,
    StockUnitStatus,
)


def build_list_stock(
    product: UUID,
    *,
    status: StockUnitStatus | str | None = None,
    page: int | None = None,
    per_page: int | None = None,
    q: str | None = None,
) -> RequestSpec[StockPage]:
    """Build ``GET /api/public/v1/products/{product}/stock``."""
    return RequestSpec(
        method="GET",
        path=f"/products/{product}/stock",
        api_prefix=API_PREFIX,
        params={
            "status": status,
            "page": page,
            "per_page": per_page,
            "q": q,
        },
        parser=StockPage.model_validate,
    )


def build_add_stock(
    product: UUID,
    body: StockAdd,
    *,
    idempotency_key: str | None = None,
) -> RequestSpec[StockAdded]:
    """Build ``POST /api/public/v1/products/{product}/stock``."""
    return RequestSpec(
        method="POST",
        path=f"/products/{product}/stock",
        api_prefix=API_PREFIX,
        json_body=body,
        headers=optional_headers(idempotency_key=idempotency_key),
        expected_statuses=frozenset({201}),
        parser=StockAdded.model_validate,
    )


def build_bulk_delete_stock(
    product: UUID,
    body: StockSelection,
) -> RequestSpec[StockDeleted]:
    """Build ``POST /api/public/v1/products/{product}/stock/bulk-delete``."""
    return RequestSpec(
        method="POST",
        path=f"/products/{product}/stock/bulk-delete",
        api_prefix=API_PREFIX,
        json_body=body,
        parser=StockDeleted.model_validate,
    )


def build_delete_stock_item(product: UUID, item: int) -> RequestSpec[None]:
    """Build ``DELETE /api/public/v1/products/{product}/stock/{item}``."""
    return RequestSpec(
        method="DELETE",
        path=f"/products/{product}/stock/{item}",
        api_prefix=API_PREFIX,
        expected_statuses=frozenset({204}),
        response_kind=ResponseKind.EMPTY,
        parser=lambda _: None,
    )
