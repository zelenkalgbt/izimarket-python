"""Explicit, opt-in pagination iterators for all three API pagination shapes.

These helpers never run implicitly inside client methods: callers invoke them
explicitly and pass a single-page fetch callable.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Sequence
from typing import Protocol, TypeVar

ItemT = TypeVar("ItemT")
ItemT_co = TypeVar("ItemT_co", covariant=True)
CursorPageT = TypeVar("CursorPageT", bound="CursorPageProtocol[object]")
NumberedPageT = TypeVar("NumberedPageT", bound="NumberedPageProtocol[object]")
StatelessPageT = TypeVar("StatelessPageT", bound="StatelessPageProtocol[object]")


class CursorPageProtocol(Protocol[ItemT_co]):
    """Structural contract for ``OrderPage``, ``ChatPage``, and ``ChatMessagePage``."""

    @property
    def items(self) -> Sequence[ItemT_co]: ...

    @property
    def has_next_page(self) -> bool: ...

    @property
    def next_cursor(self) -> str | None: ...


class NumberedPageProtocol(Protocol[ItemT_co]):
    """Structural contract for ``ProductPage`` and ``WebhookDeliveryPage``."""

    @property
    def items(self) -> Sequence[ItemT_co]: ...

    @property
    def has_next_page(self) -> bool: ...

    @property
    def current_page(self) -> int: ...


class StatelessPageProtocol(Protocol[ItemT_co]):
    """Structural contract for ``StockPage`` (omits ``current_page``)."""

    @property
    def items(self) -> Sequence[ItemT_co]: ...

    @property
    def has_next_page(self) -> bool: ...


def _validate_max_pages(max_pages: int | None) -> None:
    if max_pages is not None and max_pages < 0:
        raise ValueError("max_pages must be non-negative or None.")


def iter_cursor_pages(
    fetch_page: Callable[[str | None], CursorPageT],
    *,
    start_cursor: str | None = None,
    max_pages: int | None = None,
) -> Iterator[CursorPageT]:
    """Yield pages from a cursor-paginated endpoint synchronously.

    Stops when ``has_next_page`` is ``False``, ``next_cursor`` is ``None``,
    a cursor repeats (guarding against stalled pagination), or ``max_pages``
    is reached.
    """
    _validate_max_pages(max_pages)
    cursor = start_cursor
    seen: set[str] = set()
    if cursor is not None:
        seen.add(cursor)
    count = 0

    while max_pages is None or count < max_pages:
        page = fetch_page(cursor)
        yield page
        count += 1
        if not page.has_next_page or page.next_cursor is None:
            return
        if page.next_cursor in seen:
            return
        seen.add(page.next_cursor)
        cursor = page.next_cursor


async def aiter_cursor_pages(
    fetch_page: Callable[[str | None], Awaitable[CursorPageT]],
    *,
    start_cursor: str | None = None,
    max_pages: int | None = None,
) -> AsyncIterator[CursorPageT]:
    """Yield pages from a cursor-paginated endpoint asynchronously."""
    _validate_max_pages(max_pages)
    cursor = start_cursor
    seen: set[str] = set()
    if cursor is not None:
        seen.add(cursor)
    count = 0

    while max_pages is None or count < max_pages:
        page = await fetch_page(cursor)
        yield page
        count += 1
        if not page.has_next_page or page.next_cursor is None:
            return
        if page.next_cursor in seen:
            return
        seen.add(page.next_cursor)
        cursor = page.next_cursor


def iter_cursor_items(
    fetch_page: Callable[[str | None], CursorPageProtocol[ItemT]],
    *,
    start_cursor: str | None = None,
    max_pages: int | None = None,
) -> Iterator[ItemT]:
    """Yield flattened items from a cursor-paginated endpoint synchronously."""
    for page in iter_cursor_pages(
        fetch_page,
        start_cursor=start_cursor,
        max_pages=max_pages,
    ):
        yield from page.items


async def aiter_cursor_items(
    fetch_page: Callable[[str | None], Awaitable[CursorPageProtocol[ItemT]]],
    *,
    start_cursor: str | None = None,
    max_pages: int | None = None,
) -> AsyncIterator[ItemT]:
    """Yield flattened items from a cursor-paginated endpoint asynchronously."""
    async for page in aiter_cursor_pages(
        fetch_page,
        start_cursor=start_cursor,
        max_pages=max_pages,
    ):
        for item in page.items:
            yield item


def iter_pages(
    fetch_page: Callable[[int], NumberedPageT],
    *,
    start_page: int = 1,
    max_pages: int | None = None,
) -> Iterator[NumberedPageT]:
    """Yield pages from a numbered-page endpoint exposing ``current_page``."""
    _validate_max_pages(max_pages)
    page_num = start_page
    count = 0

    while max_pages is None or count < max_pages:
        page = fetch_page(page_num)
        yield page
        count += 1
        if not page.has_next_page:
            return
        next_page = page.current_page + 1
        if next_page <= page_num:
            return
        page_num = next_page


async def aiter_pages(
    fetch_page: Callable[[int], Awaitable[NumberedPageT]],
    *,
    start_page: int = 1,
    max_pages: int | None = None,
) -> AsyncIterator[NumberedPageT]:
    """Yield pages asynchronously from a numbered-page endpoint."""
    _validate_max_pages(max_pages)
    page_num = start_page
    count = 0

    while max_pages is None or count < max_pages:
        page = await fetch_page(page_num)
        yield page
        count += 1
        if not page.has_next_page:
            return
        next_page = page.current_page + 1
        if next_page <= page_num:
            return
        page_num = next_page


def iter_page_items(
    fetch_page: Callable[[int], NumberedPageProtocol[ItemT]],
    *,
    start_page: int = 1,
    max_pages: int | None = None,
) -> Iterator[ItemT]:
    """Yield flattened items from a numbered-page endpoint synchronously."""
    for page in iter_pages(fetch_page, start_page=start_page, max_pages=max_pages):
        yield from page.items


async def aiter_page_items(
    fetch_page: Callable[[int], Awaitable[NumberedPageProtocol[ItemT]]],
    *,
    start_page: int = 1,
    max_pages: int | None = None,
) -> AsyncIterator[ItemT]:
    """Yield flattened items from a numbered-page endpoint asynchronously."""
    async for page in aiter_pages(
        fetch_page, start_page=start_page, max_pages=max_pages
    ):
        for item in page.items:
            yield item


def iter_stateless_pages(
    fetch_page: Callable[[int], StatelessPageT],
    *,
    start_page: int = 1,
    max_pages: int | None = None,
) -> Iterator[StatelessPageT]:
    """Yield pages from endpoints like ``StockPage`` that omit ``current_page``."""
    _validate_max_pages(max_pages)
    page_num = start_page
    count = 0

    while max_pages is None or count < max_pages:
        page = fetch_page(page_num)
        yield page
        count += 1
        if not page.has_next_page:
            return
        page_num += 1


async def aiter_stateless_pages(
    fetch_page: Callable[[int], Awaitable[StatelessPageT]],
    *,
    start_page: int = 1,
    max_pages: int | None = None,
) -> AsyncIterator[StatelessPageT]:
    """Yield pages asynchronously from endpoints omitting ``current_page``."""
    _validate_max_pages(max_pages)
    page_num = start_page
    count = 0

    while max_pages is None or count < max_pages:
        page = await fetch_page(page_num)
        yield page
        count += 1
        if not page.has_next_page:
            return
        page_num += 1


def iter_stateless_items(
    fetch_page: Callable[[int], StatelessPageProtocol[ItemT]],
    *,
    start_page: int = 1,
    max_pages: int | None = None,
) -> Iterator[ItemT]:
    """Yield flattened items from a stateless-page endpoint synchronously."""
    for page in iter_stateless_pages(
        fetch_page,
        start_page=start_page,
        max_pages=max_pages,
    ):
        yield from page.items


async def aiter_stateless_items(
    fetch_page: Callable[[int], Awaitable[StatelessPageProtocol[ItemT]]],
    *,
    start_page: int = 1,
    max_pages: int | None = None,
) -> AsyncIterator[ItemT]:
    """Yield flattened items from a stateless-page endpoint asynchronously."""
    async for page in aiter_stateless_pages(
        fetch_page,
        start_page=start_page,
        max_pages=max_pages,
    ):
        for item in page.items:
            yield item


__all__ = [
    "CursorPageProtocol",
    "NumberedPageProtocol",
    "StatelessPageProtocol",
    "aiter_cursor_items",
    "aiter_cursor_pages",
    "aiter_page_items",
    "aiter_pages",
    "aiter_stateless_items",
    "aiter_stateless_pages",
    "iter_cursor_items",
    "iter_cursor_pages",
    "iter_page_items",
    "iter_pages",
    "iter_stateless_items",
    "iter_stateless_pages",
]
