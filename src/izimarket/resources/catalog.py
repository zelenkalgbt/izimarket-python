"""Resource wrappers for the ``catalog`` OpenAPI tag."""

from __future__ import annotations

from izimarket._endpoints.catalog import (
    build_get_catalog_tree,
    build_get_subcategory_schema,
)
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket.models.catalog import CatalogTree, SubcategorySchema
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse, ConditionalResponse


class RawCatalogResource(SyncResource):
    """Raw-metadata counterpart to :class:`CatalogResource`."""

    def tree(
        self,
        *,
        accept_language: str | None = None,
    ) -> ApiResponse[CatalogTree]:
        """Return the catalog tree with response metadata."""
        return self._transport.execute_raw(
            build_get_catalog_tree(accept_language=accept_language)
        )

    def subcategory_schema(
        self,
        subcategory: int,
        *,
        if_none_match: str | None = None,
        accept_language: str | None = None,
    ) -> ApiResponse[ConditionalResponse[SubcategorySchema]]:
        """Fetch a subcategory schema preserving ``304``, ``ETag``, and ``Vary``."""
        return self._transport.execute_conditional_raw(
            build_get_subcategory_schema(
                subcategory,
                if_none_match=if_none_match,
                accept_language=accept_language,
            )
        )


class CatalogResource(SyncResource):
    """Synchronous operations under the ``catalog`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawCatalogResource(transport)

    def tree(
        self,
        *,
        accept_language: str | None = None,
    ) -> CatalogTree:
        """Return the catalog tree."""
        return self._transport.execute(
            build_get_catalog_tree(accept_language=accept_language)
        )

    def subcategory_schema(
        self,
        subcategory: int,
        *,
        if_none_match: str | None = None,
        accept_language: str | None = None,
    ) -> ConditionalResponse[SubcategorySchema]:
        """Fetch a subcategory schema preserving ``304 Not Modified`` and ``ETag``."""
        return self._transport.execute_conditional(
            build_get_subcategory_schema(
                subcategory,
                if_none_match=if_none_match,
                accept_language=accept_language,
            )
        )


class AsyncRawCatalogResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncCatalogResource`."""

    async def tree(
        self,
        *,
        accept_language: str | None = None,
    ) -> ApiResponse[CatalogTree]:
        """Return the catalog tree with response metadata."""
        return await self._transport.execute_raw(
            build_get_catalog_tree(accept_language=accept_language)
        )

    async def subcategory_schema(
        self,
        subcategory: int,
        *,
        if_none_match: str | None = None,
        accept_language: str | None = None,
    ) -> ApiResponse[ConditionalResponse[SubcategorySchema]]:
        """Fetch a subcategory schema preserving ``304``, ``ETag``, and ``Vary``."""
        return await self._transport.execute_conditional_raw(
            build_get_subcategory_schema(
                subcategory,
                if_none_match=if_none_match,
                accept_language=accept_language,
            )
        )


class AsyncCatalogResource(AsyncResource):
    """Asynchronous operations under the ``catalog`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawCatalogResource(transport)

    async def tree(
        self,
        *,
        accept_language: str | None = None,
    ) -> CatalogTree:
        """Return the catalog tree."""
        return await self._transport.execute(
            build_get_catalog_tree(accept_language=accept_language)
        )

    async def subcategory_schema(
        self,
        subcategory: int,
        *,
        if_none_match: str | None = None,
        accept_language: str | None = None,
    ) -> ConditionalResponse[SubcategorySchema]:
        """Fetch a subcategory schema preserving ``304 Not Modified`` and ``ETag``."""
        return await self._transport.execute_conditional(
            build_get_subcategory_schema(
                subcategory,
                if_none_match=if_none_match,
                accept_language=accept_language,
            )
        )
