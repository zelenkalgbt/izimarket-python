"""Resource wrappers for the ``key`` OpenAPI tag."""

from __future__ import annotations

from izimarket._endpoints.key import build_get_me
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket.models.key import KeyOwner
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse


class RawKeyResource(SyncResource):
    """Raw-metadata counterpart to :class:`KeyResource`."""

    def me(self) -> ApiResponse[KeyOwner]:
        """Return metadata for the active API key and its owner with headers."""
        return self._transport.execute_raw(build_get_me())


class KeyResource(SyncResource):
    """Synchronous operations under the ``key`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawKeyResource(transport)

    def me(self) -> KeyOwner:
        """Return metadata for the active API key and its owner."""
        return self._transport.execute(build_get_me())


class AsyncRawKeyResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncKeyResource`."""

    async def me(self) -> ApiResponse[KeyOwner]:
        """Return metadata for the active API key and its owner with headers."""
        return await self._transport.execute_raw(build_get_me())


class AsyncKeyResource(AsyncResource):
    """Asynchronous operations under the ``key`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawKeyResource(transport)

    async def me(self) -> KeyOwner:
        """Return metadata for the active API key and its owner."""
        return await self._transport.execute(build_get_me())
