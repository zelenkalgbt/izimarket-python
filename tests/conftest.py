"""Shared offline test fixtures and fake codecs for Stage 1 HTTP pipeline tests."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest

from izimarket._http.protocols import ProtocolCodecs
from izimarket.errors import IziMarketAPIError
from izimarket.types import ResponseMetadata


class StubHeaderParser:
    """Minimal header parser extracting ``X-Log-Id`` and ``ETag`` for unit tests."""

    def parse(
        self,
        status_code: int,
        headers: Mapping[str, str],
    ) -> ResponseMetadata:
        raw_log_id = headers.get("x-log-id")
        raw_replayed = headers.get("idempotent-replayed")
        return ResponseMetadata(
            status_code=status_code,
            headers=dict(headers),
            log_id=int(raw_log_id) if raw_log_id is not None else None,
            idempotent_replayed=raw_replayed == "true",
            etag=headers.get("etag"),
            vary=headers.get("vary"),
        )


class StubEnvelopeCodec:
    """Minimal ``{"data": ..., "status": bool}`` codec for unit tests."""

    def is_refusal(self, payload: Any) -> bool:
        return isinstance(payload, dict) and payload.get("status") is False

    def unwrap(self, payload: Any, *, metadata: ResponseMetadata) -> Any:
        if (
            not isinstance(payload, dict)
            or payload.get("status") is not True
            or "data" not in payload
        ):
            from izimarket.errors import ResponseDecodeError

            raise ResponseDecodeError(
                "Invalid envelope.",
                status_code=metadata.status_code,
                metadata=metadata,
            )
        return payload["data"]


class StubErrorMapper:
    """Minimal error mapper for testing HTTP pipeline refusal handling."""

    def map_error(
        self,
        *,
        status_code: int,
        payload: Any,
        metadata: ResponseMetadata,
        raw_text: str | None = None,
    ) -> IziMarketAPIError:
        if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
            data = payload["data"]
            code = data.get("code")
            message = str(data.get("message", ""))
            details = {k: v for k, v in data.items() if k not in {"code", "message"}}
            return IziMarketAPIError(
                status_code=status_code,
                code=code if isinstance(code, str) else None,
                message=message,
                details=details,
                metadata=metadata,
                raw_data=payload,
            )
        return IziMarketAPIError(
            status_code=status_code,
            code=None,
            message=raw_text or f"HTTP {status_code}",
            metadata=metadata,
            raw_data=payload,
        )


class StubBearerAuth:
    """Minimal Bearer auth strategy for unit tests."""

    def __init__(self, token: str) -> None:
        self._token = token

    def apply(self, headers: dict[str, str]) -> None:
        headers["Authorization"] = f"Bearer {self._token}"


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests against asyncio (the only installed backend)."""
    return "asyncio"


@pytest.fixture
def stub_codecs() -> ProtocolCodecs:
    """Return a ProtocolCodecs bundle using a dummy seller token."""
    return ProtocolCodecs(
        header_parser=StubHeaderParser(),
        envelope_codec=StubEnvelopeCodec(),
        error_mapper=StubErrorMapper(),
        auth=StubBearerAuth("izp_test_token_123456"),
    )
