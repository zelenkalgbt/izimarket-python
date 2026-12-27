# Resource API Reference

[← Documentation Index](README.md)

Reference for all **48 operations** across **39 paths** and **10 resource namespaces**.

Conventions across every namespace:

- `AsyncIziMarketClient` exposes identical signatures as `async def`.
- `client.<namespace>.raw.<method>(...)` (and `await async_client.<namespace>.raw.<method>(...)`) returns `ApiResponse[<Return>]`.
- Multipart upload methods accept `MultipartFile(filename, content, content_type=None)` and send it as form field `file`.
- **Shared authenticated errors** (`401 public_api_key_invalid`, `403 public_api_scope_missing`, `403 account_blocked`, `403 account_email_required` / `account_email_unverified`, `429 too_many_requests`, `503 site_maintenance`) are listed in [Errors, Headers, and Secrets](errors.md#shared-authenticated-errors).

## Contents

- [`client.key` (1 operation)](#clientkey-1-operation)
- [`client.account` (2 operations)](#clientaccount-2-operations)
- [`client.catalog` (2 operations)](#clientcatalog-2-operations)
- [`client.products` (17 operations)](#clientproducts-17-operations)
- [`client.media` (2 operations)](#clientmedia-2-operations)
- [`client.stock` (4 operations)](#clientstock-4-operations)
- [`client.orders` (5 operations)](#clientorders-5-operations)
- [`client.chats` (6 operations)](#clientchats-6-operations)
- [`client.analytics` (2 operations)](#clientanalytics-2-operations)
- [`client.webhooks` (7 operations)](#clientwebhooks-7-operations)

---

## `client.key` (1 operation)

API key ownership and permissions.

### `client.key.me`

```python
client.key.me() -> KeyOwner
```

- **Endpoint:** `GET /api/public/v1/me`
- **Scope:** any valid key
- **Idempotency:** read-only
- **Rate-limit bucket:** general (`X-RateLimit-*`)
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors) except `public_api_scope_missing`.

Returns owner identity (`user_id`, `username`) and metadata for the active API key (`id`, `name`, `prefix`, `scopes`, `expires_at`, `expired`, `last_used_at`, `last_used_ip`, `created_at`). Do not retry on `401`; issue a new key instead.

---

## `client.account` (2 operations)

Key owner's public seller profile and wallet balance.

### `client.account.get`

```python
client.account.get() -> Account
```

- **Endpoint:** `GET /api/public/v1/account`
- **Scope:** `account:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors).

Returns the public seller profile: `id` (matches `user_id` from `key.me()` and `seller_id` in webhooks), permanent `number` (`/users/{number}`), `username`, `custom_title`, `registered_at`, `avatar` (resized copies are `None` until built), `stats` (`products`, `sales`), and `rating` (`average`, `reviews_count`). Email, 2FA, roles, permissions, and sanctions are omitted.

### `client.account.balance`

```python
client.account.balance() -> Balance
```

- **Endpoint:** `GET /api/public/v1/balance`
- **Scope:** `balance:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors).

Returns wallet balances as `Money` objects in kopecks: `balance` (total), `held` (reserved by operations), `available` (`balance - held`), `spend_only` (subset of `available` restricted to purchases from top-ups/external payments), and `currency`. The public API does not expose payout or withdrawal endpoints.

---

## `client.catalog` (2 operations)

Open categories, subcategories, and listing field schemas.

### `client.catalog.tree`

```python
client.catalog.tree(*, accept_language: str | None = None) -> CatalogTree
```

- **Endpoint:** `GET /api/public/v1/catalog/tree`
- **Scope:** `catalog:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors).

Lists open categories and subcategories where listings can be created. Pass a subcategory `id` as `subcategory_id` when creating products, and fetch its field schema with `catalog.subcategory_schema(id)`.

Subcategory deal mechanics `type`:
- `unique` — unique item
- `stock` — auto-delivery from stock
- `currency` — currency (includes `unit_name`)
- `service` — service (`quantity` is the number of orders accepted; bought one at a time unless the subcategory raises `max_order_quantity`)

| Parameter | Wire Name | Location | Type | Default | Description |
| --- | --- | --- | --- | --- | --- |
| `accept_language` | `Accept-Language` | header | `str \| None` | `None` | Overrides client `accept_language` for category/subcategory names (`"ru"` or `"en"`). |

### `client.catalog.subcategory_schema`

```python
client.catalog.subcategory_schema(
    subcategory: int,
    *,
    if_none_match: str | None = None,
    accept_language: str | None = None,
) -> ConditionalResponse[SubcategorySchema]
```

- **Endpoint:** `GET /api/public/v1/catalog/subcategories/{subcategory}/schema`
- **Scope:** `catalog:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`, `ETag` (`200` and `304`), `Vary` (`200`)
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 subcategory_not_found` (`NotFoundError`).

Returns `version`, `subcategory` (including `showcase`), `settings` (price/quantity/order bounds, `verified_sellers_only`, `premoderation`, `delivery_hours`), and `fields`:

- `source: "seller"` fields belong in `ProductCreate.attrs` / `ProductUpdate.attrs` keyed by `key`. `select` expects an option `id` (`int`); `multiselect` expects a list of option `id`s. Options with `custom: true` accept custom text (up to 100 chars) in `attrs["<key>__custom"]`.
- `source: "delivery"` fields define stock unit and manual order delivery fields.
- `visible_if` and `hidden_if` control conditional visibility (referencing option `slug`s); `hidden_if` overrides `visible_if`. Hidden fields are optional and their values are discarded.
- `group_axis: true` marks the subcategory's single variant-switching axis (at most one per schema).
- `ETag` changes when the field schema or subcategory premoderation setting changes. Responses vary by `Accept-Language`.

| Parameter | Wire Name | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- | --- |
| `subcategory` | `subcategory` | path | `int` | required | `>= 1`; subcategory `id` from `catalog.tree()`. |
| `if_none_match` | `If-None-Match` | header | `str \| None` | `None` | Previous `ETag` to receive `304 Not Modified`. |
| `accept_language` | `Accept-Language` | header | `str \| None` | `None` | Overrides client `accept_language` (`"ru"` or `"en"`). |

---

## `client.products` (17 operations)

Product listings, bulk updates and creates, variant groups, pricing, and quantities. List multiple terms, regions, or denominations of one item as variants of one product.

### `client.products.list`

```python
client.products.list(
    *,
    page: int | None = None,
    status: ProductStatus | str | None = None,
    game: str | None = None,
    search: str | None = None,
    sort: ProductSort | str | None = None,
) -> ProductPage
```

- **Endpoint:** `GET /api/public/v1/products`
- **Scope:** `products:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `422 validation_failed` (`APIValidationError`).

Lists own products across all statuses, **40 per page** (no `total` count; paginate while `has_next_page` is `True`). Default sort is `fresh`. Stock units, delivery settings, and delivery content are omitted.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `page` | query | `int \| None` | `None` (server: `1`) | `1 .. 50000` |
| `status` | query | `ProductStatus \| str \| None` | `None` | `draft`, `pending`, `active`, `rejected`, `hidden` |
| `game` | query | `str \| None` | `None` | Category slug (`maxLength: 100`, `^[a-z0-9-]+$`) |
| `search` | query | `str \| None` | `None` | Title substring (`maxLength: 100`) |
| `sort` | query | `ProductSort \| str \| None` | `None` (server: `fresh`) | `fresh`, `oldest`, `price_desc`, `price_asc`, `sales`, `stock` |

### `client.products.create`

```python
client.products.create(
    body: ProductCreate,
    *,
    idempotency_key: str | None = None,
) -> ProductDetail
```

- **Endpoint:** `POST /api/public/v1/products`
- **Scope:** `products:write`
- **Idempotency:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write (`X-RateLimit-Write-*`)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `403 seller_not_verified`, `403 sales_restricted`, `409 drafts_limit_reached` (`limit`, `used`, `adding`), `409 seller_api_webhook_required`, `409 seller_site_required`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 product_variant_expected` (`VariantExpectedError`), `422 validation_failed`, `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 subcategory_not_available`, `422 image_not_available`, `422 too_many_images`, `422 stop_phrase_found`, `422 min_order_quantity_not_supported`, `422 public_api_idempotency_key_invalid`, `422 cs2_item_ambiguous`, `422 cs2_item_unknown`, `422 cs2_item_required`, `422 cs2_lot_not_showcase`.

Creates a listing or saves a draft (`draft=True`) using the website form validation pipeline (premoderation → `status: "pending"`, verified-only sections, price/quantity bounds, schema fields, stop phrases, CS2 showcase rules, and delivery mode checks).

- `price_minor` and `cost_minor` are integer rouble kopecks (`X-Currency` is ignored).
- `images` accepts up to 10 `UUID`s from `media.upload()` in display order (at least 1 required unless `draft=True` or a CS2 item is bound).
- `translations` must supply a title for every site language other than `locale` (unless `draft=True` or auto-named from a CS2 item).
- `parameters` defines buyer option groups (`radio`, `checkbox`) with surcharges and questions (`text`, `textarea`).
- `ProductDetail.warnings` can contain `VariantWarning` entries (`product_variant_suggested`, or `product_variant_expected` for drafts).
- If a domain is revoked or a sanction is applied between writing the listing and setting `delivery_mode`, the product may exist with manual delivery; inspect `products.list()` before retrying.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `body` | JSON body | `ProductCreate` | required | See [models.md](models.md#izimarketmodelsproducts). |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | `^[A-Za-z0-9_-]{8,120}$` |

### `client.products.bulk_update`

```python
client.products.bulk_update(body: ProductBulkUpdate) -> ProductBulkResult
```

- **Endpoint:** `POST /api/public/v1/products/bulk-update`
- **Scope:** `products:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write (weight `⌈n / 10⌉` or seller custom divisor)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `409 public_api_bulk_in_progress`, `422 validation_failed` (`items.<index>.<field>`).

Updates `price_minor`, `quantity`, and/or `min_order_quantity` on up to **100 products** (up to **500** for sellers with custom limits). Each item requires `id`, `version`, and at least one field to update, except items setting only `quantity=0`, which may omit `version` (updates quantity and version without repricing, bounds checks, or moderation; stock-managed products return `quantity_managed_by_stock`).

- Rows execute in separate transactions; per-row failures appear in `results[].error`.
- Rows without `ok: true/false` deserialize as `UnknownVariant`.
- Duplicate product IDs in a single batch (regardless of UUID casing) fail with `422`.
- Synchronous (~20–50 ms per row); configure `timeout=60.0` or higher.
- Not atomic: a `5xx` or dropped connection mid-batch leaves earlier rows committed. Resending is safe because already-updated rows return `stale_version`.
- Sellers with custom limits can execute up to **2 concurrent update batches**; additional batches return `409 public_api_bulk_in_progress` (`retry_after: 2`, write places consumed, zero rows modified).

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `body` | JSON body | `ProductBulkUpdate` | required | `items`: 1–100 (or custom up to 500) `ProductBulkUpdateItem` entries. |

### `client.products.bulk_create`

```python
client.products.bulk_create(
    body: ProductBulkCreate,
    *,
    idempotency_key: str,
) -> ProductBulkCreateResult
```

- **Endpoint:** `POST /api/public/v1/products/bulk-create`
- **Scope:** `products:write`
- **Idempotency:** **required** (`Idempotency-Key`)
- **Rate-limit bucket:** general + write (weight `⌈n / 10⌉`, divisor fixed at `10`)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `409 public_api_bulk_in_progress`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 validation_failed` (`items`, `items.<index>.client_ref`, `idempotency_key`), `422 public_api_idempotency_key_invalid`, `429 public_api_bulk_queue_full` (`retry_after: 60`; batch not started, write place spent, idempotency key remains unused).

Creates up to **50 products** sequentially. Each item mirrors `ProductCreate` plus optional `client_ref` (`1–100` chars, unique within batch, echoed on the outcome row).

- Missing `idempotency_key` returns `422 validation_failed` under `idempotency_key` without creating items.
- Any `200` response (including responses with per-item failures) consumes the `Idempotency-Key`.
- Items not started within **5 seconds** of request start, and items after a failed item, return `error.code == "public_api_bulk_item_not_processed"`; resend them in a new batch with a new key.
- An `ok: false` row that contains an `id` was already written — do not resend it; inspect it with `products.get(id)`.
- Send batches one at a time per seller; concurrent batches return `409 public_api_bulk_in_progress` (`retry_after: 2`).
- Recommended ceiling for large imports: 8 batches of 50 per minute.
- Does not emit `product.status_changed` webhooks; followers receive one batched notification per day; AI moderation runs on a dedicated queue.
- Earlier rows in a batch are checked against subsequent rows for variant axis conflicts (`product_variant_expected` sets `add_variant.product_id` to the item created earlier in the batch).

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `body` | JSON body | `ProductBulkCreate` | required | `items`: 1–50 `ProductBulkCreateItem` entries. |
| `idempotency_key` | header `Idempotency-Key` | `str` | required | `^[A-Za-z0-9_-]{8,120}$` |

### `client.products.create_group`

```python
client.products.create_group(
    body: ProductGroupWrite,
    *,
    idempotency_key: str | None = None,
) -> ProductGroup
```

- **Endpoint:** `POST /api/public/v1/products/groups`
- **Scope:** `products:write`
- **Idempotency:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`, `409 product_already_grouped`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 validation_failed`, `422 product_group_mixed`, `422 product_group_axis_missing`, `422 product_group_axis_value_missing`, `422 product_group_axis_taken`, `422 public_api_idempotency_key_invalid`.

Groups **2 to 50** own non-deleted products in the same subcategory differing by the subcategory's `group_axis: true` field. Price, stock, moderation, orders, version, and status remain independent per product.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `body` | JSON body | `ProductGroupWrite` | required | `product_ids`: 2–50 unique UUIDs. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | `^[A-Za-z0-9_-]{8,120}$` |

### `client.products.get_group`

```python
client.products.get_group(group: UUID) -> ProductGroup
```

- **Endpoint:** `GET /api/public/v1/products/groups/{group}`
- **Scope:** `products:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_group_not_found` (missing, foreign, or disbanded).

Returns a product group with axis metadata and members ordered by axis option order.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `group` | path | `UUID` | required | Group `id` from `create_group()` or `Product.group_id`. |

### `client.products.replace_group`

```python
client.products.replace_group(group: UUID, body: ProductGroupWrite) -> ProductGroup
```

- **Endpoint:** `PUT /api/public/v1/products/groups/{group}`
- **Scope:** `products:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`, `404 product_group_not_found`, `409 product_already_grouped`, `422 validation_failed`, `422 product_group_mixed`, `422 product_group_axis_missing`, `422 product_group_axis_value_missing`, `422 product_group_axis_taken`.

Replaces the entire member set of the group (omitted products leave the group). Current members of this group do not trigger `product_already_grouped`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `group` | path | `UUID` | required | Group UUID. |
| `body` | JSON body | `ProductGroupWrite` | required | 2–50 unique UUIDs. |

### `client.products.disband_group`

```python
client.products.disband_group(group: UUID) -> None
```

- **Endpoint:** `DELETE /api/public/v1/products/groups/{group}`
- **Scope:** `products:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_group_not_found`.

Disbands the group while keeping all member products intact (`204 No Content`). Groups also disband automatically when deletions or subcategory moves leave fewer than 2 products.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `group` | path | `UUID` | required | Group UUID. |

### `client.products.get`

```python
client.products.get(product: UUID) -> ProductDetail
```

- **Endpoint:** `GET /api/public/v1/products/{product}`
- **Scope:** `products:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`.

Returns full product details: list fields plus `listed_price`, texts, `translations`, `subcategory`, `attrs`, `parameters`, `images`, visibility flags (`hidden_by_verification`, `hidden_by_sales_restriction`, `hidden_by_telegram_requirement`), `url`, and `cs2`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |

### `client.products.update`

```python
client.products.update(product: UUID, body: ProductUpdate) -> ProductDetail
```

- **Endpoint:** `PATCH /api/public/v1/products/{product}`
- **Scope:** `products:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `403 seller_not_verified`, `404 product_not_found`, `409 stale_version` (`StaleVersionError`), `409 seller_api_webhook_required`, `409 seller_site_required`, `409 delivery_mode_conflict`, `422 validation_failed`, `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 subcategory_not_available`, `422 image_not_available`, `422 too_many_images`, `422 stop_phrase_found`, `422 quantity_managed_by_stock`, `422 min_order_quantity_not_supported`.

Partially updates a product using optimistic locking (`version` required). Omitted fields remain unchanged.

- Do not pass `None` to optional non-nullable fields (for example `title=None`), which sends JSON `null` and fails validation. Leave them unset instead.
- `images` accepts `ProductImagesUpdate(keep=[...], add=[...], order=[...])`.
- Price and quantity edits on `active` products apply without moderation.
- `parameters` replaces the entire parameter set (preserve existing `id`s to edit in place; omitted entries are deleted). Structural edits trigger moderation; editing only `price_delta_minor` counts as a price edit without moderation.
- `min_order_quantity=None` clears the custom minimum without incrementing `version` or triggering moderation.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `body` | JSON body | `ProductUpdate` | required | Partial update payload with required `version`. |

### `client.products.delete`

```python
client.products.delete(product: UUID) -> None
```

- **Endpoint:** `DELETE /api/public/v1/products/{product}`
- **Scope:** `products:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`.

Deletes a product from your catalog and storefront (`204 No Content`). Existing orders continue unaffected. Repeating returns `404 product_not_found`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |

### `client.products.add_variant`

```python
client.products.add_variant(
    product: UUID,
    body: ProductVariantCreate,
    *,
    idempotency_key: str | None = None,
) -> ProductDetail
```

- **Endpoint:** `POST /api/public/v1/products/{product}/variants`
- **Scope:** `products:write`
- **Idempotency:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`, `409 product_state_invalid` (`hidden`, `rejected`, or deleted; `product_status` in `details`), `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 product_group_axis_taken`, `422 product_group_axis_missing`, `422 product_group_axis_value_missing`, `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 min_order_quantity_not_supported`, `422 validation_failed`, `422 public_api_idempotency_key_invalid`.

Creates a variant product with its own axis `value`, `price_minor`, `quantity`, and optional `cost_minor` / `min_order_quantity`. Copies texts, translations, attributes, and images from the parent product; copies `parameters` with fresh `id`s returned in the response. Stock and delivery settings stay independent.

- Joins the parent's group (creating a group when none exists) and sets `group_id`.
- Inherits parent status (`active` → `active`, `pending` → `pending`, `draft` → `draft`).
- Returns `422 validation_failed` on `price_minor` if the cheapest or highest parameter combination exits subcategory bounds.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Parent product UUID (`add_variant.product_id`). |
| `body` | JSON body | `ProductVariantCreate` | required | Variant axis value, price, quantity, optional cost and min order. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | `^[A-Za-z0-9_-]{8,120}$` |

### `client.products.copy_variant_texts`

```python
client.products.copy_variant_texts(
    product: UUID,
    body: VariantTextsCopy | None = None,
) -> VariantTextsResult
```

- **Endpoint:** `POST /api/public/v1/products/{product}/variants/texts`
- **Scope:** `products:write`
- **Idempotency:** safe to repeat (unchanged siblings are skipped)
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`, `404 product_group_not_found` (product is not grouped), `422 validation_failed`.

Copies `title`, `description`, and `translations` from `product` to every sibling in its group. Does not copy images, price, quantity, or attributes. Each sibling runs as an independent edit (stop phrases, premoderation, auto-translation, version check). Matching siblings return `outcome: "unchanged"`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Source product UUID inside a group. |
| `body` | JSON body | `VariantTextsCopy \| None` | `None` | Optional `versions` list (up to 50 `{id, version}` entries) for optimistic locking. |

### `client.products.publish`

```python
client.products.publish(
    product: UUID,
    body: ProductPublish | None = None,
) -> ProductDetail
```

- **Endpoint:** `POST /api/public/v1/products/{product}/publish`
- **Scope:** `products:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `403 seller_not_verified`, `403 sales_restricted`, `404 product_not_found`, `409 product_state_invalid` (`product_status` in `details`), `409 stale_version`, `422 product_variant_expected` (`VariantExpectedError`), `422 validation_failed`, `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 subcategory_not_available`.

Publishes a `draft` or `hidden` product (routes to moderation or directly `active` according to subcategory settings; unedited `hidden` products return directly to `active`).

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `body` | JSON body | `ProductPublish \| None` | `None` | Optional `ProductPublish(locale="ru" \| "en")`. |

### `client.products.unpublish`

```python
client.products.unpublish(product: UUID) -> ProductDetail
```

- **Endpoint:** `POST /api/public/v1/products/{product}/unpublish`
- **Scope:** `products:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`, `409 product_state_invalid` (`draft` or `rejected`), `409 drafts_limit_reached` (when moving `pending` → `draft`).

Takes a product off sale: `active` → `hidden`; `pending` → `draft`; already `hidden` responds identically. Re-publish with `products.publish(product)`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |

### `client.products.set_price`

```python
client.products.set_price(product: UUID, body: ProductPrice) -> ProductDetail
```

- **Endpoint:** `PUT /api/public/v1/products/{product}/price`
- **Scope:** `products:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `403 seller_not_verified`, `404 product_not_found`, `409 stale_version`, `422 validation_failed`, `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 subcategory_not_available`.

Sets `listed_price` (`price_minor`, integer kopecks; `price` is the buyer-facing amount). Requires `version` for optimistic locking.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `body` | JSON body | `ProductPrice` | required | `version >= 1`, `price_minor` in `0 .. 10^11`. |

### `client.products.set_quantity`

```python
client.products.set_quantity(product: UUID, body: ProductQuantity) -> ProductDetail
```

- **Endpoint:** `PUT /api/public/v1/products/{product}/quantity`
- **Scope:** `products:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `403 seller_not_verified`, `404 product_not_found`, `409 stale_version`, `422 validation_failed`, `422 quantity_managed_by_stock`, `422 subcategory_not_available`.

Sets available quantity (for `service` subcategories, the maximum concurrent orders accepted). Auto-delivery stock products must be updated via `client.stock` (`422 quantity_managed_by_stock`).

- `quantity=0` keeps the product `active`, blocks purchases, removes it from feed/search, and emits `product.stock.depleted`. Allowed regardless of `min_listing_quantity`; skips repricing, bounds checks, and moderation. `version` may be omitted only when `quantity=0` (server retries once internally on concurrent purchase).
- Cancelling a paid undelivered order restores its quantity, returning a `quantity=0` product to sale and emitting `product.stock.replenished`. Cancel open orders before setting `quantity=0` (or unpublishing) to halt sales.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `body` | JSON body | `ProductQuantity` | required | `quantity` in `0 .. 100000`, `version` optional only when `quantity=0`. |

---

## `client.media` (2 operations)

Product image uploads and processing status.

### `client.media.upload`

```python
client.media.upload(
    file: MultipartFile,
    *,
    idempotency_key: str | None = None,
) -> ImageUpload
```

- **Endpoint:** `POST /api/public/v1/media`
- **Scope:** `products:write`
- **Idempotency:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed` (`429` may omit `X-RateLimit-*`; `503` may return no headers)
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 validation_failed`, `422 unsupported_image`, `422 image_too_large`, `422 image_too_many_pixels`, `422 animated_image_not_allowed`, `422 public_api_idempotency_key_invalid`, `429 upload_quota_exceeded` (`data.retry_after` is `None` if file exceeds the full quota), `503 storage_unavailable` (`IziMarketAPIError`, not `MaintenanceError`).

Uploads a still **JPEG, PNG, or WebP** image up to **10 MB** as `multipart/form-data` (field `file`). Pass the returned `id` in `ProductCreate.images` or `ProductUpdate.images.add`. Unused uploads expire at `expires_at`. Images with `status: "pending"` can already be attached while resized copies build.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `file` | multipart `file` | `MultipartFile` | required | `MultipartFile(filename, content, content_type=None)` |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | `^[A-Za-z0-9_-]{8,120}$` |

### `client.media.get`

```python
client.media.get(upload: UUID) -> ImageUpload
```

- **Endpoint:** `GET /api/public/v1/media/{upload}`
- **Scope:** `products:write`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 upload_not_found`.

Returns metadata and processing status (for example, to poll until `status == "ready"`) for an upload owned by this seller.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `upload` | path | `UUID` | required | Upload `id` returned by `media.upload()`. |

---

## `client.stock` (4 operations)

Auto-delivery stock units for `stock` and `unique` products.

### `client.stock.list`

```python
client.stock.list(
    product: UUID,
    *,
    status: StockUnitStatus | str | None = None,
    page: int | None = None,
    per_page: int | None = None,
    q: str | None = None,
) -> StockPage
```

- **Endpoint:** `GET /api/public/v1/products/{product}/stock`
- **Scope:** `stock:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`, `422 validation_failed`.

Lists stock units newest first. `available` units include full `content` and `fields`; `sold` and `replaced` units are masked. `available` matches `Product.quantity`; `sold` counts both delivered and dispute-replaced units.

- `StockPage` omits `current_page`; use `izimarket.pagination.iter_stateless_pages` / `iter_stateless_items` (or async counterparts).
- `q` searches available units case-insensitively, requires `status="available"`, and travels in the URL query string (recorded in server access logs).

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `status` | query | `StockUnitStatus \| str \| None` | `None` | `available`, `sold`, `replaced` |
| `page` | query | `int \| None` | `None` (server: `1`) | `>= 1` |
| `per_page` | query | `int \| None` | `None` (server: `50`) | `1 .. 200` |
| `q` | query | `str \| None` | `None` | `maxLength: 200`; requires `status="available"` |

### `client.stock.add`

```python
client.stock.add(
    product: UUID,
    body: StockAdd,
    *,
    idempotency_key: str | None = None,
) -> StockAdded
```

- **Endpoint:** `POST /api/public/v1/products/{product}/stock`
- **Scope:** `stock:write`
- **Idempotency:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`, `409 delivery_mode_conflict`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 stock_items_invalid` (`data.lines`), `422 stock_limit_exceeded` (`limit`, `available`), `422 stock_not_supported`, `422 validation_failed`, `422 public_api_idempotency_key_invalid`.

Appends up to **1,000 stock units** (request body limit **8 MiB**). Each entry is a string (for example `"login:password"`) or a dict keyed by delivery schema `key`s. `delimiter` splits strings into fields (server default `":"`, max 4 chars; `"tab"` selects tab).

- `on_invalid="reject"` (default): any invalid item rejects the entire batch with `422 stock_items_invalid` and per-line reasons in `data.lines`.
- `on_invalid="skip"`: valid units are saved and rejected items appear in `StockAdded.rejected`.
- Units are masked in the Developer portal request log and omitted from webhooks.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `body` | JSON body | `StockAdd` | required | `items`, optional `delimiter`, optional `on_invalid`. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | `^[A-Za-z0-9_-]{8,120}$` |

### `client.stock.bulk_delete`

```python
client.stock.bulk_delete(product: UUID, body: StockSelection) -> StockDeleted
```

- **Endpoint:** `POST /api/public/v1/products/{product}/stock/bulk-delete`
- **Scope:** `stock:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`, `422 validation_failed`.

Deletes available units by explicit `ids` (1–1,000 integer IDs) or by `all=True` (optionally filtered by `q`). Combining `ids` with `all` or `q` returns `422 validation_failed`. Units that could not be deleted (delivered, foreign, or non-matching `q`) are counted in `skipped`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `body` | JSON body | `StockSelection` | required | Either `ids=[...]` or `all=True` (with optional `q`). |

### `client.stock.delete_item`

```python
client.stock.delete_item(product: UUID, item: int) -> None
```

- **Endpoint:** `DELETE /api/public/v1/products/{product}/stock/{item}`
- **Scope:** `stock:write`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 product_not_found`, `404 stock_item_not_found`, `409 stock_item_not_available`.

Deletes one available stock unit (`204 No Content`) and decrements `Product.quantity`. Delivered units return `409 stock_item_not_available`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `item` | path | `int` | required | Stock unit integer `id` (`>= 1`). |

---

## `client.orders` (5 operations)

Incoming buyer orders (sales), delivery, cancellation, and dispute refunds. Buyer-side purchases made by the key owner are not exposed.

### `client.orders.list`

```python
client.orders.list(
    *,
    status: OrderStatus | str | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    product_id: UUID | None = None,
    updated_since: datetime | None = None,
    cursor: str | None = None,
    limit: int | None = None,
) -> OrderPage
```

- **Endpoint:** `GET /api/public/v1/orders`
- **Scope:** `orders:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `422 validation_failed`.

Lists own sales using cursor pagination. Without `updated_since`, sorts newest first by creation time; with `updated_since`, sorts ascending by `updated_at`. Delivered content, notes, delivery fields, buyer email, and buyer IP are omitted.

For incremental polling: persist the highest `updated_at` seen, start the next poll at `updated_at - 1 minute`, and deduplicate by `(order.id, order.updated_at)`. An invalid cursor or cursor from a different query resets to the first page.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `status` | query | `OrderStatus \| str \| None` | `None` | `paid`, `delivered`, `disputed`, `completed`, `cancelled`, `refunded` |
| `created_from` | query | `datetime \| None` | `None` | Inclusive lower bound on creation time (date-only = UTC midnight) |
| `created_to` | query | `datetime \| None` | `None` | Exclusive upper bound on creation time (after `created_from`) |
| `product_id` | query | `UUID \| None` | `None` | Filter by product UUID |
| `updated_since` | query | `datetime \| None` | `None` | Inclusive lower bound on `updated_at`; switches sort to ascending `updated_at` |
| `cursor` | query | `str \| None` | `None` | `next_cursor` from previous page (`maxLength: 255`) |
| `limit` | query | `int \| None` | `None` (server: `20`) | `1 .. 50` |

### `client.orders.get`

```python
client.orders.get(order: UUID) -> Order
```

- **Endpoint:** `GET /api/public/v1/orders/{order}`
- **Scope:** `orders:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 order_not_found`.

Fetches one own sale. Missing orders, foreign orders, and the key owner's own purchases all return `404 order_not_found`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `order` | path | `UUID` | required | Order UUID. |

### `client.orders.deliver`

```python
client.orders.deliver(order: UUID, body: OrderDeliver) -> Order
```

- **Endpoint:** `POST /api/public/v1/orders/{order}/deliver`
- **Scope:** `orders:write`
- **Idempotency:** safe to repeat (subsequent calls return `409 order_state_invalid`)
- **Rate-limit bucket:** general + **orders** (`X-RateLimit-Orders-*`, 60/min shared with `cancel` and `refund`)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Orders-*`, `X-Log-Id` (`rate_limit.orders` is optional)
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 order_not_found`, `409 order_state_invalid` (`current_status`, `awaiting`), `422 validation_failed` (`fields.<key>`).

Moves an order from `paid` → `delivered`, starts buyer confirmation and dispute windows, and emits `order.delivered`. No balance moves on delivery. Delivered content is immutable (replacements occur only inside a dispute on the website). `content` and `fields` are masked in the request log.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `order` | path | `UUID` | required | Order UUID. |
| `body` | JSON body | `OrderDeliver` | required | At least one of `content` (`maxLength: 2000`) or `fields` (`dict[str, str \| None]`), plus optional `reveal_required`. |

### `client.orders.cancel`

```python
client.orders.cancel(order: UUID, body: OrderCancel) -> Order
```

- **Endpoint:** `POST /api/public/v1/orders/{order}/cancel`
- **Scope:** `orders:cancel` (separate from `orders:write`)
- **Idempotency:** safe to repeat (refunds once; subsequent calls return `409 order_state_invalid`)
- **Rate-limit bucket:** general + **orders** (`X-RateLimit-Orders-*`)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Orders-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 order_not_found`, `409 order_state_invalid` (`current_status`, `awaiting`), `422 cancel_reason_required`, `422 validation_failed`, `422 stop_phrase_found`.

Cancels a `paid` order before delivery: transitions to `cancelled`, refunds the buyer once, restores order quantity to the product, posts `reason` to the order chat as the seller, and emits `order.refunded` with `change.actor = "seller"`.

- `reason` is validated before checking order state (`3–500` chars after trim; chat link and stop-phrase rules apply; `ref` and `utm_*` parameters are stripped from own links; masked in request log).
- Restoring quantity returns a `quantity=0` product to sale and emits `product.stock.replenished`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `order` | path | `UUID` | required | Order UUID. |
| `body` | JSON body | `OrderCancel` | required | `reason: str` (3–500 chars after trim). |

### `client.orders.refund`

```python
client.orders.refund(order: UUID) -> Order
```

- **Endpoint:** `POST /api/public/v1/orders/{order}/refund`
- **Scope:** `orders:refund`
- **Idempotency:** safe to repeat (refunds once; subsequent calls return `409 order_state_invalid` with `current_status="refunded"`)
- **Rate-limit bucket:** general + **orders** (`X-RateLimit-Orders-*`)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Orders-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 order_not_found`, `409 order_state_invalid` (`current_status`, `awaiting`).

Issues a full refund in an open dispute (`disputed` → `refunded`): returns the full amount to the buyer with zero commission, closes the dispute, leaves product quantity unchanged, and emits `order.refunded` with `change.actor = "seller"`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `order` | path | `UUID` | required | Disputed order UUID. |

---

## `client.chats` (6 operations)

Direct dialogs and order chats. Creating new dialogs, sending "Arbiter only" messages, attaching products, and editing or deleting messages are not exposed in the public API.

### `client.chats.list`

```python
client.chats.list(
    *,
    type: ChatTypeFilter | str | None = None,
    unread_only: bool | None = None,
    order_id: UUID | None = None,
    cursor: str | None = None,
    limit: int | None = None,
) -> ChatPage
```

- **Endpoint:** `GET /api/public/v1/chats`
- **Scope:** `chats:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `422 validation_failed`.

Lists direct dialogs and order chats newest first by `last_message_at`. Support tickets and self chats are omitted. An order chat without messages appears only when `type="order"`. Immediately after `order.created`, filtering by `order_id` can briefly return empty.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `type` | query | `ChatTypeFilter \| str \| None` | `None` (server: `all`) | `direct`, `order`, `all` |
| `unread_only` | query | `bool \| None` | `None` | Return only chats with unread messages |
| `order_id` | query | `UUID \| None` | `None` | Return the chat for this order (ignores `cursor`) |
| `cursor` | query | `str \| None` | `None` | `next_cursor` from previous page (`maxLength: 255`) |
| `limit` | query | `int \| None` | `None` (server: `20`) | `1 .. 50` |

### `client.chats.upload_image`

```python
client.chats.upload_image(
    file: MultipartFile,
    *,
    idempotency_key: str | None = None,
) -> ImageUpload
```

- **Endpoint:** `POST /api/public/v1/chats/media`
- **Scope:** `chats:write`
- **Idempotency:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write (+ chat image quota: 100 uploads / 200 MB per sliding 24h)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `409 chat_images_not_allowed`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 validation_failed`, `422 unsupported_image`, `422 image_too_large`, `422 image_too_many_pixels`, `422 animated_image_not_allowed`, `422 public_api_idempotency_key_invalid`, `429 upload_quota_exceeded`, `503 storage_unavailable`.

Uploads a still image (JPEG, PNG, or WebP, up to 10 MB) for an **order chat** reply. Stored privately with short-lived signed URLs; unused uploads expire at `expires_at`. Product images from `media.upload()` return `422 upload_kind_mismatch` in chats.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `file` | multipart `file` | `MultipartFile` | required | `MultipartFile(filename, content, content_type=None)` |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | `^[A-Za-z0-9_-]{8,120}$` |

### `client.chats.get`

```python
client.chats.get(chat: UUID) -> ChatDetail
```

- **Endpoint:** `GET /api/public/v1/chats/{chat}`
- **Scope:** `chats:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 conversation_not_found`.

Returns chat summary and write permissions: `can_write`, `write_blocked_reason`, `can_send_images`, and `images_blocked_reason`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `chat` | path | `UUID` | required | Chat UUID. |

### `client.chats.list_messages`

```python
client.chats.list_messages(
    chat: UUID,
    *,
    after_seq: int | None = None,
    cursor: str | None = None,
    limit: int | None = None,
) -> ChatMessagePage
```

- **Endpoint:** `GET /api/public/v1/chats/{chat}/messages`
- **Scope:** `chats:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 conversation_not_found`, `422 validation_failed`.

Returns messages ordered by `seq` ascending:

- Without `after_seq`: returns the latest `limit` messages; `next_cursor` pages backward to older messages.
- With `after_seq`: returns messages with `seq > after_seq`; `next_cursor` pages forward.

Messages hidden by staff or AI are omitted (producing gaps in `seq`). Deleted messages carry no text. Counterpart "Arbiter only" messages return placeholders with `withheld=True`. Image URLs are short-lived signed URLs; do not persist them.

Typical bot flow: receive `message.created` webhook → `list_messages(chat_id, after_seq=last_seq)` → `send_message(...)` → `mark_read(...)`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `chat` | path | `UUID` | required | Chat UUID. |
| `after_seq` | query | `int \| None` | `None` | `0 .. 2147483647`; switches to forward sync |
| `cursor` | query | `str \| None` | `None` | `next_cursor` from the same mode (`maxLength: 255`) |
| `limit` | query | `int \| None` | `None` (server: `50`) | `1 .. 100` |

### `client.chats.send_message`

```python
client.chats.send_message(
    chat: UUID,
    body: ChatMessageCreate,
    *,
    idempotency_key: str | None = None,
) -> ChatMessage
```

- **Endpoint:** `POST /api/public/v1/chats/{chat}/messages`
- **Scope:** `chats:write`
- **Idempotency:** optional (`Idempotency-Key` for 24h; `body.client_message_id` permanently)
- **Rate-limit bucket:** general + write (+ chat limits: 30/min & 2,000/day per account; 10/min & 200/day per chat)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `403 user_blocked`, `403 blocked_by_user`, `404 conversation_not_found`, `404 upload_not_found`, `409 conversation_read_only` (order closed >72h ago), `409 direct_reply_awaited`, `409 chat_images_not_allowed`, `409 message_idempotency_conflict`, `409 upload_already_claimed`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 validation_failed`, `422 stop_phrase_found`, `422 upload_kind_mismatch`, `422 public_api_idempotency_key_invalid`.

Sends a reply in an existing chat with website rules enforced (stop phrases, link rules, tracking parameter stripping, block list, 5-messages-before-reply limit in direct dialogs, 72-hour post-closure window, AI moderation). Own replies do not emit a `message.created` webhook. Text and images are masked in the request log.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `chat` | path | `UUID` | required | Chat UUID. |
| `body` | JSON body | `ChatMessageCreate` | required | `text` (max 4000), `images` (order chats only, 1 `U+FFFC` per image), `reply_to_id`, `client_message_id`. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | `^[A-Za-z0-9_-]{8,120}$` |

### `client.chats.mark_read`

```python
client.chats.mark_read(
    chat: UUID,
    body: ChatRead | None = None,
) -> ChatReadMarker
```

- **Endpoint:** `POST /api/public/v1/chats/{chat}/read`
- **Scope:** `chats:write`
- **Idempotency:** safe to repeat (monotonically advances read pointer)
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 conversation_not_found`, `422 validation_failed`.

Advances `last_read_seq` up to `body.seq`, or up to the latest message when `body` is omitted. Never moves backwards or past the last message. Cancels queued delayed email/Telegram notifications for earlier messages. Sending a message also advances your read mark.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `chat` | path | `UUID` | required | Chat UUID. |
| `body` | JSON body | `ChatRead \| None` | `None` | Optional `ChatRead(seq=...)` (`0 .. 2147483647`). |

---

## `client.analytics` (2 operations)

Seller analytics report matching the website dashboard (with money returned as `Money` objects in kopecks).

### `client.analytics.get`

```python
client.analytics.get(
    *,
    from_date: date | None = None,
    to: date | None = None,
    metrics: str | None = None,
    sections: str | None = None,
) -> Analytics
```

- **Endpoint:** `GET /api/public/v1/analytics`
- **Scope:** `analytics:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `422 validation_failed`.

Returns requested `metrics` for `[from, to]` and for the immediately preceding span of equal length (`previous`), plus optional `sections` (`days`, `top_products`).

Metric keys (**24 total** across 4 groups; also returned by `analytics.metrics()`):
- **money:** `earned`, `commission`, `turnover`, `average_check`, `cost`, `losses`, `profit`, `margin`, `cost_coverage`, `withdrawal_fees`, `net_profit`
- **deals:** `sales`, `orders`, `cancelled`, `refunded`
- **quality:** `disputes`, `dispute_rate`, `refund_rate`, `rating`
- **audience:** `views`, `conversion`, `impressions`, `clicks`, `ctr`

| Parameter | Wire Name | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- | --- |
| `from_date` | `from` | query | `date \| None` | `None` | First day inclusive (`YYYY-MM-DD`); defaults to 30 days before `to` |
| `to` | `to` | query | `date \| None` | `None` | Last day inclusive (`YYYY-MM-DD`); defaults to today; cannot be in the future |
| `metrics` | `metrics` | query | `str \| None` | `None` | Comma-separated metric keys (`maxLength: 1000`); omit for all |
| `sections` | `sections` | query | `str \| None` | `None` | Comma-separated `days`, `top_products` (`maxLength: 200`); omit for all; `""` for none |

### `client.analytics.metrics`

```python
client.analytics.metrics(*, accept_language: str | None = None) -> AnalyticsCatalog
```

- **Endpoint:** `GET /api/public/v1/analytics/metrics`
- **Scope:** `analytics:read`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors).

Returns localized descriptors for all supported `metrics`, `sections`, and period limits (`default_days: 30`, `max_days: 365`).

| Parameter | Wire Name | Location | Type | Default | Description |
| --- | --- | --- | --- | --- | --- |
| `accept_language` | `Accept-Language` | header | `str \| None` | `None` | Overrides client `accept_language` (`"ru"` or `"en"`). |

---

## `client.webhooks` (7 operations)

Webhook endpoint configuration, connectivity ping, delivery log, and redelivery.

### `client.webhooks.get`

```python
client.webhooks.get() -> WebhookEndpoint
```

- **Endpoint:** `GET /api/public/v1/webhook`
- **Scope:** `webhooks`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 webhook_endpoint_not_found`.

Returns the seller's single webhook endpoint configuration. An empty `events` list delivers all catalog event types. `disabled_reason == "failing"` indicates automatic disabling after 3 consecutive days of failures; re-enable with `webhooks.put(...)`.

### `client.webhooks.put`

```python
client.webhooks.put(body: WebhookEndpointPut) -> WebhookEndpoint
```

- **Endpoint:** `PUT /api/public/v1/webhook`
- **Scope:** `webhooks`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write (+ maximum 10 URL changes per 24h)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `422 webhook_url_not_public`, `422 validation_failed`, `429 webhook_url_change_limit` (`retry_after`).

Full replacement: omitted fields reset to server defaults (`events`: all, `enabled`: `True`). Clears `disabled_reason` and `failing_since`.

URL rules:
- `https://` with hostname (no credentials, no `#fragment`, `maxLength: 2048`).
- Port must be `443` or `1024–65535`.
- Every resolved address must be a **public IPv4 address** (checked on save and before every delivery). IPv6-only hosts cannot receive deliveries.
- URL changes are limited to **10 per 24 hours** (shared with the Developer portal); changing only `events` or `enabled` does not count.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `body` | JSON body | `WebhookEndpointPut` | required | `url: str`, optional `events`, optional `enabled`. |

### `client.webhooks.delete`

```python
client.webhooks.delete() -> None
```

- **Endpoint:** `DELETE /api/public/v1/webhook`
- **Scope:** `webhooks`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 webhook_endpoint_not_found`.

Deletes the webhook endpoint (`204 No Content`) and cancels pending and future deliveries.

### `client.webhooks.ping`

```python
client.webhooks.ping() -> PingResult
```

- **Endpoint:** `POST /api/public/v1/webhook/ping`
- **Scope:** `webhooks`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write (+ maximum 6/min and 100/day per seller)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 webhook_endpoint_not_found`, `409 webhook_signing_key_missing` (issue an `izs_…` key in Developer portal → Webhooks).

Sends a signed `ping` event to the configured endpoint (even if disabled) with a **10-second** timeout. Valid calls always return `200`; inspect `PingResult.delivered`, `response_status`, and `failure`. Not logged in deliveries and not retried.

### `client.webhooks.list_deliveries`

```python
client.webhooks.list_deliveries(
    *,
    status: WebhookDeliveryStatus | str | None = None,
    type: WebhookEventType | str | None = None,
    page: int | None = None,
) -> WebhookDeliveryPage
```

- **Endpoint:** `GET /api/public/v1/webhook/deliveries`
- **Scope:** `webhooks`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `422 validation_failed`.

Lists webhook deliveries newest first, **50 per page**. Events and deliveries are retained for **90 days**; receiver response bodies for **30 days**. Failed deliveries retry **8 times over approximately 3 days** before reaching `dead`.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `status` | query | `WebhookDeliveryStatus \| str \| None` | `None` | `pending`, `sent`, `delivered`, `failed`, `dead` |
| `type` | query | `WebhookEventType \| str \| None` | `None` | Any of the 23 event types ([Webhook Event Types](helpers.md#webhook-event-types)) |
| `page` | query | `int \| None` | `None` (server: `1`) | `1 .. 50000` |

### `client.webhooks.get_delivery`

```python
client.webhooks.get_delivery(delivery: UUID) -> WebhookDeliveryDetail
```

- **Endpoint:** `GET /api/public/v1/webhook/deliveries/{delivery}`
- **Scope:** `webhooks`
- **Idempotency:** read-only
- **Rate-limit bucket:** general
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 webhook_delivery_not_found`.

Returns the delivery summary, full event envelope (`id`, `type`, `api_version`, `occurred_at`, `data`), and attempt records (status, latency, failure reason, outcome, and up to 1 KB of response body — `"***"` for `order.delivery_requested`).

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `delivery` | path | `UUID` | required | Delivery UUID from `list_deliveries()`. |

### `client.webhooks.redeliver`

```python
client.webhooks.redeliver(delivery: UUID) -> WebhookDelivery
```

- **Endpoint:** `POST /api/public/v1/webhook/deliveries/{delivery}/redeliver`
- **Scope:** `webhooks`
- **Idempotency:** not supported
- **Rate-limit bucket:** general + write (+ maximum 30/min and 1,000/day per seller)
- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`
- **Errors:** [shared authenticated errors](errors.md#shared-authenticated-errors), `404 webhook_delivery_not_found`, `404 webhook_endpoint_not_found`, `409 webhook_delivery_in_progress`, `409 webhook_endpoint_disabled`.

Queues a new delivery (`status: "pending"`) with the same body and `event.id` and a new `X-IziMarket-Delivery-Id` to the current webhook URL (`202 Accepted`). Keeps the original record unchanged. Supported for `delivered`, `failed`, and `dead` deliveries.

| Parameter | Location | Type | Default | Constraints |
| --- | --- | --- | --- | --- |
| `delivery` | path | `UUID` | required | Delivery UUID. |
