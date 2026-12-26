"""Bulk create/update products (handling UnknownVariant) and raw escape hatch.

Required scopes: ``products:write`` (``GET /me`` needs any valid key).

Run:
    IZIMARKET_API_KEY="izp_..." SUBCATEGORY_ID=3 \
        uv run python docs/examples/08_escape_hatch_and_bulk.py
"""

from __future__ import annotations

import os
from uuid import uuid4

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    subcategory_id = int(os.environ["SUBCATEGORY_ID"])

    with izimarket.IziMarketClient(api_key) as client:
        # idempotency_key is required on bulk_create.
        batch = client.products.bulk_create(
            izimarket.models.ProductBulkCreate(
                items=[
                    izimarket.models.ProductBulkCreateItem(
                        title="Bulk Draft 1",
                        price_minor=10000,
                        quantity=1,
                        subcategory_id=subcategory_id,
                        draft=True,
                        client_ref="sku-001",
                    )
                ]
            ),
            idempotency_key=f"bulk-{uuid4()}",
        )
        created_ids = []
        for row in batch.results:
            if isinstance(row, izimarket.models.ProductBulkCreateSuccess):
                print(f"Created {row.client_ref}: {row.id} (v{row.version})")
                created_ids.append((row.id, row.version))
            elif isinstance(row, izimarket.models.ProductBulkCreateFailure):
                print(f"Failed {row.client_ref}: {row.error}")
            elif isinstance(row, izimarket.models.UnknownVariant):
                print(f"Unrecognized row shape: {row.model_extra}")

        if created_ids:
            pid, version = created_ids[0]
            updated = client.products.bulk_update(
                izimarket.models.ProductBulkUpdate(
                    items=[
                        izimarket.models.ProductBulkUpdateItem(
                            id=pid,
                            version=version,
                            quantity=0,
                        )
                    ]
                )
            )
            print(f"Bulk updated={updated.updated} failed={updated.failed}")

        # Explicit escape hatch for arbitrary/undocumented endpoints.
        raw = client.request_raw("GET", "/api/public/v1/me")
        print(
            f"Escape hatch status={raw.metadata.status_code} log={raw.metadata.log_id}"
        )


if __name__ == "__main__":
    main()
