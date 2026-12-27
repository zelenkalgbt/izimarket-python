"""List products, create a draft, update price and quantity, and delete it.

Required scopes: ``products:read``, ``products:write``.

Run:
    IZIMARKET_API_KEY="izp_..." SUBCATEGORY_ID=3 \
        uv run python docs/examples/04_manage_products.py
"""

from __future__ import annotations

import os
from uuid import uuid4

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    subcategory_id = int(os.environ["SUBCATEGORY_ID"])

    with izimarket.IziMarketClient(api_key) as client:
        print("Active products (first page):")
        for product in izimarket.pagination.iter_page_items(
            lambda page: client.products.list(
                page=page,
                status=izimarket.models.ProductStatus.ACTIVE,
                sort=izimarket.models.ProductSort.FRESH,
            ),
            max_pages=1,
        ):
            print(
                f"  {product.id}: {product.title} "
                f"({product.price.amount_minor} {product.price.currency}, "
                f"qty={product.quantity})"
            )

        # Pass an explicit idempotency_key so safe retries never duplicate creations.
        created = client.products.create(
            izimarket.models.ProductCreate(
                title="Example Draft Listing",
                price_minor=15000,
                quantity=1,
                subcategory_id=subcategory_id,
                draft=True,
            ),
            idempotency_key=f"draft-{uuid4()}",
        )
        print(f"Created draft {created.id} (v{created.version})")

        try:
            repriced = client.products.set_price(
                created.id,
                izimarket.models.ProductPrice(
                    version=created.version,
                    price_minor=14900,
                ),
            )
            print(f"Updated price to {repriced.listed_price.amount_minor}")

            # Setting only quantity=0 does not require version.
            paused = client.products.set_quantity(
                created.id,
                izimarket.models.ProductQuantity(quantity=0),
            )
            print(f"Paused listing (qty={paused.quantity})")
        except izimarket.StaleVersionError as exc:
            print(f"Product was edited elsewhere (log_id={exc.log_id}); re-read first.")

        client.products.delete(created.id)
        print(f"Deleted draft {created.id}")


if __name__ == "__main__":
    main()
