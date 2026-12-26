"""Cross-tag schemas shared by more than one OpenAPI tag."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BeforeValidator

from izimarket.models._base import ResponseModel, make_open_enum_validator


class ImageUploadStatus(StrEnum):
    """Processing status of an uploaded image."""

    PENDING = "pending"
    READY = "ready"
    FAILED = "failed"


OpenImageUploadStatus = Annotated[
    ImageUploadStatus | str,
    BeforeValidator(make_open_enum_validator(ImageUploadStatus)),
]


class SubcategoryType(StrEnum):
    """Deal mechanics of a catalog subcategory."""

    UNIQUE = "unique"
    STOCK = "stock"
    CURRENCY = "currency"
    SERVICE = "service"


OpenSubcategoryType = Annotated[
    SubcategoryType | str,
    BeforeValidator(make_open_enum_validator(SubcategoryType)),
]


class Money(ResponseModel):
    """Monetary value represented in integer minor units and ISO currency code."""

    amount_minor: int
    currency: str


class ImageUpload(ResponseModel):
    """Uploaded image metadata returned by ``POST /media`` and ``POST /chats/media``."""

    id: UUID
    status: OpenImageUploadStatus
    expires_at: datetime
    url: str
    mime: str
    width: int
    height: int
    size_bytes: int


class CategoryRef(ResponseModel):
    """Parent category summary nested inside :class:`SubcategoryRef`."""

    id: int
    slug: str
    name: str


class SubcategoryRef(ResponseModel):
    """Subcategory summary referenced across catalog and product schemas."""

    id: int
    slug: str
    name: str
    type: OpenSubcategoryType
    unit_name: str | None
    category: CategoryRef


class RefusalData(ResponseModel):
    """Body of ``data`` inside a refusal envelope."""

    message: str
    code: str


class Refusal(ResponseModel):
    """Wire schema for API refusal envelopes (``status: false``)."""

    data: RefusalData
    status: Literal[False]

    def extra_details(self) -> dict[str, Any]:
        """Return additional machine-readable refusal fields next to ``code``."""
        return dict(self.data.model_extra or {})
