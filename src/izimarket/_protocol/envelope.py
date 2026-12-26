"""Envelope codec for IziMarket ``{"data": ..., "status": bool}`` bodies."""

from __future__ import annotations

from typing import Any

from izimarket.errors import ResponseDecodeError
from izimarket.types import ResponseMetadata


class EnvelopeCodec:
    """Unwrap success envelopes and detect application-level refusals."""

    def is_refusal(self, payload: Any) -> bool:
        """Return ``True`` when ``payload`` is an object with ``status: false``."""
        return isinstance(payload, dict) and payload.get("status") is False

    def unwrap(self, payload: Any, *, metadata: ResponseMetadata) -> Any:
        """Extract ``payload["data"]`` when ``status`` is strictly ``True``."""
        if not isinstance(payload, dict):
            raise ResponseDecodeError(
                "Expected a JSON object envelope.",
                status_code=metadata.status_code,
                metadata=metadata,
            )
        if payload.get("status") is not True or "data" not in payload:
            raise ResponseDecodeError(
                "Expected envelope with boolean status=true and a data field.",
                status_code=metadata.status_code,
                metadata=metadata,
            )
        return payload["data"]
