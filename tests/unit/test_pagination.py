"""Sync and async unit tests for explicit pagination iterators."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from izimarket.pagination import (
    aiter_cursor_items,
    aiter_page_items,
    aiter_stateless_items,
    iter_cursor_items,
    iter_cursor_pages,
    iter_page_items,
    iter_pages,
    iter_stateless_items,
)


@dataclass(frozen=True)
class FakeCursorPage:
    items: list[str]
    has_next_page: bool
    next_cursor: str | None


@dataclass(frozen=True)
class FakeNumberedPage:
    items: list[int]
    has_next_page: bool
    current_page: int


@dataclass(frozen=True)
class FakeStatelessPage:
    items: list[str]
    has_next_page: bool


def test_sync_cursor_numbered_and_stateless_iterators() -> None:
    cursor_pages = {
        None: FakeCursorPage(["a", "b"], True, "c1"),
        "c1": FakeCursorPage(["c"], False, None),
    }
    assert list(iter_cursor_items(lambda c: cursor_pages[c])) == ["a", "b", "c"]

    # Repeated cursor terminates instead of looping forever.
    looping = FakeCursorPage(["x"], True, "same")
    assert len(list(iter_cursor_pages(lambda _: looping))) == 2

    numbered = {
        1: FakeNumberedPage([1, 2], True, 1),
        2: FakeNumberedPage([3], False, 2),
    }
    assert list(iter_page_items(lambda p: numbered[p])) == [1, 2, 3]
    assert len(list(iter_pages(lambda p: numbered[p], max_pages=1))) == 1

    # Server repeating current_page=1 for page=2 terminates instead of looping.
    stalled = FakeNumberedPage([9], True, 1)
    assert len(list(iter_pages(lambda _: stalled))) == 2

    stateless = {
        1: FakeStatelessPage(["s1"], True),
        2: FakeStatelessPage(["s2"], False),
    }
    assert list(iter_stateless_items(lambda p: stateless[p])) == ["s1", "s2"]


@pytest.mark.anyio
async def test_async_cursor_numbered_and_stateless_iterators() -> None:
    async def fetch_cursor(cursor: str | None) -> FakeCursorPage:
        if cursor is None:
            return FakeCursorPage(["a"], True, "c1")
        return FakeCursorPage(["b"], False, None)

    async def fetch_numbered(page: int) -> FakeNumberedPage:
        if page == 1:
            return FakeNumberedPage([10], True, 1)
        return FakeNumberedPage([20], False, 2)

    async def fetch_stateless(page: int) -> FakeStatelessPage:
        if page == 1:
            return FakeStatelessPage(["u1"], True)
        return FakeStatelessPage(["u2"], False)

    assert [x async for x in aiter_cursor_items(fetch_cursor)] == ["a", "b"]
    assert [x async for x in aiter_page_items(fetch_numbered)] == [10, 20]
    assert [x async for x in aiter_stateless_items(fetch_stateless)] == ["u1", "u2"]
