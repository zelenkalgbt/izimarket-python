"""Manage a webhook endpoint, inspect failed deliveries, and read analytics.

Required scopes: ``webhooks``, ``analytics:read``.

Run:
    IZIMARKET_API_KEY="izp_..." WEBHOOK_URL="https://example.com/izi-hook" \
        uv run python docs/examples/07_webhooks_and_analytics.py
"""

from __future__ import annotations

import os
from datetime import date, timedelta

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    webhook_url = os.environ["WEBHOOK_URL"]

    with izimarket.IziMarketClient(api_key) as client:
        endpoint = client.webhooks.put(
            izimarket.models.WebhookEndpointPut(
                url=webhook_url,
                events=[
                    izimarket.models.WebhookEventType.ORDER_CREATED,
                    izimarket.models.WebhookEventType.ORDER_DELIVERED,
                ],
                enabled=True,
            )
        )
        print(f"Configured webhook: {endpoint.url} (enabled={endpoint.enabled})")

        ping = client.webhooks.ping()
        print(f"Ping delivered={ping.delivered} status={ping.response_status}")

        deliveries = client.webhooks.list_deliveries(
            status=izimarket.models.WebhookDeliveryStatus.FAILED,
            page=1,
        )
        for delivery in deliveries.items[:3]:
            redelivered = client.webhooks.redeliver(delivery.id)
            print(f"Queued redelivery {redelivered.id} (status={redelivered.status})")

        today = date.today()
        report = client.analytics.get(
            from_date=today - timedelta(days=7),
            to=today,
            sections="days",
        )
        print(
            f"Analytics {report.period.from_date}..{report.period.to}: {report.current}"
        )


if __name__ == "__main__":
    main()
