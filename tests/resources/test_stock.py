"""Sync and async tests for ``client.stock``."""

from __future__ import annotations

import json
from uuid import UUID

import httpx
import pytest

from izimarket import AsyncIziMarketClient, IziMarketClient
from izimarket.models.stock import (
    StockAdd,
    StockRejectReason,
    StockSelection,
    StockUnitStatus,
)

PRODUCT_ID = "0e330f41-c01d-47f0-b54f-d71e69c35111"
STOCK_PAGE = {
    "status": True,
    "data": {
        "items": [
            {
                "id": 3,
                "status": "available",
                "content": "login:pass",
                "fields": {"login": "u", "password": "p"},
                "order_id": None,
                "created_at": "2026-12-20T10:00:00+00:00",
                "sold_at": None,
            }
        ],
        "has_next_page": False,
        "available": 1,
        "sold": 0,
        "matched": None,
    },
}


def test_sync_stock_operations() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            assert request.url.params["page"] == "2"
            assert request.url.params["per_page"] == "50"
            return httpx.Response(200, json=STOCK_PAGE)
        if request.method == "POST" and request.url.path.endswith("/stock"):
            assert request.headers["idempotency-key"] == "idem-stock-1"
            body = json.loads(request.content.decode())
            assert body == {"items": ["a:b", {"login": "x"}], "on_invalid": "skip"}
            return httpx.Response(
                201,
                json={
                    "status": True,
                    "data": {
                        "added": 1,
                        "available": 2,
                        "rejected": [
                            {"line": 2, "reason": "duplicate", "product_id": PRODUCT_ID}
                        ],
                    },
                },
            )
        if request.method == "POST" and request.url.path.endswith("/bulk-delete"):
            return httpx.Response(
                200,
                json={
                    "status": True,
                    "data": {"deleted": 1, "skipped": 0, "available": 1},
                },
            )
        if request.method == "DELETE" and request.url.path.endswith("/stock/3"):
            return httpx.Response(204)
        raise AssertionError(f"{request.method} {request.url}")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as ext,
        IziMarketClient("izp_stock_secret", http_client=ext) as client,
    ):
        pid = UUID(PRODUCT_ID)
        page = client.stock.list(pid, page=2, per_page=50)
        assert not hasattr(page, "current_page")
        assert page.items[0].status is StockUnitStatus.AVAILABLE

        added = client.stock.add(
            pid,
            StockAdd(items=["a:b", {"login": "x"}], on_invalid="skip"),
            idempotency_key="idem-stock-1",
        )
        assert added.added == 1
        assert added.rejected[0].reason is StockRejectReason.DUPLICATE

        deleted = client.stock.bulk_delete(pid, StockSelection(ids=[3]))
        assert deleted.deleted == 1

        deleted_raw = client.stock.raw.delete_item(pid, 3)
        assert deleted_raw.metadata.status_code == 204
        assert deleted_raw.data is None
        client.stock.delete_item(pid, 3)


@pytest.mark.anyio
async def test_async_stock_operations() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(200, json=STOCK_PAGE)

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as ext,
        AsyncIziMarketClient("izp_stock_secret", http_client=ext) as client,
    ):
        pid = UUID(PRODUCT_ID)
        raw = await client.stock.raw.list(pid)
        assert raw.data.available == 1
        await client.stock.delete_item(pid, 3)
        raw_del = await client.stock.raw.delete_item(pid, 3)
        assert raw_del.metadata.status_code == 204
        assert raw_del.data is None
