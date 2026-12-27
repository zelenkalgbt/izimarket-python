"""Browse the catalog tree and inspect subcategory fields with ETag caching.

Required scope: ``catalog:read``.

Run:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/03_browse_catalog.py
"""

from __future__ import annotations

import os

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]

    with izimarket.IziMarketClient(api_key) as client:
        # Pass accept_language explicitly when you want localized names ("en" or "ru").
        tree = client.catalog.tree(accept_language="en")
        for category in tree.items[:3]:
            print(f"[{category.id}] {category.name}")
            for sub in category.subcategories[:3]:
                print(f"  - [{sub.id}] {sub.name} (type={sub.type})")

        subcategory_id = tree.items[0].subcategories[0].id
        first = client.catalog.subcategory_schema(subcategory_id, accept_language="en")
        if first.data is None:
            raise RuntimeError("Expected subcategory schema payload on first request.")

        schema = first.data
        print(
            f"\nSchema v{schema.version} for '{schema.subcategory.name}' "
            f"(price range: {schema.settings.min_price_minor}.."
            f"{schema.settings.max_price_minor} minor units)"
        )
        for field in schema.fields:
            if field.source == izimarket.models.SchemaFieldSource.SELLER:
                req = "required" if field.required else "optional"
                axis = " [group_axis]" if field.group_axis else ""
                print(f"  - {field.key} ({field.type}, {req}){axis}")

        # Revalidate using the previous ETag to avoid re-downloading unchanged schemas.
        revalidated = client.catalog.subcategory_schema(
            subcategory_id,
            if_none_match=first.etag,
            accept_language="en",
        )
        if revalidated.not_modified:
            print(f"\n304 Not Modified — reuse cached schema (ETag={revalidated.etag})")
        elif revalidated.data is not None:
            print(f"\nSchema updated to v{revalidated.data.version}")


if __name__ == "__main__":
    main()
