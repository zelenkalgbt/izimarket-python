"""Synchronous and asynchronous clients for the IziMarket Seller Public API."""

from __future__ import annotations

from collections.abc import Mapping
from types import TracebackType
from typing import Any, Self

import httpx

from izimarket._http.request import (
    MultipartFile,
    RequestSpec,
    ResponseKind,
    identity_parser,
)
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket._protocol import DEFAULT_BASE_URL, DEFAULT_TIMEOUT, make_codecs
from izimarket._secrets import REDACTED
from izimarket.resources.account import AccountResource, AsyncAccountResource
from izimarket.resources.analytics import (
    AnalyticsResource,
    AsyncAnalyticsResource,
)
from izimarket.resources.catalog import AsyncCatalogResource, CatalogResource
from izimarket.resources.chats import AsyncChatsResource, ChatsResource
from izimarket.resources.key import AsyncKeyResource, KeyResource
from izimarket.resources.media import AsyncMediaResource, MediaResource
from izimarket.resources.orders import AsyncOrdersResource, OrdersResource
from izimarket.resources.products import AsyncProductsResource, ProductsResource
from izimarket.resources.stock import AsyncStockResource, StockResource
from izimarket.resources.webhooks import AsyncWebhooksResource, WebhooksResource
from izimarket.types import UNSET, ApiResponse, UnsetType


def _default_headers(accept_language: str | None) -> dict[str, str] | None:
    if accept_language is None:
        return None
    return {"Accept-Language": accept_language}


