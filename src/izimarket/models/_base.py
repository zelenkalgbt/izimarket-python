"""Base Pydantic v2 model classes and forward-compatibility helpers."""

from __future__ import annotations

from collections.abc import Callable, Collection
from enum import StrEnum
from typing import Any, TypeVar

from pydantic import BaseModel, ConfigDict

EnumT = TypeVar("EnumT", bound=StrEnum)

UNKNOWN_VARIANT_TAG = "__unknown__"


class ResponseModel(BaseModel):
    """Base class for API response models.

    Uses ``extra="allow"`` so additive server fields remain accessible via
    ``model_extra`` without raising validation errors, and ``frozen=True`` so
    parsed snapshots cannot be mutated accidentally.
    """

    model_config = ConfigDict(
        extra="allow",
        frozen=True,
        populate_by_name=True,
    )


class RequestModel(BaseModel):
    """Base class for API request models.

    Uses ``extra="forbid"`` to catch caller typos locally; requests are dumped
    with ``model_dump(mode="json", by_alias=True, exclude_unset=True)``.
    """

    model_config = ConfigDict(extra="forbid")


class UnknownVariant(ResponseModel):
    """Fallback model for unrecognized discriminated-union branches in responses."""


def make_open_enum_validator(enum_cls: type[EnumT]) -> Callable[[Any], Any]:
    """Return a Pydantic ``BeforeValidator`` coercing known strings to ``enum_cls``.

    Unknown string values pass through unchanged so new server enum members do
    not crash response parsing.
    """

    def _coerce(value: Any) -> Any:
        if isinstance(value, enum_cls):
            return value
        if isinstance(value, str):
            try:
                return enum_cls(value)
            except ValueError:
                return value
        return value

    return _coerce


def make_fallback_discriminator(
    extractor: Callable[[Any], str | None],
    known_tags: Collection[str],
    *,
    unknown_tag: str = UNKNOWN_VARIANT_TAG,
) -> Callable[[Any], str]:
    """Wrap a union discriminator so unrecognized tags map to ``unknown_tag``."""
    allowed = frozenset(known_tags)

    def _discriminate(value: Any) -> str:
        if isinstance(value, UnknownVariant):
            return unknown_tag
        tag = extractor(value)
        if tag is not None and tag in allowed:
            return tag
        return unknown_tag

    return _discriminate
