"""Sync and async tests for ``client.webhooks`` management endpoints."""

from __future__ import annotations

import json
from uuid import UUID

import httpx
import pytest

from izimarket import AsyncIziMarketClient, IziMarketClient
from izimarket.models.webhooks import (
    PingFailure,
    WebhookDeliveryStatus,
    WebhookEndpointPut,
    WebhookEventType,
)

DELIVERY_ID = "01a13c13-f7cc-735e-b02d-8192d8970e70"
EVENT_ID = "0199e0a1-7c2b-7f10-8a11-3c4d5e6f7a8b"

ENDPOINT_DATA = {
    "url": "https://example.com/hook",
    "events": ["order.created", "future.event"],
    "enabled": True,
    "disabled_reason": None,
    "failing_since": None,
    "created_at": "2026-12-01T00:00:00+00:00",
    "updated_at": "2026-12-01T00:00:00+00:00",
}

DELIVERY_DATA = {
    "id": DELIVERY_ID,
    "event_id": EVENT_ID,
    "type": "order.created",
    "status": "pending",
    "attempts": 0,
    "url": "https://example.com/hook",
    "occurred_at": "2026-12-26T10:00:00+00:00",
    "created_at": "2026-12-26T10:00:00+00:00",
    "last_attempt_at": None,
    "next_attempt_at": None,
    "delivered_at": None,
    "last_attempt": None,
}


def _webhooks_handler(request: httpx.Request) -> httpx.Response:
    method = request.method
    path = request.url.path
    if path == "/api/public/v1/webhook":
        if method == "DELETE":
            return httpx.Response(204, headers={"X-Log-Id": "7"})
        if method == "PUT":
            body = json.loads(request.content.decode())
            assert body["events"] == ["order.created", "future.event"]
            return httpx.Response(
                200,
                headers={"X-Log-Id": "1"},
                json={"status": True, "data": ENDPOINT_DATA},
            )
        if method == "GET":
            return httpx.Response(
                200,
                headers={"X-Log-Id": "2"},
                json={"status": True, "data": ENDPOINT_DATA},
            )
    if method == "POST" and path == "/api/public/v1/webhook/ping":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "3"},
            json={
                "status": True,
                "data": {
                    "event_id": EVENT_ID,
                    "delivered": False,
                    "response_status": None,
                    "duration_ms": 50,
                    "failure": "timeout",
                    "response_body": None,
                },
            },
        )
    if method == "GET" and path == "/api/public/v1/webhook/deliveries":
        assert request.url.params["status"] == "pending"
        return httpx.Response(
            200,
            headers={"X-Log-Id": "4"},
            json={
                "status": True,
                "data": {
                    "items": [DELIVERY_DATA],
                    "has_next_page": False,
                    "current_page": 1,
                },
            },
        )
    if method == "GET" and path == f"/api/public/v1/webhook/deliveries/{DELIVERY_ID}":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "5"},
            json={
                "status": True,
                "data": {
                    "delivery": DELIVERY_DATA,
                    "event": {
                        "id": EVENT_ID,
                        "type": "order.created",
                        "api_version": "v1",
                        "occurred_at": "2026-12-26T10:00:00+00:00",
                        "data": {"order": {"id": "x"}},
                    },
                    "attempts": [],
                },
            },
        )
    if method == "POST" and path == (
        f"/api/public/v1/webhook/deliveries/{DELIVERY_ID}/redeliver"
    ):
        return httpx.Response(
            202,
            headers={"X-Log-Id": "6"},
            json={"status": True, "data": DELIVERY_DATA},
        )
    raise AssertionError(f"{method} {request.url}")


