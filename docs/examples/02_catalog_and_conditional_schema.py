"""Browse the catalog tree and revalidate a subcategory schema with ETag / 304.

Required scope: ``catalog:read``.

Run:
    IZIMARKET_API_KEY="izp_..." \
        uv run python docs/examples/02_catalog_and_conditional_schema.py
"""

from __future__ import annotations

import os

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    with izimarket.IziMarketClient(api_key) as client:
        tree = client.catalog.tree(accept_language="en")
        for category in tree.items[:3]:
            print(f"[{category.id}] {category.name}")
            for sub in category.subcategories[:3]:
                print(f"  - [{sub.id}] {sub.name} ({sub.type})")

        subcategory_id = tree.items[0].subcategories[0].id
        first = client.catalog.subcategory_schema(subcategory_id, accept_language="en")
        if first.data is None:
            raise RuntimeError("Expected subcategory schema payload on first request.")
        print(
            f"Schema v{first.data.version} has {len(first.data.fields)} fields "
            f"(ETag={first.etag})"
        )

        revalidated = client.catalog.subcategory_schema(
            subcategory_id,
            if_none_match=first.etag,
            accept_language="en",
        )
        if revalidated.not_modified:
            print(f"304 Not Modified — keep cached schema (ETag={revalidated.etag})")
        elif revalidated.data is not None:
            print(f"Schema updated to v{revalidated.data.version}")


if __name__ == "__main__":
    main()
