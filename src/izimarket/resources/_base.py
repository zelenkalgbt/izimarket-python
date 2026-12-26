"""Base classes for tag-aligned sync, async, and raw resource namespaces."""

from __future__ import annotations

from izimarket._http.transport import AsyncTransport, SyncTransport


class SyncResource:
    """Base class for synchronous resource namespaces."""

    __slots__ = ("_transport",)

    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport


class AsyncResource:
    """Base class for asynchronous resource namespaces."""

    __slots__ = ("_transport",)

    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport
