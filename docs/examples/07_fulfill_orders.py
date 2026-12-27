"""Poll paid orders with cursor pagination and deliver them explicitly.

Required scopes: ``orders:read``, ``orders:write``.

Run:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/07_fulfill_orders.py
"""

from __future__ import annotations

import os

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    read_retry = izimarket.retry.RetryPolicy(
        max_attempts=3,
        max_delay=30.0,
        respect_retry_after=True,
    )

    with izimarket.IziMarketClient(api_key) as client:
        # Wrap safe read requests explicitly with call_with_retry.
        for order in izimarket.pagination.iter_cursor_items(
            lambda cursor: izimarket.retry.call_with_retry(
                lambda: client.orders.list(
                    status=izimarket.models.OrderStatus.PAID,
                    cursor=cursor,
                    limit=20,
                ),
                policy=read_retry,
            ),
            max_pages=2,
        ):
            print(
                f"Paid order {order.id}: {order.product_title} (qty={order.quantity})"
            )

            # Deliveries use the dedicated X-RateLimit-Orders-* bucket.
            raw = client.orders.raw.deliver(
                order.id,
                izimarket.models.OrderDeliver(
                    content="Replace with actual delivered goods"
                ),
            )
            print(f"  Delivered -> status={raw.data.status}")
            if raw.metadata.rate_limit and raw.metadata.rate_limit.orders:
                window = raw.metadata.rate_limit.orders
                print(f"  Orders window remaining: {window.remaining}/{window.limit}")


if __name__ == "__main__":
    main()
