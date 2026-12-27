"""Sync and async tests for ``client.orders``."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID

import httpx
import pytest

from izimarket import AsyncIziMarketClient, IziMarketClient
from izimarket.models.orders import OrderCancel, OrderDeliver, OrderStatus

ORDER_ID = "01a13c13-f761-7231-92ec-6f80c06ee40b"
PRODUCT_ID = "0e330f41-c01d-47f0-b54f-d71e69c35111"
BUYER_ID = "0199e0a1-7c2b-7f10-8a11-3c4d5e6f7a8b"

ORDER_DATA = {
    "id": ORDER_ID,
    "status": "paid",
    "product_id": PRODUCT_ID,
    "quantity": 1,
    "amount": {"amount_minor": 5000, "currency": "RUB"},
    "commission": {"amount_minor": 500, "currency": "RUB"},
    "seller_amount": {"amount_minor": 4500, "currency": "RUB"},
    "refund": None,
    "created_at": None,
    "deliver_due_at": "2026-12-27T12:00:00+00:00",
    "delivered_at": None,
    "confirm_due_at": None,
    "closed_at": None,
    "payout_due_at": None,
    "paid_out_at": None,
    "updated_at": "2026-12-26T12:00:00+00:00",
    "product_title": "Key",
    "payout_held": False,
    "delivery_reveal": {"required": False, "revealed_at": None},
    "cost": None,
    "profit": None,
    "buyer": {
        "id": BUYER_ID,
        "username": "buyer_1",
        "inputs": {"region": "EU"},
        "parameters": [
            {
                "group_id": 7,
                "type": "radio",
                "title_ru": "Регион",
                "title_en": "Region",
                "options": [
                    {
                        "option_id": 12,
                        "label_ru": "Европа",
                        "label_en": "EU",
                        "price_delta_minor": 0,
                    }
                ],
                "value": None,
            }
        ],
    },
}


def _orders_handler(request: httpx.Request) -> httpx.Response:
    method = request.method
    path = request.url.path
    if method == "GET" and path == "/api/public/v1/orders":
        assert request.url.params["cursor"] == "c1"
        assert "updated_since" in request.url.params
        return httpx.Response(
            200,
            headers={"X-Log-Id": "1"},
            json={
                "status": True,
                "data": {
                    "items": [ORDER_DATA],
                    "has_next_page": True,
                    "next_cursor": "c2",
                },
            },
        )
    if method == "GET" and path == f"/api/public/v1/orders/{ORDER_ID}":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "2"},
            json={"status": True, "data": ORDER_DATA},
        )
    if method == "POST" and path == f"/api/public/v1/orders/{ORDER_ID}/deliver":
        assert json.loads(request.content.decode()) == {"content": "KEY-123"}
        return httpx.Response(
            200,
            headers={"X-Log-Id": "3"},
            json={"status": True, "data": {**ORDER_DATA, "status": "delivered"}},
        )
    if method == "POST" and path == f"/api/public/v1/orders/{ORDER_ID}/cancel":
        assert json.loads(request.content.decode()) == {"reason": "Out of stock"}
        return httpx.Response(
            200,
            headers={"X-Log-Id": "4"},
            json={"status": True, "data": {**ORDER_DATA, "status": "cancelled"}},
        )
    if method == "POST" and path == f"/api/public/v1/orders/{ORDER_ID}/refund":
        return httpx.Response(
            200,
            headers={
                "X-Log-Id": "5",
                "X-RateLimit-Limit": "300",
                "X-RateLimit-Remaining": "298",
                "X-RateLimit-Orders-Limit": "60",
                "X-RateLimit-Orders-Remaining": "58",
            },
            json={"status": True, "data": {**ORDER_DATA, "status": "refunded"}},
        )
    raise AssertionError(f"{method} {request.url}")


def test_sync_orders_lifecycle_and_orders_rate_limit_bucket() -> None:
    since = datetime(2026, 12, 26, 0, 0, tzinfo=UTC)
    with (
        httpx.Client(transport=httpx.MockTransport(_orders_handler)) as ext,
        IziMarketClient("izp_ord_secret", http_client=ext) as client,
    ):
        oid = UUID(ORDER_ID)
        page = client.orders.list(cursor="c1", updated_since=since)
        assert page.next_cursor == "c2"
        assert page.items[0].created_at is None
        assert page.items[0].status is OrderStatus.PAID
        assert page.items[0].buyer.parameters[0].group_id == 7
        page_raw = client.orders.raw.list(cursor="c1", updated_since=since)
        assert page_raw.data == page
        assert page_raw.metadata.log_id == 1

        fetched = client.orders.get(oid)
        assert fetched.id == oid
        fetched_raw = client.orders.raw.get(oid)
        assert fetched_raw.data == fetched
        assert fetched_raw.metadata.log_id == 2

        delivered = client.orders.deliver(oid, OrderDeliver(content="KEY-123"))
        assert delivered.id == oid
        delivered_raw = client.orders.raw.deliver(oid, OrderDeliver(content="KEY-123"))
        assert delivered_raw.data == delivered
        assert delivered_raw.metadata.log_id == 3

        cancelled = client.orders.cancel(oid, OrderCancel(reason="Out of stock"))
        assert cancelled.id == oid
        cancelled_raw = client.orders.raw.cancel(
            oid, OrderCancel(reason="Out of stock")
        )
        assert cancelled_raw.data == cancelled
        assert cancelled_raw.metadata.log_id == 4

        assert client.orders.refund(oid).status is OrderStatus.REFUNDED
        refunded = client.orders.raw.refund(oid)
        assert refunded.data.status is OrderStatus.REFUNDED
        assert refunded.metadata.log_id == 5
        assert refunded.metadata.rate_limit is not None
        assert refunded.metadata.rate_limit.orders is not None
        assert refunded.metadata.rate_limit.orders.remaining == 58


@pytest.mark.anyio
async def test_async_orders_lifecycle() -> None:
    since = datetime(2026, 12, 26, 0, 0, tzinfo=UTC)
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(_orders_handler)) as ext,
        AsyncIziMarketClient("izp_ord_secret", http_client=ext) as client,
    ):
        oid = UUID(ORDER_ID)
        page = await client.orders.list(cursor="c1", updated_since=since)
        assert page.next_cursor == "c2"
        page_raw = await client.orders.raw.list(cursor="c1", updated_since=since)
        assert page_raw.data == page
        assert page_raw.metadata.log_id == 1

        order = await client.orders.get(oid)
        assert order.amount.amount_minor == 5000
        order_raw = await client.orders.raw.get(oid)
        assert order_raw.data == order
        assert order_raw.metadata.log_id == 2

        delivered = await client.orders.deliver(oid, OrderDeliver(content="KEY-123"))
        assert delivered.id == oid
        delivered_raw = await client.orders.raw.deliver(
            oid, OrderDeliver(content="KEY-123")
        )
        assert delivered_raw.data == delivered
        assert delivered_raw.metadata.log_id == 3

        cancelled = await client.orders.cancel(oid, OrderCancel(reason="Out of stock"))
        assert cancelled.id == oid
        cancelled_raw = await client.orders.raw.cancel(
            oid, OrderCancel(reason="Out of stock")
        )
        assert cancelled_raw.data == cancelled
        assert cancelled_raw.metadata.log_id == 4

        refunded = await client.orders.refund(oid)
        assert refunded.status is OrderStatus.REFUNDED
        raw = await client.orders.raw.refund(oid)
        assert raw.data == refunded
        assert raw.metadata.log_id == 5