class IziMarketClient:
    """Synchronous client for the IziMarket Seller Public API.

    Args:
        api_key: Seller API key (``izp_…``). Never exposed in ``repr()`` or logs.
        base_url: API host base URL (defaults to ``https://api.izi.market``).
        timeout: Explicit request timeout in seconds or ``httpx.Timeout``.
        accept_language: Optional ``Accept-Language`` header (never injected unless
            explicitly configured).
        http_client: Optional caller-owned ``httpx.Client``. Never mutated or closed
            by this SDK.
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float | httpx.Timeout = DEFAULT_TIMEOUT,
        accept_language: str | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url
        self._transport = SyncTransport(
            base_url=base_url,
            codecs=make_codecs(api_key),
            timeout=timeout,
            default_headers=_default_headers(accept_language),
            http_client=http_client,
        )
        self.key = KeyResource(self._transport)
        self.account = AccountResource(self._transport)
        self.catalog = CatalogResource(self._transport)
        self.products = ProductsResource(self._transport)
        self.media = MediaResource(self._transport)
        self.stock = StockResource(self._transport)
        self.orders = OrdersResource(self._transport)
        self.chats = ChatsResource(self._transport)
        self.analytics = AnalyticsResource(self._transport)
        self.webhooks = WebhooksResource(self._transport)

    def request_raw(
        self,
        method: str,
        path: str,
        *,
        api_prefix: str = "",
        params: Mapping[str, Any] | None = None,
        json: Any = UNSET,
        files: Mapping[str, MultipartFile] | None = None,
        headers: Mapping[str, str] | None = None,
        request_timeout: float | httpx.Timeout | UnsetType = UNSET,
        expected_statuses: frozenset[int] = frozenset({200}),
        response_kind: ResponseKind = ResponseKind.JSON,
    ) -> ApiResponse[Any]:
        """Execute an explicit escape-hatch request returning :class:`ApiResponse`."""
        spec: RequestSpec[Any] = RequestSpec(
            method=method,
            path=path,
            api_prefix=api_prefix,
            params=params,
            json_body=json,
            files=files,
            headers=headers,
            timeout=request_timeout,
            expected_statuses=expected_statuses,
            response_kind=response_kind,
            parser=identity_parser,
        )
        return self._transport.execute_raw(spec)

    def request(
        self,
        method: str,
        path: str,
        *,
        api_prefix: str = "",
        params: Mapping[str, Any] | None = None,
        json: Any = UNSET,
        files: Mapping[str, MultipartFile] | None = None,
        headers: Mapping[str, str] | None = None,
        request_timeout: float | httpx.Timeout | UnsetType = UNSET,
        expected_statuses: frozenset[int] = frozenset({200}),
        response_kind: ResponseKind = ResponseKind.JSON,
    ) -> Any:
        """Execute an explicit escape-hatch request returning unwrapped data."""
        return self.request_raw(
            method,
            path,
            api_prefix=api_prefix,
            params=params,
            json=json,
            files=files,
            headers=headers,
            request_timeout=request_timeout,
            expected_statuses=expected_statuses,
            response_kind=response_kind,
        ).data

    def close(self) -> None:
        """Close the owned ``httpx.Client`` (no-op for caller-owned clients)."""
        self._transport.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(base_url={self._base_url!r}, api_key={REDACTED!r})"
        )


class AsyncIziMarketClient:
    """Asynchronous client for the IziMarket Seller Public API.

    Args:
        api_key: Seller API key (``izp_…``). Never exposed in ``repr()`` or logs.
        base_url: API host base URL (defaults to ``https://api.izi.market``).
        timeout: Explicit request timeout in seconds or ``httpx.Timeout``.
        accept_language: Optional ``Accept-Language`` header (never injected unless
            explicitly configured).
        http_client: Optional caller-owned ``httpx.AsyncClient``. Never mutated or
            closed by this SDK.
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float | httpx.Timeout = DEFAULT_TIMEOUT,
        accept_language: str | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = base_url
        self._transport = AsyncTransport(
            base_url=base_url,
            codecs=make_codecs(api_key),
            timeout=timeout,
            default_headers=_default_headers(accept_language),
            http_client=http_client,
        )
        self.key = AsyncKeyResource(self._transport)
        self.account = AsyncAccountResource(self._transport)
        self.catalog = AsyncCatalogResource(self._transport)
        self.products = AsyncProductsResource(self._transport)
        self.media = AsyncMediaResource(self._transport)
        self.stock = AsyncStockResource(self._transport)
        self.orders = AsyncOrdersResource(self._transport)
        self.chats = AsyncChatsResource(self._transport)
        self.analytics = AsyncAnalyticsResource(self._transport)
        self.webhooks = AsyncWebhooksResource(self._transport)

    async def request_raw(
        self,
        method: str,
        path: str,
        *,
        api_prefix: str = "",
        params: Mapping[str, Any] | None = None,
        json: Any = UNSET,
        files: Mapping[str, MultipartFile] | None = None,
        headers: Mapping[str, str] | None = None,
        request_timeout: float | httpx.Timeout | UnsetType = UNSET,
        expected_statuses: frozenset[int] = frozenset({200}),
        response_kind: ResponseKind = ResponseKind.JSON,
    ) -> ApiResponse[Any]:
        """Execute an explicit escape-hatch request returning :class:`ApiResponse`."""
        spec: RequestSpec[Any] = RequestSpec(
            method=method,
            path=path,
            api_prefix=api_prefix,
            params=params,
            json_body=json,
            files=files,
            headers=headers,
            timeout=request_timeout,
            expected_statuses=expected_statuses,
            response_kind=response_kind,
            parser=identity_parser,
        )
        return await self._transport.execute_raw(spec)

    async def request(
        self,
        method: str,
        path: str,
        *,
        api_prefix: str = "",
        params: Mapping[str, Any] | None = None,
        json: Any = UNSET,
        files: Mapping[str, MultipartFile] | None = None,
        headers: Mapping[str, str] | None = None,
        request_timeout: float | httpx.Timeout | UnsetType = UNSET,
        expected_statuses: frozenset[int] = frozenset({200}),
        response_kind: ResponseKind = ResponseKind.JSON,
    ) -> Any:
        """Execute an explicit escape-hatch request returning unwrapped data."""
        return (
            await self.request_raw(
                method,
                path,
                api_prefix=api_prefix,
                params=params,
                json=json,
                files=files,
                headers=headers,
                request_timeout=request_timeout,
                expected_statuses=expected_statuses,
                response_kind=response_kind,
            )
        ).data

    async def aclose(self) -> None:
        """Close the owned ``httpx.AsyncClient`` (no-op for caller-owned clients)."""
        await self._transport.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(base_url={self._base_url!r}, api_key={REDACTED!r})"
        )
