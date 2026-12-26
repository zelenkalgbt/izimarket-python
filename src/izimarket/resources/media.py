"""Resource wrappers for the ``media`` OpenAPI tag."""

from __future__ import annotations

from uuid import UUID

from izimarket._endpoints.media import build_get_image, build_upload_image
from izimarket._http.request import MultipartFile
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket.models.common import ImageUpload
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse


class RawMediaResource(SyncResource):
    """Raw-metadata counterpart to :class:`MediaResource`."""

    def upload(
        self,
        file: MultipartFile,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ImageUpload]:
        """Upload a product image with response metadata."""
        return self._transport.execute_raw(
            build_upload_image(file, idempotency_key=idempotency_key)
        )

    def get(self, upload: UUID) -> ApiResponse[ImageUpload]:
        """Fetch uploaded image status and metadata with headers."""
        return self._transport.execute_raw(build_get_image(upload))


class MediaResource(SyncResource):
    """Synchronous operations under the ``media`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawMediaResource(transport)

    def upload(
        self,
        file: MultipartFile,
        *,
        idempotency_key: str | None = None,
    ) -> ImageUpload:
        """Upload a product image (``multipart/form-data`` field ``file``)."""
        return self._transport.execute(
            build_upload_image(file, idempotency_key=idempotency_key)
        )

    def get(self, upload: UUID) -> ImageUpload:
        """Fetch uploaded image status and metadata."""
        return self._transport.execute(build_get_image(upload))


class AsyncRawMediaResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncMediaResource`."""

    async def upload(
        self,
        file: MultipartFile,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ImageUpload]:
        """Upload a product image with response metadata."""
        return await self._transport.execute_raw(
            build_upload_image(file, idempotency_key=idempotency_key)
        )

    async def get(self, upload: UUID) -> ApiResponse[ImageUpload]:
        """Fetch uploaded image status and metadata with headers."""
        return await self._transport.execute_raw(build_get_image(upload))


class AsyncMediaResource(AsyncResource):
    """Asynchronous operations under the ``media`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawMediaResource(transport)

    async def upload(
        self,
        file: MultipartFile,
        *,
        idempotency_key: str | None = None,
    ) -> ImageUpload:
        """Upload a product image (``multipart/form-data`` field ``file``)."""
        return await self._transport.execute(
            build_upload_image(file, idempotency_key=idempotency_key)
        )

    async def get(self, upload: UUID) -> ImageUpload:
        """Fetch uploaded image status and metadata."""
        return await self._transport.execute(build_get_image(upload))
