"""Sync and async tests for all 17 ``client.products`` operations."""

from __future__ import annotations

import json
from uuid import UUID

import httpx
import pytest
from pydantic import ValidationError

from izimarket import AsyncIziMarketClient, IziMarketClient
from izimarket.models._base import UnknownVariant
from izimarket.models.product_bulk import (
    ProductBulkCreate,
    ProductBulkCreateFailure,
    ProductBulkCreateItem,
    ProductBulkCreateSuccess,
    ProductBulkUpdate,
    ProductBulkUpdateItem,
    ProductBulkUpdateSuccess,
)
from izimarket.models.product_groups import (
    ProductGroupWrite,
    ProductVariantCreate,
    VariantTextsCopy,
)
from izimarket.models.products import (
    Cs2LotInput,
    Cs2StickerInput,
    ProductCreate,
    ProductImagesUpdate,
    ProductPrice,
    ProductQuantity,
    ProductStatus,
    ProductUpdate,
)

PID = "0e330f41-c01d-47f0-b54f-d71e69c35111"
GID = "7a1f2c3d-4b5e-4f60-8a71-92b3c4d5e6f7"
IMG_ID = "6ca24316-da69-4635-bf2c-ac133b5d00e0"

PRODUCT_SUMMARY = {
    "id": PID,
    "title": "AK-47 | Redline",
    "status": "active",
    "version": 1,
    "price": {"amount_minor": 10000, "currency": "RUB"},
    "quantity": 1,
    "low_stock_threshold": None,
    "min_order_quantity": None,
    "subcategory_id": 3,
    "deleted": False,
    "sales": 0,
    "auto_delivery": False,
    "delivery_mode": "manual",
    "shop": None,
    "stock_managed": False,
    "effective_min_order_quantity": 1,
    "needs_update": False,
    "rejection_reason": None,
    "published_at": "2026-12-26T00:00:00+00:00",
    "pricing_mode": "deduct",
    "commission": {"amount_minor": 1000, "currency": "RUB"},
    "seller_receives": {"amount_minor": 9000, "currency": "RUB"},
    "cost": None,
    "profit_per_unit": None,
    "group_id": GID,
    "inactivity_hidden_at": None,
}

PRODUCT_DETAIL = {
    **PRODUCT_SUMMARY,
    "listed_price": {"amount_minor": 10000, "currency": "RUB"},
    "description": "Desc",
    "description_doc": None,
    "locale": "en",
    "translations": {},
    "subcategory": None,
    "attrs": {},
    "parameters": [],
    "images": [],
    "hidden_by_verification": False,
    "hidden_by_sales_restriction": False,
    "hidden_by_telegram_requirement": False,
    "url": "https://izi.market/items/1",
    "cs2": None,
}

GROUP_DATA = {
    "id": GID,
    "subcategory_id": 3,
    "axis": {"key": "region", "name": "Region"},
    "products": [
        {
            "id": PID,
            "title": "AK-47 | Redline",
            "status": "active",
            "value": 10,
            "value_label": "EU",
        }
    ],
    "created_at": "2026-12-26T00:00:00+00:00",
}


