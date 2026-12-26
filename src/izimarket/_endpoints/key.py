"""Endpoint builders for the ``key`` OpenAPI tag."""

from __future__ import annotations

from izimarket._http.request import RequestSpec
from izimarket._protocol.constants import API_PREFIX
from izimarket.models.key import KeyOwner


def build_get_me() -> RequestSpec[KeyOwner]:
    """Build ``GET /api/public/v1/me``."""
    return RequestSpec(
        method="GET",
        path="/me",
        api_prefix=API_PREFIX,
        parser=KeyOwner.model_validate,
    )
