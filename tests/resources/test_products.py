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


def _products_handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    method = request.method
    if method == "GET" and path == "/api/public/v1/products":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "1"},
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
        assert request.headers["idempotency-key"] == "idem-prod-1"
        body = json.loads(request.content.decode())
        assert body["cs2"]["float"] == "0.123456789012"
        return httpx.Response(
            201,
            headers={"X-Log-Id": "2"},
            json={"status": True, "data": PRODUCT_DETAIL},
        )
    if method == "POST" and path == "/api/public/v1/products/bulk-update":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "3"},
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
            headers={"X-Log-Id": "4"},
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
    if method == "POST" and path == "/api/public/v1/products/groups":
        return httpx.Response(
            201,
            headers={"X-Log-Id": "5"},
            json={"status": True, "data": GROUP_DATA},
        )
    if path == f"/api/public/v1/products/groups/{GID}":
        if method == "DELETE":
            return httpx.Response(204, headers={"X-Log-Id": "8"})
        if method == "GET":
            return httpx.Response(
                200,
                headers={"X-Log-Id": "6"},
                json={"status": True, "data": GROUP_DATA},
            )
        if method == "PUT":
            return httpx.Response(
                200,
                headers={"X-Log-Id": "7"},
                json={"status": True, "data": GROUP_DATA},
            )
    if path == f"/api/public/v1/products/{PID}":
        if method == "DELETE":
            return httpx.Response(204, headers={"X-Log-Id": "11"})
        if method == "PATCH":
            body = json.loads(request.content.decode())
            assert body["images"] == {"keep": [IMG_ID]}
            return httpx.Response(
                200,
                headers={"X-Log-Id": "10"},
                json={"status": True, "data": PRODUCT_DETAIL},
            )
        if method == "GET":
            return httpx.Response(
                200,
                headers={"X-Log-Id": "9"},
                json={"status": True, "data": PRODUCT_DETAIL},
            )
    if method == "POST" and path == f"/api/public/v1/products/{PID}/variants":
        return httpx.Response(
            201,
            headers={"X-Log-Id": "12"},
            json={"status": True, "data": PRODUCT_DETAIL},
        )
    if method == "POST" and path == f"/api/public/v1/products/{PID}/variants/texts":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "13"},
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
    if method == "POST" and path == f"/api/public/v1/products/{PID}/publish":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "14"},
            json={"status": True, "data": PRODUCT_DETAIL},
        )
    if method == "POST" and path == f"/api/public/v1/products/{PID}/unpublish":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "15"},
            json={"status": True, "data": PRODUCT_DETAIL},
        )
    if method == "PUT" and path == f"/api/public/v1/products/{PID}/price":
        assert json.loads(request.content.decode()) == {
            "version": 1,
            "price_minor": 500,
        }
        return httpx.Response(
            200,
            headers={"X-Log-Id": "16"},
            json={"status": True, "data": PRODUCT_DETAIL},
        )
    if method == "PUT" and path == f"/api/public/v1/products/{PID}/quantity":
        assert json.loads(request.content.decode()) == {"quantity": 0}
        return httpx.Response(
            200,
            headers={"X-Log-Id": "17"},
            json={"status": True, "data": PRODUCT_DETAIL},
        )
    raise AssertionError(f"{method} {request.url}")


