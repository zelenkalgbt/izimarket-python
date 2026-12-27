"""List seller sales (orders) with filters and cursor pagination (read-only).

Note: The IziMarket Seller Public API returns your own **sales** (incoming
orders from buyers), never purchases made by your account.

Required scope: ``orders:read``.

Run:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/12_list_orders.py

Optional environment variables:
    ORDER_STATUS  Filter by status (paid, delivered, disputed, completed,
                  cancelled, refunded).
    DAYS_BACK     Fetch orders created within the last N days (default: 30).
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta

import izimarket


def format_money(money: izimarket.models.Money) -> str:
    """Format integer minor units as a display string."""
    whole, minor = divmod(abs(money.amount_minor), 100)
    sign = "-" if money.amount_minor < 0 else ""
    return f"{sign}{whole}.{minor:02d} {money.currency}"


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    status = os.environ.get("ORDER_STATUS") or None
    days_back = int(os.environ.get("DAYS_BACK", "30"))
    created_from = datetime.now(UTC) - timedelta(days=days_back)

    with izimarket.IziMarketClient(api_key) as client:
        count = 0
        for order in izimarket.pagination.iter_cursor_items(
            lambda cursor: client.orders.list(
                status=status,
                created_from=created_from,
                cursor=cursor,
                limit=50,
            ),
            max_pages=5,
        ):
            count += 1
            buyer_name = order.buyer.username or str(order.buyer.id)
            title = order.product_title or str(order.product_id)
            print(
                f"{order.id} | [{order.status}] {title} x{order.quantity} | "
                f"amount={format_money(order.amount)} | "
                f"seller={format_money(order.seller_amount)} | buyer={buyer_name}"
            )

        if count == 0:
            print(f"No orders found in the last {days_back} days.")
        else:
            print(f"Total orders listed (up to 5 pages): {count}")


if __name__ == "__main__":
    main()
