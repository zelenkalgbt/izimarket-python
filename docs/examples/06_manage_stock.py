"""Manage auto-delivery stock: upload codes, inspect rejections, list, and delete.

Required scopes: ``stock:read``, ``stock:write``.

Run:
    IZIMARKET_API_KEY="izp_..." PRODUCT_ID="<uuid>" \
        uv run python docs/examples/06_manage_stock.py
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
                items=["KEY-EXAMPLE-001", "KEY-EXAMPLE-002"],
                on_invalid=izimarket.models.StockInvalidMode.SKIP,
            ),
            idempotency_key=f"stock-{uuid4()}",
        )
        print(f"Added {added.added} unit(s); {added.available} now available")
        for rejected in added.rejected:
            print(f"  Skipped line {rejected.line}: {rejected.reason}")

        # StockPage omits current_page, so use iter_stateless_items for paging.
        available_ids: list[int] = []
        for unit in izimarket.pagination.iter_stateless_items(
            lambda page: client.stock.list(
                product_id,
                status=izimarket.models.StockUnitStatus.AVAILABLE,
                page=page,
                per_page=50,
            ),
            max_pages=2,
        ):
            print(f"  [{unit.id}] {unit.status}: {unit.content}")
            available_ids.append(unit.id)

        if available_ids:
            deleted = client.stock.bulk_delete(
                product_id,
                izimarket.models.StockSelection(ids=available_ids[:1]),
            )
            print(f"Deleted {deleted.deleted}; {deleted.available} remaining")


if __name__ == "__main__":
    main()
