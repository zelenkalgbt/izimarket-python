"""Manage auto-delivery stock: add items, inspect rejections, list, and delete.

Required scopes: ``stock:read``, ``stock:write``.

Run:
    IZIMARKET_API_KEY="izp_..." PRODUCT_ID="<uuid>" \
        uv run python docs/examples/04_stock_management.py
"""

from __future__ import annotations

import os
from uuid import UUID, uuid4

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    product_id = UUID(os.environ["PRODUCT_ID"])

    with izimarket.IziMarketClient(api_key) as client:
        added = client.stock.add(
            product_id,
            izimarket.models.StockAdd(
                items=["code-001", "code-002"],
                on_invalid=izimarket.models.StockInvalidMode.SKIP,
            ),
            idempotency_key=f"stock-{uuid4()}",
        )
        print(f"Added {added.added}, available={added.available}")
        for rejected in added.rejected:
            print(f"  Rejected line {rejected.line}: {rejected.reason}")

        # StockPage omits current_page, so use iter_stateless_items.
        unit_ids: list[int] = []
        for unit in izimarket.pagination.iter_stateless_items(
            lambda page: client.stock.list(product_id, page=page, per_page=50),
            max_pages=2,
        ):
            print(f"  [{unit.id}] {unit.status}: {unit.content}")
            unit_ids.append(unit.id)

        if unit_ids:
            deleted = client.stock.bulk_delete(
                product_id,
                izimarket.models.StockSelection(ids=unit_ids[:1]),
            )
            print(f"Deleted={deleted.deleted}, remaining={deleted.available}")


if __name__ == "__main__":
    main()
