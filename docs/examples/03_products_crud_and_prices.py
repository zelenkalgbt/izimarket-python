"""List products, create a draft, update price/quantity, and delete.

Required scopes: ``products:read``, ``products:write``.

Run:
    IZIMARKET_API_KEY="izp_..." SUBCATEGORY_ID=3 \
        uv run python docs/examples/03_products_crud_and_prices.py
"""

from __future__ import annotations

import os
from uuid import uuid4

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    subcategory_id = int(os.environ["SUBCATEGORY_ID"])

    with izimarket.IziMarketClient(api_key) as client:
        print("First page of active products:")
        for product in izimarket.pagination.iter_page_items(
            lambda page: client.products.list(
                page=page, status=izimarket.models.ProductStatus.ACTIVE
            ),
            max_pages=1,
        ):
            print(f"  {product.id}: {product.title} ({product.price.amount_minor})")

        created = client.products.create(
            izimarket.models.ProductCreate(
                title="Example Draft Item",
                price_minor=15000,
                quantity=1,
                subcategory_id=subcategory_id,
                draft=True,
            ),
            idempotency_key=f"example-{uuid4()}",
        )
        print(f"Created draft {created.id} (v{created.version})")

        try:
            updated = client.products.set_price(
                created.id,
                izimarket.models.ProductPrice(
                    version=created.version, price_minor=14900
                ),
            )
            print(f"Updated price to {updated.listed_price.amount_minor}")
            out_of_stock = client.products.set_quantity(
                created.id,
                izimarket.models.ProductQuantity(quantity=0),
            )
            print(f"Set out of stock (qty={out_of_stock.quantity})")
        except izimarket.StaleVersionError as exc:
            print(f"Concurrent edit detected (log_id={exc.log_id}); re-read first.")

        client.products.delete(created.id)
        print(f"Deleted draft {created.id}")


if __name__ == "__main__":
    main()
