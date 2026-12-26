"""Endpoint builders for the ``account`` OpenAPI tag."""

from __future__ import annotations

from izimarket._http.request import RequestSpec
from izimarket._protocol.constants import API_PREFIX
from izimarket.models.account import Account, Balance


def build_get_account() -> RequestSpec[Account]:
    """Build ``GET /api/public/v1/account``."""
    return RequestSpec(
        method="GET",
        path="/account",
        api_prefix=API_PREFIX,
        parser=Account.model_validate,
    )


def build_get_balance() -> RequestSpec[Balance]:
    """Build ``GET /api/public/v1/balance``."""
    return RequestSpec(
        method="GET",
        path="/balance",
        api_prefix=API_PREFIX,
        parser=Balance.model_validate,
    )
