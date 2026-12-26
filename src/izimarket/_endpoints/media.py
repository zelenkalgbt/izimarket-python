"""Endpoint builders for the ``media`` OpenAPI tag."""

from __future__ import annotations

from uuid import UUID

from izimarket._endpoints import optional_headers
from izimarket._http.request import MultipartFile, RequestSpec
from izimarket._protocol.constants import API_PREFIX
from izimarket.models.common import ImageUpload


def build_upload_image(
    file: MultipartFile,
    *,
    idempotency_key: str | None = None,
) -> RequestSpec[ImageUpload]:
    """Build ``POST /api/public/v1/media``."""
    return RequestSpec(
        method="POST",
        path="/media",
        api_prefix=API_PREFIX,
        files={"file": file},
        headers=optional_headers(idempotency_key=idempotency_key),
        expected_statuses=frozenset({201}),
        parser=ImageUpload.model_validate,
    )


def build_get_image(upload: UUID) -> RequestSpec[ImageUpload]:
    """Build ``GET /api/public/v1/media/{upload}``."""
    return RequestSpec(
        method="GET",
        path=f"/media/{upload}",
        api_prefix=API_PREFIX,
        parser=ImageUpload.model_validate,
    )
