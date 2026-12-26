"""Declarative request descriptor shared by sync, async, and raw executors."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, BinaryIO, Generic, TypeVar

import httpx

from izimarket.types import UNSET, UnsetType

T = TypeVar("T")


class ResponseKind(StrEnum):
    """Expected response handling mode for a :class:`RequestSpec`."""

    JSON = "json"
    EMPTY = "empty"
    CONDITIONAL = "conditional"
    RAW = "raw"


@dataclass(frozen=True, slots=True)
class MultipartFile:
    """Explicit multipart file payload for upload endpoints."""

    filename: str
    content: bytes | BinaryIO
    content_type: str | None = None

    def to_httpx_tuple(
        self,
    ) -> tuple[str, bytes | BinaryIO] | tuple[str, bytes | BinaryIO, str]:
        """Convert to the tuple shape accepted by ``httpx``'s ``files`` argument."""
        if self.content_type is None:
            return (self.filename, self.content)
        return (self.filename, self.content, self.content_type)


def identity_parser(value: Any) -> Any:
    """Default no-op parser for untyped escape-hatch requests."""
    return value


@dataclass(frozen=True, slots=True)
class RequestSpec(Generic[T]):
    """Pure, immutable description of a single API operation.

    Each endpoint builder returns a ``RequestSpec[T]`` once; sync, async, and
    raw resource wrappers execute the exact same descriptor through the shared
    HTTP pipeline.
    """

    method: str
    path: str
    parser: Callable[[Any], T]
    api_prefix: str = ""
    params: Mapping[str, Any] | None = None
    json_body: Any = UNSET
    files: Mapping[str, MultipartFile] | None = None
    headers: Mapping[str, str] | None = None
    timeout: float | httpx.Timeout | UnsetType = UNSET
    expected_statuses: frozenset[int] = field(default_factory=lambda: frozenset({200}))
    response_kind: ResponseKind = ResponseKind.JSON
