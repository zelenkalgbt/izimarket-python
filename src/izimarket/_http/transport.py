"""Sync and async transports executing shared :class:`RequestSpec` descriptors."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TypeVar

import httpx

from izimarket._http.pipeline import (
    build_request_kwargs,
    handle_response,
    map_transport_error,
)
from izimarket._http.protocols import ProtocolCodecs
from izimarket._http.request import RequestSpec, ResponseKind
from izimarket.types import ApiResponse, ConditionalResponse

T = TypeVar("T")


class SyncTransport:
    """Synchronous HTTP executor backed by ``httpx.Client``.

    Never mutates or closes a caller-supplied ``httpx.Client``.
    """

    def __init__(
        self,
        *,
        base_url: str,
        codecs: ProtocolCodecs,
        timeout: float | httpx.Timeout = 30.0,
        default_headers: Mapping[str, str] | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url
        self._codecs = codecs
        self._default_headers = dict(default_headers) if default_headers else None
        self._owns_client = http_client is None
        self._client = (
            httpx.Client(timeout=timeout) if http_client is None else http_client
        )

    def execute_raw(self, spec: RequestSpec[T]) -> ApiResponse[T]:
        """Execute ``spec`` and return data paired with explicit response metadata."""
        kwargs = build_request_kwargs(
            spec,
            base_url=self._base_url,
            codecs=self._codecs,
            default_headers=self._default_headers,
        )
        try:
            response = self._client.request(**kwargs)
        except httpx.HTTPError as exc:
            raise map_transport_error(exc) from exc
        return handle_response(spec, response, codecs=self._codecs)

    def execute(self, spec: RequestSpec[T]) -> T:
        """Execute ``spec`` and return only the parsed payload."""
        return self.execute_raw(spec).data

    def execute_conditional_raw(
        self, spec: RequestSpec[T]
    ) -> ApiResponse[ConditionalResponse[T]]:
        """Execute a conditional ``If-None-Match`` request with full metadata."""
        if spec.response_kind is not ResponseKind.CONDITIONAL:
            raise ValueError("execute_conditional requires ResponseKind.CONDITIONAL.")
        result = self.execute_raw(spec)
        return result  # type: ignore[return-value]

    def execute_conditional(self, spec: RequestSpec[T]) -> ConditionalResponse[T]:
        """Execute a conditional ``If-None-Match`` request."""
        return self.execute_conditional_raw(spec).data

    def close(self) -> None:
        """Close the underlying ``httpx.Client`` only if owned by this transport."""
        if self._owns_client:
            self._client.close()


class AsyncTransport:
    """Asynchronous HTTP executor backed by ``httpx.AsyncClient``.

    Never mutates or closes a caller-supplied ``httpx.AsyncClient``.
    """

    def __init__(
        self,
        *,
        base_url: str,
        codecs: ProtocolCodecs,
        timeout: float | httpx.Timeout = 30.0,
        default_headers: Mapping[str, str] | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = base_url
        self._codecs = codecs
        self._default_headers = dict(default_headers) if default_headers else None
        self._owns_client = http_client is None
        self._client = (
            httpx.AsyncClient(timeout=timeout) if http_client is None else http_client
        )

    async def execute_raw(self, spec: RequestSpec[T]) -> ApiResponse[T]:
        """Execute ``spec`` and return data paired with explicit response metadata."""
        kwargs = build_request_kwargs(
            spec,
            base_url=self._base_url,
            codecs=self._codecs,
            default_headers=self._default_headers,
        )
        try:
            response = await self._client.request(**kwargs)
        except httpx.HTTPError as exc:
            raise map_transport_error(exc) from exc
        return handle_response(spec, response, codecs=self._codecs)

    async def execute(self, spec: RequestSpec[T]) -> T:
        """Execute ``spec`` and return only the parsed payload."""
        return (await self.execute_raw(spec)).data

    async def execute_conditional_raw(
        self, spec: RequestSpec[T]
    ) -> ApiResponse[ConditionalResponse[T]]:
        """Execute a conditional ``If-None-Match`` request with full metadata."""
        if spec.response_kind is not ResponseKind.CONDITIONAL:
            raise ValueError("execute_conditional requires ResponseKind.CONDITIONAL.")
        result = await self.execute_raw(spec)
        return result  # type: ignore[return-value]

    async def execute_conditional(self, spec: RequestSpec[T]) -> ConditionalResponse[T]:
        """Execute a conditional ``If-None-Match`` request."""
        return (await self.execute_conditional_raw(spec)).data

    async def aclose(self) -> None:
        """Close the underlying ``httpx.AsyncClient`` only if owned here."""
        if self._owns_client:
            await self._client.aclose()
