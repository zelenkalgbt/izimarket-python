"""API-agnostic HTTP execution layer shared across sync, async, and API versions."""

from izimarket._http.protocols import (
    AuthStrategy,
    EnvelopeCodec,
    ErrorMapper,
    HeaderParser,
    ProtocolCodecs,
)
from izimarket._http.request import MultipartFile, RequestSpec, ResponseKind
from izimarket._http.transport import AsyncTransport, SyncTransport

__all__ = [
    "AsyncTransport",
    "AuthStrategy",
    "EnvelopeCodec",
    "ErrorMapper",
    "HeaderParser",
    "MultipartFile",
    "ProtocolCodecs",
    "RequestSpec",
    "ResponseKind",
    "SyncTransport",
]
