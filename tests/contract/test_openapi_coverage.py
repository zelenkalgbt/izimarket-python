"""Contract check ensuring all 39 paths and 48 OpenAPI operations are wired."""

from __future__ import annotations

import inspect
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any
from uuid import UUID

from izimarket._endpoints import (
    account as ep_account,
)
from izimarket._endpoints import (
    analytics as ep_analytics,
)
from izimarket._endpoints import (
    catalog as ep_catalog,
)
from izimarket._endpoints import (
    chats as ep_chats,
)
from izimarket._endpoints import (
    key as ep_key,
)
from izimarket._endpoints import (
    media as ep_media,
)
from izimarket._endpoints import (
    orders as ep_orders,
)
from izimarket._endpoints import (
    products as ep_products,
)
from izimarket._endpoints import (
    stock as ep_stock,
)
from izimarket._endpoints import (
    webhooks as ep_webhooks,
)
from izimarket._http.request import MultipartFile, RequestSpec, ResponseKind
from izimarket.client import AsyncIziMarketClient, IziMarketClient
from izimarket.models.chats import ChatMessageCreate
from izimarket.models.orders import OrderCancel, OrderDeliver
from izimarket.models.product_bulk import (
    ProductBulkCreate,
    ProductBulkCreateItem,
    ProductBulkUpdate,
    ProductBulkUpdateItem,
)
from izimarket.models.product_groups import ProductGroupWrite, ProductVariantCreate
from izimarket.models.products import (
    ProductCreate,
    ProductPrice,
    ProductQuantity,
    ProductUpdate,
)
from izimarket.models.stock import StockAdd, StockSelection
from izimarket.models.webhooks import WebhookEndpointPut

SPEC_PATH = Path(__file__).resolve().parents[2] / "izimarket-openapi.json"
DUMMY_UUID = UUID("0e330f41-c01d-47f0-b54f-d71e69c35111")
DUMMY_FILE = MultipartFile("x.png", b"bytes", "image/png")

