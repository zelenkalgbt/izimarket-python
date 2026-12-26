"""Strategy protocols decoupling HTTP execution from API version conventions."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from izimarket.errors import IziMarketAPIError
from izimarket.types import ResponseMetadata


class AuthStrategy(Protocol):
    """Applies authentication headers to an outgoing mutable header map."""

    def apply(self, headers: dict[str, str]) -> None:
        """Mutate ``headers`` in place to attach request credentials."""
        ...


class HeaderParser(Protocol):
    """Extracts typed observability metadata from raw response headers."""

    def parse(
        self,
        status_code: int,
        headers: Mapping[str, str],
    ) -> ResponseMetadata:
        """Build a :class:`ResponseMetadata` instance for the HTTP response."""
        ...


class EnvelopeCodec(Protocol):
    """Unwraps success envelopes and detects application-level refusals."""

    def is_refusal(self, payload: Any) -> bool:
        """Return ``True`` when a decoded JSON body represents a refusal."""
        ...

    def unwrap(self, payload: Any, *, metadata: ResponseMetadata) -> Any:
        """Extract the inner data payload from a success envelope."""
        ...


class ErrorMapper(Protocol):
    """Maps HTTP error statuses or refusal payloads to typed SDK exceptions."""

    def map_error(
        self,
        *,
        status_code: int,
        payload: Any,
        metadata: ResponseMetadata,
        raw_text: str | None = None,
    ) -> IziMarketAPIError:
        """Construct an :class:`IziMarketAPIError` subclass for a refusal."""
        ...


@dataclass(frozen=True, slots=True)
class ProtocolCodecs:
    """Bundle of version-specific protocol strategies passed to transports."""

    header_parser: HeaderParser
    envelope_codec: EnvelopeCodec
    error_mapper: ErrorMapper
    auth: AuthStrategy | None = None
