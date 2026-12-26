"""Sync and async tests for ``client.analytics``."""

from __future__ import annotations

from datetime import date

import httpx
import pytest

from izimarket import AsyncIziMarketClient, IziMarketClient

ANALYTICS_PAYLOAD = {
    "status": True,
    "data": {
        "period": {
            "from": "2026-12-01",
            "to": "2026-12-26",
            "days": 26,
            "previous_from": "2026-11-05",
            "previous_to": "2026-11-30",
            "timezone": "Europe/Moscow",
        },
        "metrics": ["revenue"],
        "sections": ["days"],
        "current": {"revenue": {"amount_minor": 10000, "currency": "RUB"}},
        "previous": {"revenue": {"amount_minor": 5000, "currency": "RUB"}},
        "days": [{"date": "2026-12-01"}],
    },
}

METRICS_PAYLOAD = {
    "status": True,
    "data": {
        "metrics": [
            {"key": "revenue", "label": "Revenue", "group": None, "group_label": None}
        ],
        "sections": [{"key": "days", "label": "By day"}],
        "period": {"default_days": 30, "max_days": 365},
    },
}


def test_sync_analytics_get_and_metrics() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/public/v1/analytics":
            assert request.url.params["from"] == "2026-12-01"
            assert request.url.params["metrics"] == "revenue"
            return httpx.Response(200, json=ANALYTICS_PAYLOAD)
        if request.url.path == "/api/public/v1/analytics/metrics":
            assert request.headers["accept-language"] == "en"
            return httpx.Response(200, json=METRICS_PAYLOAD)
        raise AssertionError(request.url.path)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as ext,
        IziMarketClient("izp_an_secret", http_client=ext) as client,
    ):
        report = client.analytics.get(from_date=date(2026, 12, 1), metrics="revenue")
        assert report.period.from_date == date(2026, 12, 1)
        assert report.period.model_dump(mode="json", by_alias=True)["from"] == (
            "2026-12-01"
        )
        assert report.days == [{"date": "2026-12-01"}]

        catalog = client.analytics.metrics(accept_language="en")
        assert catalog.period.max_days == 365


@pytest.mark.anyio
async def test_async_analytics_raw() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=ANALYTICS_PAYLOAD)

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as ext,
        AsyncIziMarketClient("izp_an_secret", http_client=ext) as client,
    ):
        raw = await client.analytics.raw.get()
        assert raw.data.period.days == 26