def test_sync_products_all_17_operations_and_unknown_bulk_variants() -> None:
    pid, gid = UUID(PID), UUID(GID)
    create_body = ProductCreate(
        price_minor=10000,
        quantity=1,
        subcategory_id=3,
        cs2=Cs2LotInput(item_id=1, float="0.123456789012"),
    )
    bu_body = ProductBulkUpdate(items=[ProductBulkUpdateItem(id=pid, quantity=0)])
    bc_body = ProductBulkCreate(
        items=[
            ProductBulkCreateItem(
                price_minor=1000,
                quantity=1,
                subcategory_id=3,
                client_ref="sku-1",
            )
        ]
    )
    group_body = ProductGroupWrite(product_ids=[pid])
    update_body = ProductUpdate(
        version=1, images=ProductImagesUpdate(keep=[UUID(IMG_ID)])
    )
    variant_body = ProductVariantCreate(value=10, price_minor=1000, quantity=1)
    price_body = ProductPrice(version=1, price_minor=500)
    qty_body = ProductQuantity(quantity=0)

    with (
        httpx.Client(transport=httpx.MockTransport(_products_handler)) as ext,
        IziMarketClient("izp_prod_secret", http_client=ext) as client,
    ):
        page = client.products.list()
        assert page.items[0].status is ProductStatus.ACTIVE
        assert client.products.raw.list().metadata.log_id == 1

        created = client.products.create(create_body, idempotency_key="idem-prod-1")
        assert created.id == pid
        created_raw = client.products.raw.create(
            create_body, idempotency_key="idem-prod-1"
        )
        assert created_raw.data == created
        assert created_raw.metadata.log_id == 2

        bu = client.products.bulk_update(bu_body)
        assert isinstance(bu.results[0], ProductBulkUpdateSuccess)
        assert isinstance(bu.results[1], UnknownVariant)
        bu_raw = client.products.raw.bulk_update(bu_body)
        assert bu_raw.data == bu
        assert bu_raw.metadata.log_id == 3

        bc = client.products.bulk_create(bc_body, idempotency_key="idem-bulk-create-1")
        assert isinstance(bc.results[0], ProductBulkCreateSuccess)
        assert isinstance(bc.results[1], ProductBulkCreateFailure)
        assert isinstance(bc.results[2], UnknownVariant)
        bc_raw = client.products.raw.bulk_create(
            bc_body, idempotency_key="idem-bulk-create-1"
        )
        assert bc_raw.data == bc
        assert bc_raw.metadata.log_id == 4

        created_group = client.products.create_group(group_body)
        assert created_group.id == gid
        assert client.products.raw.create_group(group_body).metadata.log_id == 5

        got_group = client.products.get_group(gid)
        assert got_group.id == gid
        assert client.products.raw.get_group(gid).metadata.log_id == 6

        replaced_group = client.products.replace_group(gid, group_body)
        assert replaced_group.id == gid
        assert client.products.raw.replace_group(gid, group_body).metadata.log_id == 7

        disband_raw = client.products.raw.disband_group(gid)
        assert disband_raw.metadata.status_code == 204
        assert disband_raw.metadata.log_id == 8
        assert disband_raw.data is None
        client.products.disband_group(gid)

        assert client.products.get(pid).id == pid
        assert client.products.raw.get(pid).metadata.log_id == 9

        assert client.products.update(pid, update_body).id == pid
        assert client.products.raw.update(pid, update_body).metadata.log_id == 10

        del_raw = client.products.raw.delete(pid)
        assert del_raw.metadata.status_code == 204
        assert del_raw.metadata.log_id == 11
        assert del_raw.data is None
        client.products.delete(pid)

        assert client.products.add_variant(pid, variant_body).id == pid
        assert client.products.raw.add_variant(pid, variant_body).metadata.log_id == 12

        assert client.products.copy_variant_texts(pid, VariantTextsCopy()).applied == 1
        assert (
            client.products.raw.copy_variant_texts(
                pid, VariantTextsCopy()
            ).metadata.log_id
            == 13
        )

        assert client.products.publish(pid).id == pid
        assert client.products.raw.publish(pid).metadata.log_id == 14

        assert client.products.unpublish(pid).id == pid
        assert client.products.raw.unpublish(pid).metadata.log_id == 15

        assert client.products.set_price(pid, price_body).id == pid
        assert client.products.raw.set_price(pid, price_body).metadata.log_id == 16

        assert client.products.set_quantity(pid, qty_body).id == pid
        assert client.products.raw.set_quantity(pid, qty_body).metadata.log_id == 17


