"""List seller products with filters and page pagination (read-only).

Required scope: ``products:read``.

Run:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/11_list_products.py

Optional environment variables:
    PRODUCT_STATUS  Filter by status (draft, pending, active, rejected, hidden).
    PRODUCT_SEARCH  Search substring in listing titles.
    PRODUCT_GAME    Filter by game slug.
"""

from __future__ import annotations

import os

import izimarket


def format_money(money: izimarket.models.Money) -> str:
    """Format integer minor units as a display string."""
    whole, minor = divmod(abs(money.amount_minor), 100)
    sign = "-" if money.amount_minor < 0 else ""
    return f"{sign}{whole}.{minor:02d} {money.currency}"


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    status = os.environ.get("PRODUCT_STATUS") or None
    search = os.environ.get("PRODUCT_SEARCH") or None
    game = os.environ.get("PRODUCT_GAME") or None

    with izimarket.IziMarketClient(api_key) as client:
        count = 0
        for product in izimarket.pagination.iter_page_items(
            lambda page: client.products.list(
                page=page,
                status=status,
                game=game,
                search=search,
                sort=izimarket.models.ProductSort.FRESH,
            ),
            max_pages=5,
        ):
            count += 1
            print(
                f"{product.id} | [{product.status}] {product.title} | "
                f"{format_money(product.price)} | qty={product.quantity} | "
                f"sales={product.sales}"
            )

        if count == 0:
            print("No products matched the given filters.")
        else:
            print(f"Total listed (up to 5 pages): {count}")


if __name__ == "__main__":
    main()