def test_sync_products_all_17_operations_and_unknown_bulk_variants() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        method = request.method
        if method == "GET" and path == "/api/public/v1/products":
            return httpx.Response(
                200,
                json={
                    "status": True,
                    "data": {
                        "items": [PRODUCT_SUMMARY],
                        "has_next_page": False,
                        "current_page": 1,
                    },
                },
            )
        if method == "POST" and path == "/api/public/v1/products":
            body = json.loads(request.content.decode())
            assert body["cs2"]["float"] == "0.123456789012"
            return httpx.Response(201, json={"status": True, "data": PRODUCT_DETAIL})
        if method == "POST" and path == "/api/public/v1/products/bulk-update":
            return httpx.Response(
                200,
                json={
                    "status": True,
                    "data": {
                        "updated": 1,
                        "failed": 0,
                        "results": [
                            {"id": PID, "ok": True, "product": PRODUCT_SUMMARY},
                            {"id": PID, "ok": "pending"},
                        ],
                    },
                },
            )
        if method == "POST" and path == "/api/public/v1/products/bulk-create":
            assert request.headers["idempotency-key"] == "idem-bulk-create-1"
            return httpx.Response(
                200,
                json={
                    "status": True,
                    "data": {
                        "created": 1,
                        "failed": 1,
                        "results": [
                            {
                                "index": 0,
                                "client_ref": "sku-1",
                                "ok": True,
                                "id": PID,
                                "status": "draft",
                                "version": 1,
                            },
                            {
                                "index": 1,
                                "client_ref": "sku-2",
                                "ok": False,
                                "error": {"code": "bad", "message": "oops"},
                            },
                            {"index": 2, "ok": "queued"},
                        ],
                    },
                },
            )
        if path == "/api/public/v1/products/groups" and method == "POST":
            return httpx.Response(201, json={"status": True, "data": GROUP_DATA})
        if path == f"/api/public/v1/products/groups/{GID}":
            if method == "DELETE":
                return httpx.Response(204)
            return httpx.Response(200, json={"status": True, "data": GROUP_DATA})
        if path == f"/api/public/v1/products/{PID}":
            if method == "DELETE":
                return httpx.Response(204)
            if method == "PATCH":
                body = json.loads(request.content.decode())
                assert body["images"] == {"keep": [IMG_ID]}
            return httpx.Response(200, json={"status": True, "data": PRODUCT_DETAIL})
        if path.endswith("/variants") and method == "POST":
            return httpx.Response(201, json={"status": True, "data": PRODUCT_DETAIL})
        if path.endswith("/variants/texts"):
            return httpx.Response(
                200,
                json={
                    "status": True,
                    "data": {
                        "product_id": PID,
                        "group_id": GID,
                        "applied": 1,
                        "results": [
                            {
                                "product_id": PID,
                                "outcome": "applied",
                                "version": 2,
                                "status": "active",
                                "error": None,
                            }
                        ],
                    },
                },
            )
        if path.endswith("/quantity"):
            body = json.loads(request.content.decode())
            assert body == {"quantity": 0}
            return httpx.Response(200, json={"status": True, "data": PRODUCT_DETAIL})
        return httpx.Response(200, json={"status": True, "data": PRODUCT_DETAIL})

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as ext,
        IziMarketClient("izp_prod_secret", http_client=ext) as client,
    ):
        pid, gid = UUID(PID), UUID(GID)
        assert client.products.list().items[0].status is ProductStatus.ACTIVE
        created = client.products.create(
            ProductCreate(
                price_minor=10000,
                quantity=1,
                subcategory_id=3,
                cs2=Cs2LotInput(item_id=1, float="0.123456789012"),
            ),
            idempotency_key="idem-prod-1",
        )
        assert created.id == pid

        bu = client.products.bulk_update(
            ProductBulkUpdate(items=[ProductBulkUpdateItem(id=pid, quantity=0)])
        )
        assert isinstance(bu.results[0], ProductBulkUpdateSuccess)
        assert isinstance(bu.results[1], UnknownVariant)

        bc = client.products.bulk_create(
            ProductBulkCreate(
                items=[
                    ProductBulkCreateItem(
                        price_minor=1000,
                        quantity=1,
                        subcategory_id=3,
                        client_ref="sku-1",
                    )
                ]
            ),
            idempotency_key="idem-bulk-create-1",
        )
        assert isinstance(bc.results[0], ProductBulkCreateSuccess)
        assert isinstance(bc.results[1], ProductBulkCreateFailure)
        assert isinstance(bc.results[2], UnknownVariant)

        assert client.products.create_group(ProductGroupWrite(product_ids=[pid])).id
        assert client.products.get_group(gid).id == gid
        assert client.products.replace_group(gid, ProductGroupWrite(product_ids=[pid]))
        disband_raw = client.products.raw.disband_group(gid)
        assert disband_raw.metadata.status_code == 204
        assert disband_raw.data is None
        client.products.disband_group(gid)

        assert client.products.get(pid).id == pid
        assert client.products.update(
            pid,
            ProductUpdate(version=1, images=ProductImagesUpdate(keep=[UUID(IMG_ID)])),
        )
        assert client.products.add_variant(
            pid, ProductVariantCreate(value=10, price_minor=1000, quantity=1)
        )
        assert client.products.copy_variant_texts(pid, VariantTextsCopy()).applied == 1
        assert client.products.publish(pid).id == pid
        assert client.products.unpublish(pid).id == pid
        assert client.products.set_price(pid, ProductPrice(version=1, price_minor=500))
        assert client.products.set_quantity(pid, ProductQuantity(quantity=0)).id == pid
        del_raw = client.products.raw.delete(pid)
        assert del_raw.metadata.status_code == 204
        assert del_raw.data is None
        client.products.delete(pid)


@pytest.mark.anyio
async def test_async_products_bulk_create_requires_key() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["idempotency-key"] == "idem-async-bc"
        return httpx.Response(
            200,
            json={
                "status": True,
                "data": {"created": 0, "failed": 0, "results": []},
            },
        )

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as ext,
        AsyncIziMarketClient("izp_prod_secret", http_client=ext) as client,
    ):
        raw = await client.products.raw.bulk_create(
            ProductBulkCreate(
                items=[
                    ProductBulkCreateItem(price_minor=100, quantity=1, subcategory_id=3)
                ]
            ),
            idempotency_key="idem-async-bc",
        )
        assert raw.data.created == 0


def test_cs2_lot_input_float_accepts_str_float_and_none() -> None:
    schema_prop = Cs2LotInput.model_json_schema()["properties"]["float"]
    schema_types = {item["type"] for item in schema_prop["anyOf"]}
    assert schema_types == {"string", "number", "null"}

    as_float = Cs2LotInput(float=0.123)
    assert isinstance(as_float.float, float)
    assert as_float.model_dump(mode="json", exclude_unset=True) == {"float": 0.123}

    as_str = Cs2LotInput(float="0.123456789012")
    assert as_str.float == "0.123456789012"
    assert as_str.model_dump(mode="json", exclude_unset=True) == {
        "float": "0.123456789012"
    }

    as_none = Cs2LotInput(float=None)
    assert as_none.model_dump(mode="json", exclude_unset=True) == {"float": None}

    assert Cs2LotInput().model_dump(mode="json", exclude_unset=True) == {}

    with pytest.raises(ValidationError):
        Cs2LotInput(float=["bad"])  # type: ignore[arg-type]

    sticker_float = Cs2StickerInput(slot=0, item_id=1, wear=0.1234)
    assert isinstance(sticker_float.wear, float)
    assert sticker_float.model_dump(mode="json", exclude_unset=True) == {
        "slot": 0,
        "item_id": 1,
        "wear": 0.1234,
    }