@pytest.mark.anyio
async def test_async_products_all_17_operations() -> None:
    pid, gid = UUID(PID), UUID(GID)
    create_body = ProductCreate(
        price_minor=10000,
        quantity=1,
        subcategory_id=3,
        cs2=Cs2LotInput(item_id=1, float="0.123456789012"),
    )
    bu_body = ProductBulkUpdate(items=[ProductBulkUpdateItem(id=pid, quantity=0)])
    bc_body = ProductBulkCreate(
        items=[
            ProductBulkCreateItem(
                price_minor=1000,
                quantity=1,
                subcategory_id=3,
                client_ref="sku-1",
            )
        ]
    )
    group_body = ProductGroupWrite(product_ids=[pid])
    update_body = ProductUpdate(
        version=1, images=ProductImagesUpdate(keep=[UUID(IMG_ID)])
    )
    variant_body = ProductVariantCreate(value=10, price_minor=1000, quantity=1)
    price_body = ProductPrice(version=1, price_minor=500)
    qty_body = ProductQuantity(quantity=0)

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(_products_handler)) as ext,
        AsyncIziMarketClient("izp_prod_secret", http_client=ext) as client,
    ):
        assert (await client.products.list()).items[0].status is ProductStatus.ACTIVE
        assert (await client.products.raw.list()).metadata.log_id == 1

        created = await client.products.create(
            create_body, idempotency_key="idem-prod-1"
        )
        assert created.id == pid
        assert (
            await client.products.raw.create(create_body, idempotency_key="idem-prod-1")
        ).metadata.log_id == 2

        assert (await client.products.bulk_update(bu_body)).updated == 1
        assert (await client.products.raw.bulk_update(bu_body)).metadata.log_id == 3

        bc = await client.products.bulk_create(
            bc_body, idempotency_key="idem-bulk-create-1"
        )
        assert bc.created == 1
        assert (
            await client.products.raw.bulk_create(
                bc_body, idempotency_key="idem-bulk-create-1"
            )
        ).metadata.log_id == 4

        assert (await client.products.create_group(group_body)).id == gid
        assert (await client.products.raw.create_group(group_body)).metadata.log_id == 5

        assert (await client.products.get_group(gid)).id == gid
        assert (await client.products.raw.get_group(gid)).metadata.log_id == 6

        assert (await client.products.replace_group(gid, group_body)).id == gid
        assert (
            await client.products.raw.replace_group(gid, group_body)
        ).metadata.log_id == 7

        disband_raw = await client.products.raw.disband_group(gid)
        assert disband_raw.metadata.status_code == 204
        assert disband_raw.metadata.log_id == 8
        assert disband_raw.data is None
        await client.products.disband_group(gid)

        assert (await client.products.get(pid)).id == pid
        assert (await client.products.raw.get(pid)).metadata.log_id == 9

        assert (await client.products.update(pid, update_body)).id == pid
        assert (
            await client.products.raw.update(pid, update_body)
        ).metadata.log_id == 10

        del_raw = await client.products.raw.delete(pid)
        assert del_raw.metadata.status_code == 204
        assert del_raw.metadata.log_id == 11
        assert del_raw.data is None
        await client.products.delete(pid)

        assert (await client.products.add_variant(pid, variant_body)).id == pid
        assert (
            await client.products.raw.add_variant(pid, variant_body)
        ).metadata.log_id == 12

        assert (
            await client.products.copy_variant_texts(pid, VariantTextsCopy())
        ).applied == 1
        assert (
            await client.products.raw.copy_variant_texts(pid, VariantTextsCopy())
        ).metadata.log_id == 13

        assert (await client.products.publish(pid)).id == pid
        assert (await client.products.raw.publish(pid)).metadata.log_id == 14

        assert (await client.products.unpublish(pid)).id == pid
        assert (await client.products.raw.unpublish(pid)).metadata.log_id == 15

        assert (await client.products.set_price(pid, price_body)).id == pid
        assert (
            await client.products.raw.set_price(pid, price_body)
        ).metadata.log_id == 16

        assert (await client.products.set_quantity(pid, qty_body)).id == pid
        assert (
            await client.products.raw.set_quantity(pid, qty_body)
        ).metadata.log_id == 17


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