# Maps each OpenAPI (METHOD, path template) to (endpoint builder, call lambda,
# resource namespace, resource method name).
OPERATION_REGISTRY: dict[
    tuple[str, str],
    tuple[Callable[..., RequestSpec[Any]], Callable[[], RequestSpec[Any]], str, str],
] = {
    ("GET", "/api/public/v1/me"): (
        ep_key.build_get_me,
        ep_key.build_get_me,
        "key",
        "me",
    ),
    ("GET", "/api/public/v1/account"): (
        ep_account.build_get_account,
        ep_account.build_get_account,
        "account",
        "get",
    ),
    ("GET", "/api/public/v1/balance"): (
        ep_account.build_get_balance,
        ep_account.build_get_balance,
        "account",
        "balance",
    ),
    ("GET", "/api/public/v1/catalog/tree"): (
        ep_catalog.build_get_catalog_tree,
        ep_catalog.build_get_catalog_tree,
        "catalog",
        "tree",
    ),
    ("GET", "/api/public/v1/catalog/subcategories/{subcategory}/schema"): (
        ep_catalog.build_get_subcategory_schema,
        lambda: ep_catalog.build_get_subcategory_schema(3),
        "catalog",
        "subcategory_schema",
    ),
    ("GET", "/api/public/v1/products"): (
        ep_products.build_list_products,
        ep_products.build_list_products,
        "products",
        "list",
    ),
    ("POST", "/api/public/v1/products"): (
        ep_products.build_create_product,
        lambda: ep_products.build_create_product(
            ProductCreate(price_minor=100, quantity=1, subcategory_id=3)
        ),
        "products",
        "create",
    ),
    ("POST", "/api/public/v1/products/bulk-update"): (
        ep_products.build_bulk_update_products,
        lambda: ep_products.build_bulk_update_products(
            ProductBulkUpdate(items=[ProductBulkUpdateItem(id=DUMMY_UUID, quantity=0)])
        ),
        "products",
        "bulk_update",
    ),
    ("POST", "/api/public/v1/products/bulk-create"): (
        ep_products.build_bulk_create_products,
        lambda: ep_products.build_bulk_create_products(
            ProductBulkCreate(
                items=[
                    ProductBulkCreateItem(price_minor=100, quantity=1, subcategory_id=3)
                ]
            ),
            idempotency_key="idem-contract-1",
        ),
        "products",
        "bulk_create",
    ),
    ("POST", "/api/public/v1/products/groups"): (
        ep_products.build_create_product_group,
        lambda: ep_products.build_create_product_group(
            ProductGroupWrite(product_ids=[DUMMY_UUID])
        ),
        "products",
        "create_group",
    ),
    ("GET", "/api/public/v1/products/groups/{group}"): (
        ep_products.build_get_product_group,
        lambda: ep_products.build_get_product_group(DUMMY_UUID),
        "products",
        "get_group",
    ),
    ("PUT", "/api/public/v1/products/groups/{group}"): (
        ep_products.build_replace_product_group,
        lambda: ep_products.build_replace_product_group(
            DUMMY_UUID, ProductGroupWrite(product_ids=[DUMMY_UUID])
        ),
        "products",
        "replace_group",
    ),
    ("DELETE", "/api/public/v1/products/groups/{group}"): (
        ep_products.build_disband_product_group,
        lambda: ep_products.build_disband_product_group(DUMMY_UUID),
        "products",
        "disband_group",
    ),
    ("GET", "/api/public/v1/products/{product}"): (
        ep_products.build_get_product,
        lambda: ep_products.build_get_product(DUMMY_UUID),
        "products",
        "get",
    ),
    ("PATCH", "/api/public/v1/products/{product}"): (
        ep_products.build_update_product,
        lambda: ep_products.build_update_product(DUMMY_UUID, ProductUpdate(version=1)),
        "products",
        "update",
    ),
    ("DELETE", "/api/public/v1/products/{product}"): (
        ep_products.build_delete_product,
        lambda: ep_products.build_delete_product(DUMMY_UUID),
        "products",
        "delete",
    ),
    ("POST", "/api/public/v1/products/{product}/variants"): (
        ep_products.build_add_product_variant,
        lambda: ep_products.build_add_product_variant(
            DUMMY_UUID,
            ProductVariantCreate(value=1, price_minor=100, quantity=1),
        ),
        "products",
        "add_variant",
    ),
    ("POST", "/api/public/v1/products/{product}/variants/texts"): (
        ep_products.build_copy_variant_texts,
        lambda: ep_products.build_copy_variant_texts(DUMMY_UUID),
        "products",
        "copy_variant_texts",
    ),
    ("POST", "/api/public/v1/products/{product}/publish"): (
        ep_products.build_publish_product,
        lambda: ep_products.build_publish_product(DUMMY_UUID),
        "products",
        "publish",
    ),
    ("POST", "/api/public/v1/products/{product}/unpublish"): (
        ep_products.build_unpublish_product,
        lambda: ep_products.build_unpublish_product(DUMMY_UUID),
        "products",
        "unpublish",
    ),
    ("PUT", "/api/public/v1/products/{product}/price"): (
        ep_products.build_set_product_price,
        lambda: ep_products.build_set_product_price(
            DUMMY_UUID, ProductPrice(version=1, price_minor=100)
        ),
        "products",
        "set_price",
    ),
    ("PUT", "/api/public/v1/products/{product}/quantity"): (
        ep_products.build_set_product_quantity,
        lambda: ep_products.build_set_product_quantity(
            DUMMY_UUID, ProductQuantity(quantity=0)
        ),
        "products",
        "set_quantity",
    ),
    ("POST", "/api/public/v1/media"): (
        ep_media.build_upload_image,
        lambda: ep_media.build_upload_image(DUMMY_FILE),
        "media",
        "upload",
    ),
    ("GET", "/api/public/v1/media/{upload}"): (
        ep_media.build_get_image,
        lambda: ep_media.build_get_image(DUMMY_UUID),
        "media",
        "get",
    ),
    ("GET", "/api/public/v1/products/{product}/stock"): (
        ep_stock.build_list_stock,
        lambda: ep_stock.build_list_stock(DUMMY_UUID),
        "stock",
        "list",
    ),
    ("POST", "/api/public/v1/products/{product}/stock"): (
        ep_stock.build_add_stock,
        lambda: ep_stock.build_add_stock(DUMMY_UUID, StockAdd(items=["a:b"])),
        "stock",
        "add",
    ),
    ("POST", "/api/public/v1/products/{product}/stock/bulk-delete"): (
        ep_stock.build_bulk_delete_stock,
        lambda: ep_stock.build_bulk_delete_stock(DUMMY_UUID, StockSelection(ids=[1])),
        "stock",
        "bulk_delete",
    ),
    ("DELETE", "/api/public/v1/products/{product}/stock/{item}"): (
        ep_stock.build_delete_stock_item,
        lambda: ep_stock.build_delete_stock_item(DUMMY_UUID, 3),
        "stock",
        "delete_item",
    ),
    ("GET", "/api/public/v1/orders"): (
        ep_orders.build_list_orders,
        ep_orders.build_list_orders,
        "orders",
        "list",
    ),
    ("GET", "/api/public/v1/orders/{order}"): (
        ep_orders.build_get_order,
        lambda: ep_orders.build_get_order(DUMMY_UUID),
        "orders",
        "get",
    ),
    ("POST", "/api/public/v1/orders/{order}/deliver"): (
        ep_orders.build_deliver_order,
        lambda: ep_orders.build_deliver_order(DUMMY_UUID, OrderDeliver(content="k")),
        "orders",
        "deliver",
    ),
    ("POST", "/api/public/v1/orders/{order}/cancel"): (
        ep_orders.build_cancel_order,
        lambda: ep_orders.build_cancel_order(DUMMY_UUID, OrderCancel(reason="r")),
        "orders",
        "cancel",
    ),
    ("POST", "/api/public/v1/orders/{order}/refund"): (
        ep_orders.build_refund_order,
        lambda: ep_orders.build_refund_order(DUMMY_UUID),
        "orders",
        "refund",
    ),
    ("GET", "/api/public/v1/chats"): (
        ep_chats.build_list_chats,
        ep_chats.build_list_chats,
        "chats",
        "list",
    ),
    ("POST", "/api/public/v1/chats/media"): (
        ep_chats.build_upload_chat_image,
        lambda: ep_chats.build_upload_chat_image(DUMMY_FILE),
        "chats",
        "upload_image",
    ),
    ("GET", "/api/public/v1/chats/{chat}"): (
        ep_chats.build_get_chat,
        lambda: ep_chats.build_get_chat(DUMMY_UUID),
        "chats",
        "get",
    ),
    ("GET", "/api/public/v1/chats/{chat}/messages"): (
        ep_chats.build_list_chat_messages,
        lambda: ep_chats.build_list_chat_messages(DUMMY_UUID),
        "chats",
        "list_messages",
    ),
    ("POST", "/api/public/v1/chats/{chat}/messages"): (
        ep_chats.build_send_chat_message,
        lambda: ep_chats.build_send_chat_message(
            DUMMY_UUID, ChatMessageCreate(text="hi")
        ),
        "chats",
        "send_message",
    ),
    ("POST", "/api/public/v1/chats/{chat}/read"): (
        ep_chats.build_mark_chat_read,
        lambda: ep_chats.build_mark_chat_read(DUMMY_UUID),
        "chats",
        "mark_read",
    ),
    ("GET", "/api/public/v1/analytics"): (
        ep_analytics.build_get_analytics,
        ep_analytics.build_get_analytics,
        "analytics",
        "get",
    ),
    ("GET", "/api/public/v1/analytics/metrics"): (
        ep_analytics.build_get_analytics_metrics,
        ep_analytics.build_get_analytics_metrics,
        "analytics",
        "metrics",
    ),
    ("GET", "/api/public/v1/webhook"): (
        ep_webhooks.build_get_webhook,
        ep_webhooks.build_get_webhook,
        "webhooks",
        "get",
    ),
    ("PUT", "/api/public/v1/webhook"): (
        ep_webhooks.build_put_webhook,
        lambda: ep_webhooks.build_put_webhook(
            WebhookEndpointPut(url="https://example.com/hook")
        ),
        "webhooks",
        "put",
    ),
    ("DELETE", "/api/public/v1/webhook"): (
        ep_webhooks.build_delete_webhook,
        ep_webhooks.build_delete_webhook,
        "webhooks",
        "delete",
    ),
    ("POST", "/api/public/v1/webhook/ping"): (
        ep_webhooks.build_ping_webhook,
        ep_webhooks.build_ping_webhook,
        "webhooks",
        "ping",
    ),
    ("GET", "/api/public/v1/webhook/deliveries"): (
        ep_webhooks.build_list_webhook_deliveries,
        ep_webhooks.build_list_webhook_deliveries,
        "webhooks",
        "list_deliveries",
    ),
    ("GET", "/api/public/v1/webhook/deliveries/{delivery}"): (
        ep_webhooks.build_get_webhook_delivery,
        lambda: ep_webhooks.build_get_webhook_delivery(DUMMY_UUID),
        "webhooks",
        "get_delivery",
    ),
    ("POST", "/api/public/v1/webhook/deliveries/{delivery}/redeliver"): (
        ep_webhooks.build_redeliver_webhook_delivery,
        lambda: ep_webhooks.build_redeliver_webhook_delivery(DUMMY_UUID),
        "webhooks",
        "redeliver",
    ),
}


