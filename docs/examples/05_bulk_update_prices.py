"""Bulk-update prices for active products (dry-run by default).

Required scopes: ``products:read``, ``products:write``.

Run:
    # Preview only:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/05_bulk_update_prices.py

    # Apply a +100 minor-unit (+1.00 RUB) adjustment to the first page:
    IZIMARKET_API_KEY="izp_..." PRICE_DELTA_MINOR=100 \
        uv run python docs/examples/05_bulk_update_prices.py
"""

from __future__ import annotations

import os

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    price_delta_minor = int(os.environ.get("PRICE_DELTA_MINOR", "0"))

    # Use a generous timeout for bulk_update (rows run synchronously on the server).
    with izimarket.IziMarketClient(api_key, timeout=60.0) as client:
        page = client.products.list(
            page=1,
            status=izimarket.models.ProductStatus.ACTIVE,
        )
        items = [
            izimarket.models.ProductBulkUpdateItem(
                id=product.id,
                version=product.version,
                price_minor=product.price.amount_minor + price_delta_minor,
            )
            for product in page.items
            if product.price.amount_minor + price_delta_minor > 0
        ]

        if not items:
            print("No active products to update.")
            return

        if price_delta_minor == 0:
            print(
                f"Dry run: {len(items)} active products found. "
                "Set PRICE_DELTA_MINOR to apply updates."
            )
            return

        # bulk_update is partial: one failed row does not roll back the others.
        result = client.products.bulk_update(
            izimarket.models.ProductBulkUpdate(items=items[:100])
        )
        print(f"Updated: {result.updated}, failed: {result.failed}")

        for row in result.results:
            if isinstance(row, izimarket.models.ProductBulkUpdateSuccess):
                print(
                    f"  OK   {row.id}: "
                    f"{row.product.price.amount_minor} {row.product.price.currency} "
                    f"(v{row.product.version})"
                )
            elif isinstance(row, izimarket.models.ProductBulkUpdateFailure):
                print(f"  FAIL {row.id}: {row.error.get('code')} {row.error}")
            elif isinstance(row, izimarket.models.UnknownVariant):
                print(f"  UNKNOWN row shape: {row.model_extra}")


if __name__ == "__main__":
    main()
