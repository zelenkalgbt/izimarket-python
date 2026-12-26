"""Endpoint builders for the ``orders`` OpenAPI tag."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from izimarket._http.request import RequestSpec
from izimarket._protocol.constants import API_PREFIX
from izimarket.models.orders import (
    Order,
    OrderCancel,
    OrderDeliver,
    OrderPage,
    OrderStatus,
)


def build_list_orders(
    *,
    status: OrderStatus | str | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    product_id: UUID | None = None,
    updated_since: datetime | None = None,
    cursor: str | None = None,
    limit: int | None = None,
) -> RequestSpec[OrderPage]:
    """Build ``GET /api/public/v1/orders``."""
    return RequestSpec(
        method="GET",
        path="/orders",
        api_prefix=API_PREFIX,
        params={
            "status": status,
            "created_from": created_from,
            "created_to": created_to,
            "product_id": product_id,
            "updated_since": updated_since,
            "cursor": cursor,
            "limit": limit,
        },
        parser=OrderPage.model_validate,
    )


def build_get_order(order: UUID) -> RequestSpec[Order]:
    """Build ``GET /api/public/v1/orders/{order}``."""
    return RequestSpec(
        method="GET",
        path=f"/orders/{order}",
        api_prefix=API_PREFIX,
        parser=Order.model_validate,
    )


def build_deliver_order(order: UUID, body: OrderDeliver) -> RequestSpec[Order]:
    """Build ``POST /api/public/v1/orders/{order}/deliver``."""
    return RequestSpec(
        method="POST",
        path=f"/orders/{order}/deliver",
        api_prefix=API_PREFIX,
        json_body=body,
        parser=Order.model_validate,
    )


def build_cancel_order(order: UUID, body: OrderCancel) -> RequestSpec[Order]:
    """Build ``POST /api/public/v1/orders/{order}/cancel``."""
    return RequestSpec(
        method="POST",
        path=f"/orders/{order}/cancel",
        api_prefix=API_PREFIX,
        json_body=body,
        parser=Order.model_validate,
    )


def build_refund_order(order: UUID) -> RequestSpec[Order]:
    """Build ``POST /api/public/v1/orders/{order}/refund``."""
    return RequestSpec(
        method="POST",
        path=f"/orders/{order}/refund",
        api_prefix=API_PREFIX,
        parser=Order.model_validate,
    )