def _template_to_regex(template: str) -> re.Pattern[str]:
    pattern = re.sub(r"\{[^}]+\}", r"[^/]+", re.escape(template).replace(r"\{", "{"))
    pattern = pattern.replace(r"\}", "}")
    pattern = re.sub(r"\{[^}]+\}", r"[^/]+", pattern)
    return re.compile(f"^{pattern}$")


def test_all_openapi_operations_match_sdk_contract() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    spec_paths = spec["paths"]
    assert len(spec_paths) == 39

    spec_ops: dict[tuple[str, str], dict[str, Any]] = {}
    for path, item in spec_paths.items():
        for method in ("get", "post", "put", "patch", "delete"):
            if method in item:
                spec_ops[(method.upper(), path)] = item[method]

    assert len(spec_ops) == 48
    assert set(OPERATION_REGISTRY) == set(spec_ops)

    sync_client = IziMarketClient("izp_contract_key")
    async_client = AsyncIziMarketClient("izp_contract_key")
    try:
        for (method, path_tmpl), op in sorted(spec_ops.items()):
            builder, invoke, resource_name, method_name = OPERATION_REGISTRY[
                (method, path_tmpl)
            ]
            req = invoke()
            full_path = f"{req.api_prefix}{req.path}"

            assert req.method == method, f"{method} {path_tmpl}: got {req.method}"
            assert _template_to_regex(path_tmpl).match(full_path), (
                f"{path_tmpl} did not match {full_path}"
            )

            expected_2xx = {
                int(code) for code in op["responses"] if code.startswith("2")
            }
            assert req.expected_statuses == frozenset(expected_2xx), (
                f"{method} {path_tmpl}: {req.expected_statuses} != {expected_2xx}"
            )

            if 204 in expected_2xx:
                assert req.response_kind is ResponseKind.EMPTY
            if "304" in op["responses"]:
                assert req.response_kind is ResponseKind.CONDITIONAL

            content_types = op.get("requestBody", {}).get("content", {})
            if "multipart/form-data" in content_types:
                assert req.files is not None and list(req.files) == ["file"]

            sig = inspect.signature(builder)
            if op.get("x-idempotent"):
                assert "idempotency_key" in sig.parameters, (
                    f"{method} {path_tmpl} missing idempotency_key"
                )
                if path_tmpl == "/api/public/v1/products/bulk-create":
                    assert (
                        sig.parameters["idempotency_key"].default
                        is inspect.Parameter.empty
                    )
                else:
                    assert sig.parameters["idempotency_key"].default is None
            else:
                assert "idempotency_key" not in sig.parameters

            # Verify sync, async, and raw client methods exist on the resource.
            for client in (sync_client, async_client):
                resource = getattr(client, resource_name)
                assert callable(getattr(resource, method_name))
                assert callable(getattr(resource.raw, method_name))
    finally:
        sync_client.close()
