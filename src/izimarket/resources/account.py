"""Resource wrappers for the ``account`` OpenAPI tag."""

from __future__ import annotations

from izimarket._endpoints.account import build_get_account, build_get_balance
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket.models.account import Account, Balance
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse


class RawAccountResource(SyncResource):
    """Raw-metadata counterpart to :class:`AccountResource`."""

    def get(self) -> ApiResponse[Account]:
        """Return the key owner's public seller profile with response metadata."""
        return self._transport.execute_raw(build_get_account())

    def balance(self) -> ApiResponse[Balance]:
        """Return the seller wallet balances with response metadata."""
        return self._transport.execute_raw(build_get_balance())


class AccountResource(SyncResource):
    """Synchronous operations under the ``account`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawAccountResource(transport)

    def get(self) -> Account:
        """Return the key owner's public seller profile."""
        return self._transport.execute(build_get_account())

    def balance(self) -> Balance:
        """Return the seller wallet balances."""
        return self._transport.execute(build_get_balance())


class AsyncRawAccountResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncAccountResource`."""

    async def get(self) -> ApiResponse[Account]:
        """Return the key owner's public seller profile with response metadata."""
        return await self._transport.execute_raw(build_get_account())

    async def balance(self) -> ApiResponse[Balance]:
        """Return the seller wallet balances with response metadata."""
        return await self._transport.execute_raw(build_get_balance())


class AsyncAccountResource(AsyncResource):
    """Asynchronous operations under the ``account`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawAccountResource(transport)

    async def get(self) -> Account:
        """Return the key owner's public seller profile."""
        return await self._transport.execute(build_get_account())

    async def balance(self) -> Balance:
        """Return the seller wallet balances."""
        return await self._transport.execute(build_get_balance())
