"""Models for the ``account`` OpenAPI tag."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from izimarket.models._base import ResponseModel
from izimarket.models.common import Money


class AccountAvatar(ResponseModel):
    """Avatar URLs; resized copies are ``None`` until background processing ends."""

    original: str
    thumb: str | None
    medium: str | None


class AccountStats(ResponseModel):
    """Public product and sales counters on the seller profile."""

    products: int
    sales: int


class AccountRating(ResponseModel):
    """Public review rating summary on the seller profile."""

    average: float | None
    reviews_count: int


class Account(ResponseModel):
    """Key owner's public seller profile."""

    id: UUID
    number: int
    username: str
    custom_title: str | None
    registered_at: datetime
    avatar: AccountAvatar | None
    stats: AccountStats
    rating: AccountRating


class Balance(ResponseModel):
    """Seller wallet balances."""

    balance: Money
    held: Money
    available: Money
    spend_only: Money
    currency: str
