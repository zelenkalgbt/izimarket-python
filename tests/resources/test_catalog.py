"""Sync and async tests for ``client.catalog`` including conditional ``304``."""

from __future__ import annotations

import httpx
import pytest

from izimarket import AsyncIziMarketClient, IziMarketClient
from izimarket.models.catalog import (
    SchemaFieldSource,
    SchemaFieldType,
    ShowcaseView,
)
from izimarket.models.common import SubcategoryType

TREE_PAYLOAD = {
    "status": True,
    "data": {
        "items": [
            {
                "id": 1,
                "slug": "games",
                "name": "Games",
                "subcategories": [
                    {
                        "id": 3,
                        "slug": "cs2-skins",
                        "name": "CS2 Skins",
                        "type": "unique",
                        "unit_name": None,
                    },
                    {
                        "id": 4,
                        "slug": "future",
                        "name": "Future",
                        "type": "subscription_v2",
                        "unit_name": "month",
                    },
                ],
            }
        ]
    },
}

SCHEMA_PAYLOAD = {
    "status": True,
    "data": {
        "version": "2026-12-01",
        "subcategory": {
            "id": 3,
            "slug": "cs2-skins",
            "name": "CS2 Skins",
            "type": "unique",
            "unit_name": None,
            "category": {"id": 1, "slug": "games", "name": "Games"},
            "showcase": {"view": "cs2", "item_required": True},
        },
        "settings": {
            "min_price_minor": 1000,
            "max_price_minor": 1000000,
            "min_listing_quantity": 1,
            "max_listing_quantity": 1,
            "min_order_quantity": 1,
            "max_order_quantity": 1,
            "verified_sellers_only": False,
            "premoderation": True,
            "delivery_hours": 24,
        },
        "fields": [
            {
                "key": "region",
                "label": "Region",
                "hint": None,
                "type": "select",
                "source": "seller",
                "required": True,
                "rules": {"max_items": 1},
                "unit": None,
                "visible_if": {"field": "platform", "op": "eq", "value": "steam"},
                "hidden_if": None,
                "group_axis": True,
                "options": [
                    {
                        "id": 10,
                        "slug": "eu",
                        "label": "Europe",
                        "group": None,
                        "custom": False,
                    }
                ],
            }
        ],
    },
}


def test_sync_catalog_tree_accept_language_and_conditional_schema() -> None:
    seen_langs: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_langs.append(request.headers.get("accept-language"))
        if request.url.path == "/api/public/v1/catalog/tree":
            return httpx.Response(200, headers={"X-Log-Id": "1"}, json=TREE_PAYLOAD)
        if request.url.path == "/api/public/v1/catalog/subcategories/3/schema":
            if request.headers.get("if-none-match") == '"etag-1"':
                return httpx.Response(
                    304,
                    headers={"ETag": '"etag-1"', "X-Log-Id": "3"},
                )
            return httpx.Response(
                200,
                headers={
                    "ETag": '"etag-1"',
                    "Vary": "Accept-Language",
                    "X-Log-Id": "2",
                },
                json=SCHEMA_PAYLOAD,
            )
        raise AssertionError(request.url.path)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as ext,
        IziMarketClient("izp_cat_secret", http_client=ext) as client,
    ):
        tree = client.catalog.tree()
        subs = tree.items[0].subcategories
        assert subs[0].type is SubcategoryType.UNIQUE
        assert type(subs[1].type) is str
        assert subs[1].type == "subscription_v2"

        client.catalog.raw.tree(accept_language="ru")

        schema_resp = client.catalog.subcategory_schema(3)
        assert schema_resp.not_modified is False
        assert schema_resp.etag == '"etag-1"'
        assert schema_resp.vary == "Accept-Language"
        assert schema_resp.data is not None
        assert schema_resp.data.subcategory.showcase is not None
        assert schema_resp.data.subcategory.showcase.view is ShowcaseView.CS2
        assert schema_resp.data.fields[0].type is SchemaFieldType.SELECT
        assert schema_resp.data.fields[0].source is SchemaFieldSource.SELLER

        not_mod = client.catalog.raw.subcategory_schema(
            3, if_none_match='"etag-1"', accept_language="en"
        )
        assert not_mod.metadata.log_id == 3
        assert not_mod.data.not_modified is True
        assert not_mod.data.data is None
        assert not_mod.data.etag == '"etag-1"'

    assert seen_langs == [None, "ru", None, "en"]


@pytest.mark.anyio
async def test_async_catalog_uses_client_accept_language_and_handles_304() -> None:
    seen_langs: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_langs.append(request.headers.get("accept-language"))
        if request.url.path == "/api/public/v1/catalog/tree":
            return httpx.Response(200, json=TREE_PAYLOAD)
        if request.headers.get("if-none-match") == '"v9"':
            return httpx.Response(304, headers={"ETag": '"v9"'})
        return httpx.Response(200, headers={"ETag": '"v9"'}, json=SCHEMA_PAYLOAD)

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as ext,
        AsyncIziMarketClient(
            "izp_cat_secret",
            accept_language="en",
            http_client=ext,
        ) as client,
    ):
        tree = await client.catalog.tree()
        assert tree.items[0].slug == "games"

        raw_tree = await client.catalog.raw.tree(accept_language="ru")
        assert raw_tree.data.items[0].slug == "games"

        res = await client.catalog.subcategory_schema(3, if_none_match='"v9"')
        assert res.not_modified is True
        assert res.etag == '"v9"'

        raw = await client.catalog.raw.subcategory_schema(3, accept_language="ru")
        assert raw.data.data is not None
        assert raw.data.etag == '"v9"'

    assert seen_langs == ["en", "ru", "en", "ru"]