def test_sync_webhooks_operations() -> None:
    put_body = WebhookEndpointPut(
        url="https://example.com/hook",
        events=[WebhookEventType.ORDER_CREATED, "future.event"],
    )
    did = UUID(DELIVERY_ID)
    with (
        httpx.Client(transport=httpx.MockTransport(_webhooks_handler)) as ext,
        IziMarketClient("izp_wh_secret", http_client=ext) as client,
    ):
        ep = client.webhooks.put(put_body)
        assert ep.enabled is True
        ep_raw = client.webhooks.raw.put(put_body)
        assert ep_raw.data == ep
        assert ep_raw.metadata.log_id == 1

        got = client.webhooks.get()
        assert got.url == "https://example.com/hook"
        got_raw = client.webhooks.raw.get()
        assert got_raw.data == got
        assert got_raw.metadata.log_id == 2

        ping = client.webhooks.ping()
        assert ping.failure is PingFailure.TIMEOUT
        ping_raw = client.webhooks.raw.ping()
        assert ping_raw.data == ping
        assert ping_raw.metadata.log_id == 3

        page = client.webhooks.list_deliveries(status=WebhookDeliveryStatus.PENDING)
        assert page.current_page == 1
        page_raw = client.webhooks.raw.list_deliveries(
            status=WebhookDeliveryStatus.PENDING
        )
        assert page_raw.data == page
        assert page_raw.metadata.log_id == 4

        detail = client.webhooks.get_delivery(did)
        assert detail.event.api_version == "v1"
        detail_raw = client.webhooks.raw.get_delivery(did)
        assert detail_raw.data == detail
        assert detail_raw.metadata.log_id == 5

        redelivered = client.webhooks.redeliver(did)
        assert redelivered.status is WebhookDeliveryStatus.PENDING
        redelivered_raw = client.webhooks.raw.redeliver(did)
        assert redelivered_raw.data == redelivered
        assert redelivered_raw.metadata.status_code == 202
        assert redelivered_raw.metadata.log_id == 6

        del_raw = client.webhooks.raw.delete()
        assert del_raw.metadata.status_code == 204
        assert del_raw.metadata.log_id == 7
        assert del_raw.data is None
        client.webhooks.delete()


@pytest.mark.anyio
async def test_async_webhooks_operations() -> None:
    put_body = WebhookEndpointPut(
        url="https://example.com/hook",
        events=[WebhookEventType.ORDER_CREATED, "future.event"],
    )
    did = UUID(DELIVERY_ID)
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(_webhooks_handler)) as ext,
        AsyncIziMarketClient("izp_wh_secret", http_client=ext) as client,
    ):
        ep = await client.webhooks.put(put_body)
        assert ep.enabled is True
        ep_raw = await client.webhooks.raw.put(put_body)
        assert ep_raw.data == ep
        assert ep_raw.metadata.log_id == 1

        got = await client.webhooks.get()
        assert got.url == "https://example.com/hook"
        got_raw = await client.webhooks.raw.get()
        assert got_raw.data == got
        assert got_raw.metadata.log_id == 2

        ping = await client.webhooks.ping()
        assert ping.failure is PingFailure.TIMEOUT
        ping_raw = await client.webhooks.raw.ping()
        assert ping_raw.data == ping
        assert ping_raw.metadata.log_id == 3

        page = await client.webhooks.list_deliveries(
            status=WebhookDeliveryStatus.PENDING
        )
        assert page.current_page == 1
        page_raw = await client.webhooks.raw.list_deliveries(
            status=WebhookDeliveryStatus.PENDING
        )
        assert page_raw.data == page
        assert page_raw.metadata.log_id == 4

        detail = await client.webhooks.get_delivery(did)
        assert detail.event.api_version == "v1"
        detail_raw = await client.webhooks.raw.get_delivery(did)
        assert detail_raw.data == detail
        assert detail_raw.metadata.log_id == 5

        redelivered = await client.webhooks.redeliver(did)
        assert redelivered.status is WebhookDeliveryStatus.PENDING
        redelivered_raw = await client.webhooks.raw.redeliver(did)
        assert redelivered_raw.data == redelivered
        assert redelivered_raw.metadata.status_code == 202
        assert redelivered_raw.metadata.log_id == 6

        del_raw = await client.webhooks.raw.delete()
        assert del_raw.metadata.status_code == 204
        assert del_raw.metadata.log_id == 7
        assert del_raw.data is None
        await client.webhooks.delete()
