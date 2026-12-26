"""Wire protocol conventions for the IziMarket Seller Public API."""

from izimarket._http.protocols import ProtocolCodecs
from izimarket._protocol.auth import BearerApiKeyAuth
from izimarket._protocol.constants import (
    API_PREFIX,
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT,
)
from izimarket._protocol.envelope import EnvelopeCodec
from izimarket._protocol.errors import (
    CODE_REGISTRY,
    STATUS_REGISTRY,
    ErrorMapper,
)
from izimarket._protocol.headers import HeaderParser


def make_codecs(api_key: str) -> ProtocolCodecs:
    """Create the default :class:`ProtocolCodecs` bundle for the Public API."""
    return ProtocolCodecs(
        header_parser=HeaderParser(),
        envelope_codec=EnvelopeCodec(),
        error_mapper=ErrorMapper(),
        auth=BearerApiKeyAuth(api_key),
    )


__all__ = [
    "API_PREFIX",
    "CODE_REGISTRY",
    "DEFAULT_BASE_URL",
    "DEFAULT_TIMEOUT",
    "STATUS_REGISTRY",
    "BearerApiKeyAuth",
    "EnvelopeCodec",
    "ErrorMapper",
    "HeaderParser",
    "make_codecs",
]
