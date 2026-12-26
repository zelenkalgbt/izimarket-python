"""Resource wrappers for the ``analytics`` OpenAPI tag."""

from __future__ import annotations

from datetime import date

from izimarket._endpoints.analytics import (
    build_get_analytics,
    build_get_analytics_metrics,
)
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket.models.analytics import Analytics, AnalyticsCatalog
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse


class RawAnalyticsResource(SyncResource):
    """Raw-metadata counterpart to :class:`AnalyticsResource`."""

    def get(
        self,
        *,
        from_date: date | None = None,
        to: date | None = None,
        metrics: str | None = None,
        sections: str | None = None,
    ) -> ApiResponse[Analytics]:
        """Fetch seller analytics report with response metadata."""
        return self._transport.execute_raw(
            build_get_analytics(
                from_date=from_date,
                to=to,
                metrics=metrics,
                sections=sections,
            )
        )

    def metrics(
        self,
        *,
        accept_language: str | None = None,
    ) -> ApiResponse[AnalyticsCatalog]:
        """Fetch analytics metrics catalog with response metadata."""
        return self._transport.execute_raw(
            build_get_analytics_metrics(accept_language=accept_language)
        )


class AnalyticsResource(SyncResource):
    """Synchronous operations under the ``analytics`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawAnalyticsResource(transport)

    def get(
        self,
        *,
        from_date: date | None = None,
        to: date | None = None,
        metrics: str | None = None,
        sections: str | None = None,
    ) -> Analytics:
        """Fetch the seller analytics report."""
        return self._transport.execute(
            build_get_analytics(
                from_date=from_date,
                to=to,
                metrics=metrics,
                sections=sections,
            )
        )

    def metrics(
        self,
        *,
        accept_language: str | None = None,
    ) -> AnalyticsCatalog:
        """Fetch the catalog of supported analytics metrics and sections."""
        return self._transport.execute(
            build_get_analytics_metrics(accept_language=accept_language)
        )


class AsyncRawAnalyticsResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncAnalyticsResource`."""

    async def get(
        self,
        *,
        from_date: date | None = None,
        to: date | None = None,
        metrics: str | None = None,
        sections: str | None = None,
    ) -> ApiResponse[Analytics]:
        """Fetch seller analytics report with response metadata."""
        return await self._transport.execute_raw(
            build_get_analytics(
                from_date=from_date,
                to=to,
                metrics=metrics,
                sections=sections,
            )
        )

    async def metrics(
        self,
        *,
        accept_language: str | None = None,
    ) -> ApiResponse[AnalyticsCatalog]:
        """Fetch analytics metrics catalog with response metadata."""
        return await self._transport.execute_raw(
            build_get_analytics_metrics(accept_language=accept_language)
        )


class AsyncAnalyticsResource(AsyncResource):
    """Asynchronous operations under the ``analytics`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawAnalyticsResource(transport)

    async def get(
        self,
        *,
        from_date: date | None = None,
        to: date | None = None,
        metrics: str | None = None,
        sections: str | None = None,
    ) -> Analytics:
        """Fetch the seller analytics report."""
        return await self._transport.execute(
            build_get_analytics(
                from_date=from_date,
                to=to,
                metrics=metrics,
                sections=sections,
            )
        )

    async def metrics(
        self,
        *,
        accept_language: str | None = None,
    ) -> AnalyticsCatalog:
        """Fetch the catalog of supported analytics metrics and sections."""
        return await self._transport.execute(
            build_get_analytics_metrics(accept_language=accept_language)
        )
