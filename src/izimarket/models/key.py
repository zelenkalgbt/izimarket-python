"""Models for the ``key`` OpenAPI tag (``GET /api/public/v1/me``)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from izimarket.models._base import ResponseModel


class ApiKey(ResponseModel):
    """Metadata of the seller API key used for the current request."""

    id: UUID
    name: str
    prefix: str
    scopes: list[str]
    expires_at: datetime
    expired: bool
    last_used_at: datetime | None
    last_used_ip: str | None
    created_at: datetime


class KeyOwner(ResponseModel):
    """Owner account identity paired with the active API key metadata."""

    user_id: UUID
    username: str
    key: ApiKey
