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


def test_sync_webhooks_operations() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/public/v1/webhook":
            if request.method == "DELETE":
                return httpx.Response(204)
            if request.method == "PUT":
                body = json.loads(request.content.decode())
                assert body["events"] == ["order.created", "future.event"]
            return httpx.Response(200, json={"status": True, "data": ENDPOINT_DATA})
        if request.url.path == "/api/public/v1/webhook/ping":
            return httpx.Response(
                200,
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
        if request.url.path == "/api/public/v1/webhook/deliveries":
            return httpx.Response(
                200,
                json={
                    "status": True,
                    "data": {
                        "items": [DELIVERY_DATA],
                        "has_next_page": False,
                        "current_page": 1,
                    },
                },
            )
        if request.url.path == f"/api/public/v1/webhook/deliveries/{DELIVERY_ID}":
            return httpx.Response(
                200,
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
        if request.url.path.endswith("/redeliver"):
            return httpx.Response(202, json={"status": True, "data": DELIVERY_DATA})
        raise AssertionError(f"{request.method} {request.url}")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as ext,
        IziMarketClient("izp_wh_secret", http_client=ext) as client,
    ):
        ep = client.webhooks.put(
            WebhookEndpointPut(
                url="https://example.com/hook",
                events=[WebhookEventType.ORDER_CREATED, "future.event"],
            )
        )
        assert ep.enabled is True
        assert client.webhooks.get().url == "https://example.com/hook"
        assert client.webhooks.ping().failure is PingFailure.TIMEOUT
        page = client.webhooks.list_deliveries(status=WebhookDeliveryStatus.PENDING)
        assert page.current_page == 1
        detail = client.webhooks.get_delivery(UUID(DELIVERY_ID))
        assert detail.event.api_version == "v1"
        redelivered = client.webhooks.redeliver(UUID(DELIVERY_ID))
        assert redelivered.status is WebhookDeliveryStatus.PENDING
        del_raw = client.webhooks.raw.delete()
        assert del_raw.metadata.status_code == 204
        assert del_raw.data is None
        client.webhooks.delete()


@pytest.mark.anyio
async def test_async_webhooks_redeliver_202() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(202, json={"status": True, "data": DELIVERY_DATA})

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as ext,
        AsyncIziMarketClient("izp_wh_secret", http_client=ext) as client,
    ):
        raw = await client.webhooks.raw.redeliver(UUID(DELIVERY_ID))
        assert raw.metadata.status_code == 202
