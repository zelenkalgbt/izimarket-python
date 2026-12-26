"""Models for the ``orders`` OpenAPI tag."""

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
from izimarket.models.common import Money


class OrderStatus(StrEnum):
    """Order lifecycle status."""

    PAID = "paid"
    DELIVERED = "delivered"
    DISPUTED = "disputed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


OpenOrderStatus = Annotated[
    OrderStatus | str,
    BeforeValidator(make_open_enum_validator(OrderStatus)),
]


class ParameterType(StrEnum):
    """Lot parameter group input type."""

    RADIO = "radio"
    CHECKBOX = "checkbox"
    TEXT = "text"
    TEXTAREA = "textarea"


OpenParameterType = Annotated[
    ParameterType | str,
    BeforeValidator(make_open_enum_validator(ParameterType)),
]


class OrderParameterOption(ResponseModel):
    """Chosen option snapshot inside :class:`OrderParameter`."""

    option_id: int
    label_ru: str
    label_en: str | None
    price_delta_minor: int


class OrderParameter(ResponseModel):
    """Lot parameter group with the buyer's selection at purchase time."""

    group_id: int
    type: OpenParameterType
    title_ru: str
    title_en: str | None
    options: list[OrderParameterOption]
    value: str | None


class OrderRefund(ResponseModel):
    """Refund block nested inside :class:`Order`."""

    amount: Money


class OrderDeliveryReveal(ResponseModel):
    """Screen-recording reveal requirement state on an order."""

    required: bool
    revealed_at: datetime | None


class OrderBuyer(ResponseModel):
    """Buyer details and submitted inputs on an order."""

    id: UUID
    username: str | None
    inputs: dict[str, Any]
    parameters: list[OrderParameter]


class Order(ResponseModel):
    """Seller order snapshot."""

    id: UUID
    status: OpenOrderStatus
    product_id: UUID
    quantity: int
    amount: Money
    commission: Money
    seller_amount: Money
    refund: OrderRefund | None
    created_at: datetime | None
    deliver_due_at: datetime
    delivered_at: datetime | None
    confirm_due_at: datetime | None
    closed_at: datetime | None
    payout_due_at: datetime | None
    paid_out_at: datetime | None
    updated_at: datetime
    product_title: str | None
    payout_held: bool
    delivery_reveal: OrderDeliveryReveal
    cost: Money | None
    profit: Money | None
    buyer: OrderBuyer


class OrderPage(ResponseModel):
    """Cursor-paginated page of orders."""

    items: list[Order]
    has_next_page: bool
    next_cursor: str | None


class OrderDeliver(RequestModel):
    """Request body for ``POST /orders/{order}/deliver``."""

    content: str | None = None
    fields: dict[str, str | None] | None = None
    reveal_required: bool | None = None


class OrderCancel(RequestModel):
    """Request body for ``POST /orders/{order}/cancel``."""

    reason: str
