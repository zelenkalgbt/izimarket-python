# izimarket Documentation

Comprehensive user guide and API reference for `izimarket`, an explicit, typed Python SDK (`>=3.11`) for the **IziMarket Seller Public API** (`OpenAPI 3.1.0`, base URL `https://api.izi.market`, prefix `/api/public/v1`, `39` paths, `48` operations, `63` schemas, `10` resource namespaces).

> **Note:** Official API documentation is also published at <https://izi.market/developers/docs>. There are no payout or withdrawal endpoints in the public API.

## Contents

- [Overview and API Basics](#overview-and-api-basics)
  - [SDK Design Principles](#sdk-design-principles)
  - [Authentication and API Keys](#authentication-and-api-keys)
  - [Scopes](#scopes)
  - [Response Envelope and Localization](#response-envelope-and-localization)
  - [Rate Limits](#rate-limits)
  - [Request Log (`X-Log-Id`)](#request-log-x-log-id)
  - [Idempotency (`Idempotency-Key`)](#idempotency-idempotency-key)
  - [Money, Numbers, and Time](#money-numbers-and-time)
  - [Product Variants and Moderation](#product-variants-and-moderation)
  - [Maintenance](#maintenance)
- [Client and Configuration](#client-and-configuration)
  - [Constructor Parameters](#constructor-parameters)
  - [Lifecycle and Context Managers](#lifecycle-and-context-managers)
  - [Inspecting Response Metadata (`.raw`)](#inspecting-response-metadata-raw)
  - [Conditional Requests (`If-None-Match` / `304`)](#conditional-requests-if-none-match--304)
  - [Escape Hatch: `request()` and `request_raw()`](#escape-hatch-request-and-request_raw)
- [Resource Reference](#resource-reference)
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
- [Models and Schemas Reference](#models-and-schemas-reference)
  - [Base Model Behavior](#base-model-behavior)
  - [Forward Compatibility](#forward-compatibility)
  - [Wire Type Conventions](#wire-type-conventions)
  - [Enum Reference](#enum-reference)
  - [Schemas by Module](#schemas-by-module)
- [Errors, Headers, and Secrets](#errors-headers-and-secrets)
  - [Exception Hierarchy](#exception-hierarchy)
  - [Attributes on `IziMarketAPIError`](#attributes-on-izimarketapierror)
  - [Complete Error Code Reference](#complete-error-code-reference)
  - [Response Metadata and Headers](#response-metadata-and-headers)
  - [Secret Safety](#secret-safety)
- [Explicit Helpers](#explicit-helpers)
  - [Pagination (`izimarket.pagination`)](#pagination-izimarketpagination)
  - [Retries (`izimarket.retry`)](#retries-izimarketretry)
  - [Incoming Webhooks (`izimarket.webhooks`)](#incoming-webhooks-izimarketwebhooks)
- [Runnable Examples](#runnable-examples)

---

## Overview and API Basics

The IziMarket Seller Public API is built for seller automation programs (warehouses, CRMs, bots). It runs on its own subdomain (`https://api.izi.market`) separate from the website API and accepts seller API keys only.

### SDK Design Principles

Nothing runs silently behind the caller's back:

- **No hidden retries:** every call executes once unless you explicitly wrap it with `izimarket.retry`.
- **No hidden sleeping or throttling:** rate-limit headers and `Retry-After` values are surfaced on response metadata and exceptions rather than slept on automatically.
- **No background tasks, threads, or global mutable state:** client state is scoped to each client instance.
- **No implicit caching:** responses are never cached inside the client (use `if_none_match` on `catalog.subcategory_schema` explicitly).
- **No silent `Idempotency-Key` generation:** idempotent endpoints accept `idempotency_key` explicitly; the SDK never invents keys.
- **No silent `Accept-Language` injection:** `Accept-Language` is sent only when passed to the client constructor or per-call parameter.
- **Opt-in helpers only:** pagination iterators, retry helpers, and webhook HMAC verification live in dedicated modules.

### Authentication and API Keys

Every request sends the seller API key as a bearer token:

```http
Authorization: Bearer izp_…
```

Seller keys are issued in the IziMarket Developer portal with a lifetime of **30, 90, or 365 days**. The secret is shown only once at creation time.

- An absent, malformed, unknown, expired, or revoked key returns `401 public_api_key_invalid` (`AuthenticationError`).
- **Do not retry on `401`:** an expired or revoked key will not recover on its own. Stop and ask the seller to issue a new key.
- Failed key attempts are rate-limited per client network address (**20 per minute**).

### Scopes

Scopes are chosen when issuing the key and **cannot be changed afterwards**. Chat scopes, order cancellation (`orders:cancel`), and dispute refund (`orders:refund`) are granted only when explicitly selected during key creation.

| Scope | Grants Access To | Notes |
| --- | --- | --- |
| *(any valid key)* | `GET /me` (`client.key.me`) | Open to every valid key regardless of scopes. |
| `account:read` | `GET /account` | Public seller profile. |
| `balance:read` | `GET /balance` | Wallet balance (no payouts exist in the public API). |
| `catalog:read` | `GET /catalog/tree`, `GET /catalog/subcategories/{subcategory}/schema` | Open categories, subcategories, and schemas. |
| `products:read` | `GET /products`, `GET /products/{product}`, `GET /products/groups/{group}` | Reading own listings and variant groups. |
| `products:write` | Product/group/variant writes, bulk operations, `POST /media`, `GET /media/{upload}` | Required even for `GET /media/{upload}`. |
| `stock:read` | `GET /products/{product}/stock` | Listing auto-delivery stock units. |
| `stock:write` | `POST /products/{product}/stock`, `POST .../bulk-delete`, `DELETE .../stock/{item}` | Adding and removing stock units. |
| `orders:read` | `GET /orders`, `GET /orders/{order}` | Reading own sales (never purchases). |
| `orders:write` | `POST /orders/{order}/deliver` | Delivering orders. Keys issued before 20.10.2026 do not include this scope. |
| `orders:cancel` | `POST /orders/{order}/cancel` | Explicit opt-in scope, separate from `orders:write`. Keys issued before 28.11.2026 do not include it. |
| `orders:refund` | `POST /orders/{order}/refund` | Explicit opt-in scope for refunding disputed orders. |
| `chats:read` | `GET /chats`, `GET /chats/{chat}`, `GET /chats/{chat}/messages` | Explicit opt-in scope. |
| `chats:write` | `POST /chats/media`, `POST /chats/{chat}/messages`, `POST /chats/{chat}/read` | Explicit opt-in scope. |
| `analytics:read` | `GET /analytics`, `GET /analytics/metrics` | Seller analytics report and metric catalog. |
| `webhooks` | All `/webhook` and `/webhook/deliveries` endpoints | Managing endpoint config, ping, delivery log, and redelivery. |

- Keys issued before **14.10.2026** only carry the initial six scopes (no write, stock, catalog, order delivery, or cancellation); issue a new key for newer endpoints.
- Calling an endpoint without its required scope raises `ScopeMissingError` (`403 public_api_scope_missing`) with the missing scope name on `exc.scope` (`data.scope`).
- A blocked key owner receives `AccountBlockedError` (`403 account_blocked`). An owner without a confirmed email receives `AccountEmailError` (`403 account_email_required` or `403 account_email_unverified`).

### Response Envelope and Localization

- **Success:** `{"data": ..., "status": true}`. The SDK unwraps `data` into typed models (except `204 No Content`, which returns `None`, and `304 Not Modified`, which returns `ConditionalResponse` with `data=None`).
- **Refusal:** `{"data": {"message": "...", "code": "...", ...}, "status": false}`. Branch your program logic on `code` (`exc.code`), not on `message`.
- **Localization:** `message` and localized catalog/analytics/system labels use `Accept-Language` (`"ru"` or `"en"`). The SDK never injects `Accept-Language` automatically; configure it on the client or per-call where supported.

### Rate Limits

Rate-limit windows are **shared across all API keys belonging to the same seller**:

| Window | Default Limit | Response Headers | Applies To |
| --- | --- | --- | --- |
| Seller (general) | **300 req/min** | `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` | All authenticated API responses. |
| Write | **60 places/min** | `X-RateLimit-Write-Limit`, `X-RateLimit-Write-Remaining`, `X-RateLimit-Write-Reset` | All `POST`, `PUT`, `PATCH`, `DELETE` except order delivery, cancellation, and dispute refund. |
| Orders | **60 req/min** | `X-RateLimit-Orders-Limit`, `X-RateLimit-Orders-Remaining`, `X-RateLimit-Orders-Reset` | `POST /orders/{order}/deliver`, `/cancel`, `/refund`. Separate from both the general read and write windows. |
| Bad API keys | **20 req/min** | `Retry-After` | Per client network address before authentication succeeds. |

Additional endpoint-specific limits:

- **Bulk weight:** `POST /products/bulk-update` and `POST /products/bulk-create` consume `⌈n / 10⌉` write-window places per request (e.g., 100 updates = 10 places; 50 creates = 5 places).
- **Per-seller custom limits:** the platform may assign a seller custom limits (up to **3,000 req/min**, **600 write places/min**, update batch size up to **500 rows**, update weight divisor up to **50**, and up to **2 concurrent update batches**). Check `X-RateLimit-Limit` and `X-RateLimit-Write-Limit` to discover active ceilings. Custom weight divisors apply only to `bulk-update`; `bulk-create` always uses divisor `10`.
- **Chat messages:** shared with the website — **30 messages/min** and **2,000/day** per account, **10 messages/min** and **200/day** per chat. Refusals do not consume seller window slots.
- **Upload quotas:** sliding 24-hour window. Product images share the site product-photo quota. Chat images have their own quota (**100 uploads** and **200 MB** per sliding day). Exceeding either returns `429 upload_quota_exceeded`.
- **Webhook URL changes:** at most **10 URL changes per 24 hours** (shared with the Developer portal; returns `429 webhook_url_change_limit`). Only changing the URL counts (including the initial save).
- **Webhook ping:** at most **6/min** and **100/day** per seller (shared with the Developer portal). Refusals do not consume seller window slots.
- **Webhook redeliver:** at most **30/min** and **1,000/day** per seller (shared with the Developer portal). Refusals do not consume seller window slots.

Exceeding any window raises `RateLimitError` (`429`) with `Retry-After` when provided. Check `X-RateLimit-Write-Remaining == 0` or `X-RateLimit-Orders-Remaining == 0` on `exc.rate_limit` to identify which bucket was exhausted.

### Request Log (`X-Log-Id`)

Responses that create an entry in the Developer portal's **«Request log»** include the `X-Log-Id` header:

- An opaque positive integer in `[1, 2^53 - 1]` (`9007199254740991`).
- **Not ordered chronologically:** never compare or subtract log IDs to infer request ordering.
- Absence of the header means no row was logged.
- Retention: masked request/response bodies are kept for **3 days**; log rows are kept for **14 days**.

### Idempotency (`Idempotency-Key`)

Eight write endpoints accept the `Idempotency-Key` header:

1. `POST /api/public/v1/products` — optional (`products.create`)
2. `POST /api/public/v1/products/bulk-create` — **required** (`products.bulk_create`)
3. `POST /api/public/v1/products/groups` — optional (`products.create_group`)
4. `POST /api/public/v1/products/{product}/variants` — optional (`products.add_variant`)
5. `POST /api/public/v1/products/{product}/stock` — optional (`stock.add`)
6. `POST /api/public/v1/media` — optional (`media.upload`)
7. `POST /api/public/v1/chats/media` — optional (`chats.upload_image`)
8. `POST /api/public/v1/chats/{chat}/messages` — optional (`chats.send_message`; also supports permanent `client_message_id` in the body)

Contract rules:

- Format: **8–120 characters**, Latin letters, digits, `-`, and `_` (`^[A-Za-z0-9_-]{8,120}$`). Invalid keys return `422 public_api_idempotency_key_invalid`.
- Scope & TTL: scoped to the seller, retained for **24 hours**.
- Same key + same request: returns the original response and sets `Idempotent-Replayed: true` (`metadata.idempotent_replayed is True`); nothing is created again.
- Same key + different request: raises `IdempotencyConflictError` (`409 public_api_idempotency_conflict`).
- First request still executing: raises `IdempotencyInProgressError` (`409 public_api_idempotency_in_progress`, with `data.retry_after`).
- Refusals (`4xx`/`5xx`) do **not** consume the key — except `200` on `bulk-create` containing per-item failures, which does consume the key.

### Money, Numbers, and Time

- **Money:** represented as `Money(amount_minor: int, currency: str)` — integer minor units (kopecks of the rouble, `100` = `1.00 RUB`). Write fields (`price_minor`, `cost_minor`, `price_delta_minor`) are also kopecks of the rouble. The `X-Currency` header is ignored by the server.
- **Time:** ISO 8601 UTC timestamps with offset decode to Python `datetime`. Calendar dates (`YYYY-MM-DD`, e.g., analytics periods) decode to Python `date`.

### Product Variants and Moderation

One item offered in multiple terms, regions, or denominations must be listed as **variants of a single product** (`products.add_variant` or `products.create_group`), not as separate products.

In a subcategory whose schema has a field with `group_axis: true`:

- Creating a product (`products.create`) or publishing a draft (`products.publish`) raises `VariantExpectedError` (`422 product_variant_expected`) if you already have an `active` or `pending` product that differs only by the axis value (matching title after ignoring digits, case, punctuation, and axis label words like "day"/"days", plus matching values for all other fields).
- `exc.add_variant` (`data.add_variant`) provides `{product_id, value, title}` pointing to the product you should call `client.products.add_variant(...)` on.
- Similar titles, matching fields under a different title, or matches against an off-sale (`hidden`) product succeed and return hints in `ProductDetail.warnings` (`product_variant_suggested`). Creating a draft returns `product_variant_expected` in `warnings`, and publishing that draft fails with `422`.
- Exact duplicates (same axis value) are left to moderation.
- Moderation rejects duplicate separate products; repeated violations trigger the **"No sales"** restriction (`SalesRestrictedError`, `403 sales_restricted`). Moderation rejections fire the `product.moderation.rejected` webhook and populate `Product.rejection_reason`.

### Maintenance

During platform maintenance, API methods return `MaintenanceError` (`503 site_maintenance`) with `exc.return_at` (`data.return_at`) and `Retry-After` when the expected end time is known. Note that HTTP `503` with `code == "storage_unavailable"` is **not** maintenance and raises the base `IziMarketAPIError`.

---

## Client and Configuration

The SDK exposes two clients with identical method signatures:

- `izimarket.IziMarketClient` — synchronous (backed by `httpx.Client`)
- `izimarket.AsyncIziMarketClient` — asynchronous (backed by `httpx.AsyncClient`)

### Constructor Parameters

```python
IziMarketClient(
    api_key: str,
    *,
    base_url: str = "https://api.izi.market",
    timeout: float | httpx.Timeout = 30.0,
    accept_language: str | None = None,
    http_client: httpx.Client | None = None,
)
```

`AsyncIziMarketClient` accepts the exact same arguments with `http_client: httpx.AsyncClient | None = None`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `api_key` | `str` | required | Seller API key (`izp_…`). Masked in `repr()` and redacted in exception messages. Blank values raise `ValueError`. |
| `base_url` | `str` | `"https://api.izi.market"` | Override for staging or mock servers. Trailing slashes are normalized. |
| `timeout` | `float \| httpx.Timeout` | `30.0` | Timeout for the SDK-owned `httpx` client. Ignored when `http_client` is provided (the caller's timeout is preserved). Increase to `60.0`+ for large `bulk_update` batches. |
| `accept_language` | `str \| None` | `None` | When set (e.g. `"ru"` or `"en"`), sent as `Accept-Language` on every request. Omitted when `None`. Can be overridden per call on `catalog.tree`, `catalog.subcategory_schema`, and `analytics.metrics`. |
| `http_client` | `httpx.Client \| httpx.AsyncClient \| None` | `None` | Caller-managed client for custom proxies, transports, TLS config, or shared connection pooling. Never mutated or closed by the SDK. |

### Lifecycle and Context Managers

Always close SDK-owned clients when finished:

```python
import izimarket

# Recommended: context manager
with izimarket.IziMarketClient("izp_…") as client:
    owner = client.key.me()
    print(owner.username, owner.key.scopes)

# Manual management
client = izimarket.IziMarketClient("izp_…")
try:
    owner = client.key.me()
finally:
    client.close()
```

Async equivalent:

```python
import asyncio
import izimarket


async def main() -> None:
    async with izimarket.AsyncIziMarketClient("izp_…") as client:
        owner = await client.key.me()
        print(owner.username, owner.key.scopes)


asyncio.run(main())
```

When you pass `http_client`, `.close()` / `.aclose()` is a no-op and the client's headers, `base_url`, and timeout remain untouched — so one pooled `httpx.Client` can safely serve multiple `IziMarketClient` instances with different seller keys.

### Inspecting Response Metadata (`.raw`)

Every resource namespace exposes a typed `.raw` attribute returning `ApiResponse[T]` with `.data` and `.metadata`:

```python
res = client.orders.raw.refund(order_id)
print(res.data.status)
print(res.metadata.status_code)  # 200
print(res.metadata.log_id)  # opaque int or None
print(res.metadata.idempotent_replayed)  # bool
if res.metadata.rate_limit and res.metadata.rate_limit.orders:
    print(res.metadata.rate_limit.orders.remaining)
```

### Conditional Requests (`If-None-Match` / `304`)

`client.catalog.subcategory_schema(...)` returns `ConditionalResponse[SubcategorySchema]` (and `.raw` returns `ApiResponse[ConditionalResponse[SubcategorySchema]]`):

```python
first = client.catalog.subcategory_schema(3)
assert first.data is not None

second = client.catalog.subcategory_schema(3, if_none_match=first.etag)
if second.not_modified:
    # second.data is None; ETag and metadata remain preserved
    print("Unchanged:", second.etag)
else:
    print("Updated schema version:", second.data.version)
```

### Escape Hatch: `request()` and `request_raw()`

Use `client.request(...)` (returns unwrapped payload) or `client.request_raw(...)` (returns `ApiResponse[Any]`) to call new endpoints, send undocumented fields, or read non-JSON bodies. `UNSET`, `Unset`, `UnsetType`, `ResponseKind`, and `MultipartFile` are exported at top level from `izimarket`.

```python
def request_raw(
    self,
    method: str,
    path: str,
    *,
    api_prefix: str = "",
    params: Mapping[str, Any] | None = None,
    json: Any = UNSET,
    files: Mapping[str, MultipartFile] | None = None,
    headers: Mapping[str, str] | None = None,
    request_timeout: float | httpx.Timeout | UnsetType = UNSET,
    expected_statuses: frozenset[int] = frozenset({200}),
    response_kind: ResponseKind = ResponseKind.JSON,
) -> ApiResponse[Any]: ...
```

| Parameter | Default | Behavior |
| --- | --- | --- |
| `method` | required | HTTP method (`"GET"`, `"POST"`, etc.). |
| `path` | required | Full path when `api_prefix=""` (e.g. `"/api/public/v1/me"`), or relative path when `api_prefix="/api/public/v1"`. Absolute `http://`/`https://` URLs are used as-is. |
| `api_prefix` | `""` | Optional prefix prepended to relative `path`. |
| `params` | `None` | Query parameters mapping. |
| `json` | `UNSET` | `UNSET` omits the body; `None` sends JSON `null`; Pydantic models serialize with `model_dump(mode="json", by_alias=True, exclude_unset=True)`; mappings recursively drop `UNSET` keys while keeping `None`. |
| `files` | `None` | Mapping of field name to `MultipartFile(filename, content, content_type=None)`. |
| `headers` | `None` | Extra per-request headers. |
| `request_timeout` | `UNSET` | Per-request timeout override (seconds or `httpx.Timeout`). |
| `expected_statuses` | `frozenset({200})` | Allowed success status codes (e.g. `frozenset({201})` or `frozenset({204})`). |
| `response_kind` | `ResponseKind.JSON` | `JSON` (unwrap `{"data": ..., "status": true}`), `EMPTY` (returns `None`), `CONDITIONAL` (handles `304`), or `RAW` (returns raw `bytes`). |

Authentication, `X-Log-Id` extraction, dynamic rate-limit header parsing, secret redaction, and typed error mapping still apply.

---

## Resource Reference

All **48 operations** across **39 paths** and **10 namespaces** are documented below.

Across every namespace:

- `AsyncIziMarketClient` exposes the exact same signatures as `async def`.
- `client.<namespace>.raw.<method>(...)` (and `await async_client.<namespace>.raw.<method>(...)`) returns `ApiResponse[<Return>]`.
- Multipart upload methods take `MultipartFile(filename, content, content_type=None)` and send it as form field `file`.
- Common error responses on **every authenticated endpoint** (not repeated under every table row unless special):
  - `401 public_api_key_invalid` → `AuthenticationError`
  - `403 public_api_scope_missing` → `ScopeMissingError` (except `GET /me`, which requires no scope)
  - `403 account_blocked` → `AccountBlockedError`
  - `403 account_email_required` / `account_email_unverified` → `AccountEmailError`
  - `429 too_many_requests` → `RateLimitError`
  - `503 site_maintenance` → `MaintenanceError`

---

### `client.key` (1 operation)

> Whose key it is and what it may do.

#### `client.key.me()`

- **Endpoint:** `GET /api/public/v1/me`
- **Scope:** any valid key
- **Idempotent:** no
- **Rate-limit bucket:** general (`X-RateLimit-*`)
- **Returns:** `KeyOwner` (`200`)

Returns the owner identity (`user_id`, `username`) and metadata for the active API key (`id`, `name`, `prefix`, `scopes`, `expires_at`, `expired`, `last_used_at`, `last_used_ip`, `created_at`). Open to keys with any scope set.

> A `401` here is never fixed by retrying — stop and ask the seller to issue a new key.

- **Parameters:** none.
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`.
- **Errors:** common auth/account/rate-limit/maintenance errors only (no `public_api_scope_missing`).

---

### `client.account` (2 operations)

> The key owner's public profile and wallet balance.

#### `client.account.get()`

- **Endpoint:** `GET /api/public/v1/account`
- **Scope:** `account:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `Account` (`200`)

Returns the key owner's public seller profile: `id` (matches `user_id` from `key.me()` and `seller_id` in webhooks), permanent `number` (`/users/{number}`), `username`, `custom_title`, `registered_at`, `avatar` (resized copies are `None` until built), `stats` (`products` on sale, completed `sales`), and `rating` (`average`, `reviews_count`). Email, 2FA, roles, permissions, and sanctions are never included.

- **Parameters:** none.
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`.
- **Errors:** common errors.

#### `client.account.balance()`

- **Endpoint:** `GET /api/public/v1/balance`
- **Scope:** `balance:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `Balance` (`200`)

Returns the key owner's wallet balance as `Money` objects in kopecks: `balance` (total), `held` (held by operations), `available` (`balance - held`, spendable now), `spend_only` (subset of `available` restricted to purchases from top-ups/outside payments), and `currency`.

> There are no payouts in the public API and there will be none: no withdrawable amount, no held sale shares, and no withdrawal requests.

- **Parameters:** none.
- **Response headers:** `X-RateLimit-*`, `X-Log-Id`.
- **Errors:** common errors.

---

### `client.catalog` (2 operations)

> Where to list a product and what each subcategory requires.

#### `client.catalog.tree(*, accept_language: str | None = None)`

- **Endpoint:** `GET /api/public/v1/catalog/tree`
- **Scope:** `catalog:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `CatalogTree` (`200`)

Lists all open categories and subcategories where products can be listed. Use a subcategory's `id` as `subcategory_id` when creating products, and fetch its field rules via `catalog.subcategory_schema(id)`.

Each subcategory includes its deal mechanics `type`:
- `unique` — unique item
- `stock` — auto-delivery from stock
- `currency` — currency (with `unit_name`)
- `service` — service (`quantity` is how many orders the seller is ready to take; bought one at a time unless the subcategory raises `max_order_quantity`)

| Python Arg | Wire Name | Location | Type | Default | Description |
| --- | --- | --- | --- | --- | --- |
| `accept_language` | `Accept-Language` | header | `str \| None` | `None` | Overrides client `accept_language` for category/subcategory names (`"ru"` or `"en"`). |

- **Response headers:** `X-RateLimit-*`, `X-Log-Id`.
- **Errors:** common errors.

#### `client.catalog.subcategory_schema(subcategory: int, *, if_none_match: str | None = None, accept_language: str | None = None)`

- **Endpoint:** `GET /api/public/v1/catalog/subcategories/{subcategory}/schema`
- **Scope:** `catalog:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `ConditionalResponse[SubcategorySchema]` (`200`, `304`)

Returns everything a subcategory requires of a product: `version`, `subcategory` (including `showcase`), `settings` (price/quantity/order bounds, `verified_sellers_only`, `premoderation`, `delivery_hours`), and `fields`:

- `source: "seller"` fields go into `ProductCreate.attrs` / `ProductUpdate.attrs` by `key`. `select` expects the option `id` (`int`); `multiselect` expects a list of option `id`s. Options with `custom: true` ("Other") accept a custom string (up to 100 chars) in `attrs["<key>__custom"]`.
- `source: "delivery"` fields describe stock unit / manual order delivery fields.
- `visible_if` and `hidden_if` control conditional visibility (referencing option `slug`s); **hiding wins**. Hidden fields are not required and their values are discarded.
- `group_axis: true` marks the single variant-switching axis of the subcategory (at most one per schema).
- Cache this response using `ETag` and `If-None-Match`. The `ETag` changes when either the field schema or subcategory premoderation changes, and the response varies by `Accept-Language` (`Vary: Accept-Language`).

| Python Arg | Wire Name | Location | Type | Default | Constraints / Description |
| --- | --- | --- | --- | --- | --- |
| `subcategory` | `subcategory` | path | `int` | required | `>= 1`; subcategory `id` from `catalog.tree()`. |
| `if_none_match` | `If-None-Match` | header | `str \| None` | `None` | Previous `ETag` to trigger `304 Not Modified`. |
| `accept_language` | `Accept-Language` | header | `str \| None` | `None` | Overrides client `accept_language` (`"ru"` or `"en"`). |

- **Response headers:** `X-RateLimit-*`, `X-Log-Id`, `ETag` (`200` and `304`), `Vary` (`200`).
- **Errors:** common errors + `404 subcategory_not_found` (`NotFoundError`) if missing, closed, or hidden (re-read `catalog.tree()`).

---

### `client.products` (17 operations)

> Own products: reading, editing, bulk operations, variant groups, pricing, and stock quantity. One item with different terms or regions should be listed as variants of one product.

#### `client.products.list(*, page=None, status=None, game=None, search=None, sort=None)`

- **Endpoint:** `GET /api/public/v1/products`
- **Scope:** `products:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `ProductPage` (`200`)

Lists own products across all states, **40 per page** (no `total` count by design — paginate while `has_next_page` is `True`). Without `sort`, products are ordered newest first (`fresh`). The first ten keys of `Product` match the `product` object inside webhooks key-for-key. Stock units, delivery settings, and delivery content are never returned here.

| Python Arg | Location | Type | Default | Constraints / Description |
| --- | --- | --- | --- | --- |
| `page` | query | `int \| None` | `None` (server: `1`) | `1 .. 50000`. |
| `status` | query | `ProductStatus \| str \| None` | `None` | One of `draft`, `pending`, `active`, `rejected`, `hidden`. |
| `game` | query | `str \| None` | `None` | Category slug (`maxLength: 100`, pattern `^[a-z0-9-]+$`, e.g. `"roblox"`). |
| `search` | query | `str \| None` | `None` | Search by title (`maxLength: 100`). |
| `sort` | query | `ProductSort \| str \| None` | `None` (server: `fresh`) | One of `fresh`, `oldest`, `price_desc`, `price_asc`, `sales`, `stock`. |

- **Response headers:** `X-RateLimit-*`, `X-Log-Id`.
- **Errors:** common errors + `422 validation_failed` (`APIValidationError`).

#### `client.products.create(body: ProductCreate, *, idempotency_key: str | None = None)`

- **Endpoint:** `POST /api/public/v1/products`
- **Scope:** `products:write`
- **Idempotent:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write (`X-RateLimit-Write-*`)
- **Returns:** `ProductDetail` (`201`)

Creates a product listing or saves a draft (`draft=True`) using the exact same validation pipeline as the website form (subcategory premoderation → `status: "pending"`, verified-only sections, price/quantity bounds, schema fields, stop phrases, CS2 showcase rules, and delivery mode checks).

- `price_minor` and `cost_minor` are rouble kopecks (`X-Currency` is ignored).
- `images` takes `UUID`s from `media.upload()` (up to 10, in display order; at least 1 required unless `draft=True` or a CS2 item is specified).
- `translations` must include a title for every site language other than the main `locale` (unless `draft=True` or auto-named from a CS2 item).
- `parameters` defines buyer-facing option groups (`radio`, `checkbox`) with surcharges and questions (`text`, `textarea`).
- `ProductDetail.warnings` may contain `VariantWarning` hints (`product_variant_suggested`, or `product_variant_expected` for drafts).

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `body` | JSON body | `ProductCreate` | required | Product payload (see [Models](#izimarketmodelsproducts)). |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | Optional repeat key (`^[A-Za-z0-9_-]{8,120}$`). |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`.
- **Errors:** common errors +
  - `403 seller_not_verified` (`ForbiddenError`), `403 sales_restricted` (`SalesRestrictedError`)
  - `409 drafts_limit_reached` (`ConflictError`; `limit`, `used`, `adding` — each variant counts separately), `409 seller_api_webhook_required`, `409 seller_site_required`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`
  - `422 product_variant_expected` (`VariantExpectedError`), `422 validation_failed` (`attrs.<key>`, `cs2.*`, etc.), `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 subcategory_not_available`, `422 image_not_available`, `422 too_many_images`, `422 stop_phrase_found`, `422 min_order_quantity_not_supported`, `422 public_api_idempotency_key_invalid`, plus CS2 codes (`cs2_item_ambiguous`, `cs2_item_unknown`, `cs2_item_required`, `cs2_lot_not_showcase`).
  - *Edge case:* if a domain is revoked or sanction imposed between writing the product and setting `delivery_mode`, the product may already exist with manual delivery — inspect `products.list()` before retrying.

#### `client.products.bulk_update(body: ProductBulkUpdate)`

- **Endpoint:** `POST /api/public/v1/products/bulk-update`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write (weight **`⌈n / 10⌉`**, or custom seller divisor)
- **Returns:** `ProductBulkResult` (`200`)

Updates `price_minor`, `quantity`, and/or `min_order_quantity` on up to **100 products** in one call (up to **500** for sellers with custom platform limits). Each row requires `id`, `version`, and at least one field to update — except a row setting **only** `quantity=0` ("out of stock"), which may omit `version` (only quantity & version change; no repricing, bounds check, or moderation; stock-managed lots still return `quantity_managed_by_stock`).

- Each product is updated independently in its own transaction: failures do not abort other rows and appear in `results[].error` with the same `code` as `PATCH`.
- Rows without `ok: true/false` deserialize as `UnknownVariant` (see [Forward Compatibility](#forward-compatibility)).
- Duplicate product IDs in the same batch (even with different UUID casing) are rejected with `422`.
- Synchronous (~20–50 ms per row): keep client timeout at **`60.0` seconds or more**.
- **Not atomic:** a `5xx` or dropped connection mid-batch leaves earlier rows updated. Re-sending is safe because already-updated rows return `stale_version`.
- Sellers with custom limits can run at most **2 concurrent update batches**; a third receives `409 public_api_bulk_in_progress` (`retry_after: 2`, write places are consumed, no rows touched).

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `body` | JSON body | `ProductBulkUpdate` | `items`: 1–100 (or custom up to 500) `ProductBulkUpdateItem` entries. |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`.
- **Errors:** common errors + `409 public_api_bulk_in_progress` + `422 validation_failed` (`items.<index>.<field>`).

#### `client.products.bulk_create(body: ProductBulkCreate, *, idempotency_key: str)`

- **Endpoint:** `POST /api/public/v1/products/bulk-create`
- **Scope:** `products:write`
- **Idempotent:** **required** (`Idempotency-Key`)
- **Rate-limit bucket:** general + write (weight **`⌈n / 10⌉`**, divisor is always `10`)
- **Returns:** `ProductBulkCreateResult` (`200`)

Creates up to **50 products** sequentially in one call. Each item mirrors `ProductCreate` plus an optional `client_ref` label (`1–100` chars, unique within the batch, echoed back on the outcome row).

- **`idempotency_key` is required:** missing header returns `422 validation_failed` under `idempotency_key` without creating anything.
- A `200` response (even with per-item failures) **consumes** the `Idempotency-Key`.
- Products not started within **5 seconds** from request start, and every product after a failed one, return `error.code == "public_api_bulk_item_not_processed"` — send them in a new batch with a new key.
- An `ok: false` row that contains an `id` was already written — **do not resend it**; inspect it with `products.get(id)`.
- Send batches strictly **one at a time** per seller; a concurrent batch gets `409 public_api_bulk_in_progress` (`retry_after: 2`).
- Recommended pace for large imports: at most **8 batches of 50 per minute**.
- Does **not** emit `product.status_changed` webhooks; followers receive one batched "New products" notification per day; AI moderation runs on a dedicated queue.
- Earlier rows in the same batch are checked against later rows for variant axis conflicts (`product_variant_expected` points `add_variant.product_id` to the item just created).

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `body` | JSON body | `ProductBulkCreate` | `items`: 1–50 `ProductBulkCreateItem` entries. |
| `idempotency_key` | header `Idempotency-Key` | `str` | **Required** repeat key (`^[A-Za-z0-9_-]{8,120}$`). |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`.
- **Errors:** common errors +
  - `409 public_api_bulk_in_progress`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`
  - `422 validation_failed` (`items`, `items.<index>.client_ref`, `idempotency_key`), `422 public_api_idempotency_key_invalid`
  - `429 public_api_bulk_queue_full` (`retry_after: 60` — batch not started, nothing created, write place spent, **idempotency key stays free**; retry later with the same key).

#### `client.products.create_group(body: ProductGroupWrite, *, idempotency_key: str | None = None)`

- **Endpoint:** `POST /api/public/v1/products/groups`
- **Scope:** `products:write`
- **Idempotent:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write
- **Returns:** `ProductGroup` (`201`)

Groups **2 to 50** own non-deleted products of the same subcategory that differ by the subcategory's `group_axis: true` field. On the storefront the group appears as one card with a switcher; price, stock, moderation, orders, version, and status stay independent per product.

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `body` | JSON body | `ProductGroupWrite` | required | `product_ids`: 2–50 unique UUIDs. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | Optional repeat key. |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`.
- **Errors:** common errors + `404 product_not_found`, `409 product_already_grouped`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 validation_failed`, `422 product_group_mixed`, `422 product_group_axis_missing`, `422 product_group_axis_value_missing`, `422 product_group_axis_taken`, `422 public_api_idempotency_key_invalid`.

#### `client.products.get_group(group: UUID)`

- **Endpoint:** `GET /api/public/v1/products/groups/{group}`
- **Scope:** `products:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `ProductGroup` (`200`)

Returns your product group with its axis metadata and member products ordered by axis option order.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `group` | path | `UUID` | Group `id` from `create_group()` or `Product.group_id`. |

- **Errors:** common errors + `404 product_group_not_found` (missing, foreign, or disbanded).

#### `client.products.replace_group(group: UUID, body: ProductGroupWrite)`

- **Endpoint:** `PUT /api/public/v1/products/groups/{group}`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `ProductGroup` (`200`)

Replaces the **entire** member set of the group (products omitted leave the group). Existing members of this group do not trigger `product_already_grouped`.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `group` | path | `UUID` | Group UUID. |
| `body` | JSON body | `ProductGroupWrite` | Full new set of 2–50 unique UUIDs. |

- **Errors:** common errors + `404 product_not_found`, `404 product_group_not_found`, `409 product_already_grouped`, `422 validation_failed`, `422 product_group_mixed`, `422 product_group_axis_missing`, `422 product_group_axis_value_missing`, `422 product_group_axis_taken`.

#### `client.products.disband_group(group: UUID)`

- **Endpoint:** `DELETE /api/public/v1/products/groups/{group}`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `None` (`204 No Content`)

Disbands the group while keeping all products intact. Groups also disband automatically when deletions or subcategory moves leave fewer than 2 products.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `group` | path | `UUID` | Group UUID. |

- **Errors:** common errors + `404 product_group_not_found`.

#### `client.products.get(product: UUID)`

- **Endpoint:** `GET /api/public/v1/products/{product}`
- **Scope:** `products:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `ProductDetail` (`200`)

Returns the full product representation (list fields plus `listed_price`, texts, `translations`, `subcategory`, `attrs`, `parameters`, `images`, visibility flags `hidden_by_verification` / `hidden_by_sales_restriction` / `hidden_by_telegram_requirement`, `url`, and `cs2`).

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `product` | path | `UUID` | Product UUID. |

- **Errors:** common errors + `404 product_not_found`.

#### `client.products.update(product: UUID, body: ProductUpdate)`

- **Endpoint:** `PATCH /api/public/v1/products/{product}`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `ProductDetail` (`200`)

Partially edits a product using optimistic locking (`version` is required). Only fields set on `ProductUpdate` are sent; omitted fields stay unchanged.

- **Important:** Do **not** pass `None` to optional non-nullable fields (like `title=None`), because that explicitly sends `{"title": null}` and the API rejects it. Leave them unset instead.
- `images` takes `ProductImagesUpdate(keep=[...], add=[...], order=[...])`.
- Price and quantity edits on `active` products apply without moderation.
- `parameters` replaces the **entire** parameter set (preserve existing `id`s to edit in place; omitted ones are deleted). Changing structure triggers moderation like a title edit; changing only `price_delta_minor` is a price edit (no moderation).
- `min_order_quantity=None` explicitly sent removes the custom minimum without incrementing `version` or triggering moderation.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `product` | path | `UUID` | Product UUID. |
| `body` | JSON body | `ProductUpdate` | Partial update payload with required `version`. |

- **Errors:** common errors + `403 seller_not_verified`, `404 product_not_found`, `409 stale_version` (`StaleVersionError`), `409 seller_api_webhook_required`, `409 seller_site_required`, `409 delivery_mode_conflict`, `422 validation_failed`, `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 subcategory_not_available`, `422 image_not_available`, `422 too_many_images`, `422 stop_phrase_found`, `422 quantity_managed_by_stock`, `422 min_order_quantity_not_supported`.

#### `client.products.delete(product: UUID)`

- **Endpoint:** `DELETE /api/public/v1/products/{product}`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `None` (`204 No Content`)

Deletes a product from your list and storefront; existing orders continue unaffected. Repeating returns `404 product_not_found`.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `product` | path | `UUID` | Product UUID. |

- **Errors:** common errors + `404 product_not_found`.

#### `client.products.add_variant(product: UUID, body: ProductVariantCreate, *, idempotency_key: str | None = None)`

- **Endpoint:** `POST /api/public/v1/products/{product}/variants`
- **Scope:** `products:write`
- **Idempotent:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write
- **Returns:** `ProductDetail` (`201`)

Creates a twin product with its own axis `value`, `price_minor`, `quantity` (and optional `cost_minor`, `min_order_quantity`). Texts, translations, attributes, and images are copied from the parent product; `parameters` are copied with fresh `id`s (returned in the response). Stock and delivery settings remain independent.

- Joins the parent's group (creating a new group if none existed); `group_id` is set in the response.
- Variant status mirrors parent: `active` → `active` immediately, `pending` → `pending`, `draft` → `draft`.
- If the cheapest or dearest parameter combination pushes the variant price outside subcategory bounds, returns `422 validation_failed` on `price_minor`.

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Existing product UUID (`add_variant.product_id`). |
| `body` | JSON body | `ProductVariantCreate` | required | Variant axis value, price, quantity, optional cost/min order. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | Optional repeat key. |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`.
- **Errors:** common errors + `404 product_not_found`, `409 product_state_invalid` (`hidden`, `rejected`, or deleted — `product_status` in `details`), `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 product_group_axis_taken`, `422 product_group_axis_missing`, `422 product_group_axis_value_missing`, `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 min_order_quantity_not_supported`, `422 validation_failed`, `422 public_api_idempotency_key_invalid`.

#### `client.products.copy_variant_texts(product: UUID, body: VariantTextsCopy | None = None)`

- **Endpoint:** `POST /api/public/v1/products/{product}/variants/texts`
- **Scope:** `products:write`
- **Idempotent:** no (safe to repeat; unchanged neighbours are skipped)
- **Rate-limit bucket:** general + write
- **Returns:** `VariantTextsResult` (`200`)

Copies `title`, `description`, and `translations` from `product` to every sibling in its variant group. Images, price, quantity, and fields are **not** copied. Each sibling runs as its own independent edit (stop phrases, premoderation, auto-translation, version check). Neighbours whose texts already match return `outcome: "unchanged"`.

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Source product UUID inside a group. |
| `body` | JSON body | `VariantTextsCopy \| None` | `None` | Optional `versions` list (`[{id, version}]`, up to 50) for optimistic locking on siblings. |

- **Errors:** common errors + `404 product_not_found`, `404 product_group_not_found` (product is not grouped), `422 validation_failed`.

#### `client.products.publish(product: UUID, body: ProductPublish | None = None)`

- **Endpoint:** `POST /api/public/v1/products/{product}/publish`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `ProductDetail` (`200`)

Publishes a `draft` or `hidden` product (goes to moderation or directly `active` per subcategory rules; an unedited `hidden` product returns to sale immediately).

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `body` | JSON body | `ProductPublish \| None` | `None` | Optional `ProductPublish(locale="ru" \| "en")`. |

- **Errors:** common errors + `403 seller_not_verified`, `403 sales_restricted`, `404 product_not_found`, `409 product_state_invalid` (`product_status` in `details`), `409 stale_version`, `422 product_variant_expected` (`VariantExpectedError`), `422 validation_failed`, `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 subcategory_not_available`.

#### `client.products.unpublish(product: UUID)`

- **Endpoint:** `POST /api/public/v1/products/{product}/unpublish`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `ProductDetail` (`200`)

Takes a product off sale: `active` → `hidden`; `pending` → `draft`; already `hidden` responds as on first call. Re-list later with `products.publish(product)`.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `product` | path | `UUID` | Product UUID. |

- **Errors:** common errors + `404 product_not_found`, `409 product_state_invalid` (if `draft` or `rejected`), `409 drafts_limit_reached` (when pulling a `pending` lot back to `draft`).

#### `client.products.set_price(product: UUID, body: ProductPrice)`

- **Endpoint:** `PUT /api/public/v1/products/{product}/price`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `ProductDetail` (`200`)

Sets `listed_price` (`price_minor`, integer kopecks; `price` is what the buyer pays). Requires `version` for optimistic concurrency.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `product` | path | `UUID` | Product UUID. |
| `body` | JSON body | `ProductPrice` | `version: int` (`>= 1`), `price_minor: int` (`0 .. 10^11`). |

- **Errors:** common errors + `403 seller_not_verified`, `404 product_not_found`, `409 stale_version`, `422 validation_failed`, `422 price_out_of_range`, `422 price_below_minimum_commission`, `422 subcategory_not_available`.

#### `client.products.set_quantity(product: UUID, body: ProductQuantity)`

- **Endpoint:** `PUT /api/public/v1/products/{product}/quantity`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `ProductDetail` (`200`)

Sets available quantity (for `service` subcategories, how many orders you accept). Auto-delivery stock products are managed via `client.stock` (`422 quantity_managed_by_stock`).

- **`quantity=0` ("out of stock"):** keeps the product `active` (not unpublished), blocks purchases, removes it from feed/search, and emits `product.stock.depleted`. Allowed regardless of `min_listing_quantity`. Does **not** trigger repricing, bounds checks, or moderation. With `quantity=0`, **`version` may be omitted** (the server retries internally once if a purchase races with the write). Any `quantity > 0` requires `version`.
- **Important:** Cancelling a paid undelivered order restores its quantity to the product, putting a `quantity=0` lot back on sale and firing `product.stock.replenished`. When stopping sales, cancel open orders first, then set `0` (or unpublish).

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `product` | path | `UUID` | Product UUID. |
| `body` | JSON body | `ProductQuantity` | `quantity: int` (`0 .. 100000`), `version: int \| None` (optional when `quantity=0`). |

- **Errors:** common errors + `403 seller_not_verified`, `404 product_not_found`, `409 stale_version`, `422 validation_failed`, `422 quantity_managed_by_stock`, `422 subcategory_not_available`.

---

### `client.media` (2 operations)

> Product images.

#### `client.media.upload(file: MultipartFile, *, idempotency_key: str | None = None)`

- **Endpoint:** `POST /api/public/v1/media`
- **Scope:** `products:write`
- **Idempotent:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write
- **Returns:** `ImageUpload` (`201`)

Uploads a product image as `multipart/form-data` (field `file`). Accepts still **JPEG, PNG, or WebP** up to **10 MB**. Returned `id` goes into `ProductCreate.images` or `ProductUpdate.images.add`. Unused uploads expire at `expires_at`. `status: "pending"` means resized copies are generating — you may already attach the image to a product.

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `file` | multipart `file` | `MultipartFile` | required | `MultipartFile(filename, content, content_type=None)`. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | Optional repeat key. |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed` (note: `429` may omit `X-RateLimit-*` and `503` may return no headers).
- **Errors:** common errors + `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 validation_failed`, `422 unsupported_image`, `422 image_too_large`, `422 image_too_many_pixels`, `422 animated_image_not_allowed`, `422 public_api_idempotency_key_invalid`, `429 upload_quota_exceeded` (`data.retry_after` is `None` if file exceeds entire quota), `503 storage_unavailable` (raises `IziMarketAPIError`, not `MaintenanceError`).

#### `client.media.get(upload: UUID)`

- **Endpoint:** `GET /api/public/v1/media/{upload}`
- **Scope:** `products:write`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `ImageUpload` (`200`)

Fetches metadata and processing status (e.g., to poll until `status == "ready"`) for one of your own uploads.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `upload` | path | `UUID` | Upload `id` returned by `media.upload()`. |

- **Errors:** common errors + `404 upload_not_found`.

---

### `client.stock` (4 operations)

> Auto-delivery stock for `stock` and `unique` products.

#### `client.stock.list(product: UUID, *, status=None, page=None, per_page=None, q=None)`

- **Endpoint:** `GET /api/public/v1/products/{product}/stock`
- **Scope:** `stock:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `StockPage` (`200`)

Lists stock units newest first. `available` units return full `content` and `fields`; `sold` and `replaced` units are masked. `available` matches `Product.quantity`; `sold` counts both delivered and dispute-replaced units.

- `StockPage` omits `current_page` — use `izimarket.pagination.iter_stateless_pages` / `iter_stateless_items` (or async counterparts).
- **Security note:** `q` searches free units case-insensitively, works **only** with `status="available"`, and travels in the URL query string (so it lands in intermediate server access logs).

| Python Arg | Location | Type | Default | Constraints / Description |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `status` | query | `StockUnitStatus \| str \| None` | `None` | `available`, `sold`, or `replaced`. |
| `page` | query | `int \| None` | `None` (server: `1`) | `>= 1`. |
| `per_page` | query | `int \| None` | `None` (server: `50`) | `1 .. 200`. |
| `q` | query | `str \| None` | `None` | `maxLength: 200`; requires `status="available"`. |

- **Errors:** common errors + `404 product_not_found`, `422 validation_failed`.

#### `client.stock.add(product: UUID, body: StockAdd, *, idempotency_key: str | None = None)`

- **Endpoint:** `POST /api/public/v1/products/{product}/stock`
- **Scope:** `stock:write`
- **Idempotent:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write
- **Returns:** `StockAdded` (`201`)

Appends up to **1,000 stock units** (request body up to **8 MiB**). Each unit is a string (e.g. `"login:password"`) or a dict mapping delivery field schema `key`s to values. `delimiter` splits string lines into fields (default `":"`, max 4 chars; use `"tab"` for tab character).

- `on_invalid="reject"` (default): any invalid item rejects the entire batch with `422 stock_items_invalid` and per-line reasons in `data.lines`.
- `on_invalid="skip"`: valid units are inserted; rejected units appear in `StockAdded.rejected`.
- Units are masked in the Developer portal request log and never sent in webhooks.

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `product` | path | `UUID` | required | Product UUID. |
| `body` | JSON body | `StockAdd` | required | `items`, optional `delimiter`, optional `on_invalid`. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | Optional repeat key. |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`.
- **Errors:** common errors + `404 product_not_found`, `409 delivery_mode_conflict` (product has a reusable unit), `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 stock_items_invalid` (`data.lines`), `422 stock_limit_exceeded` (`limit`, `available`), `422 stock_not_supported`, `422 validation_failed`, `422 public_api_idempotency_key_invalid`.

#### `client.stock.bulk_delete(product: UUID, body: StockSelection)`

- **Endpoint:** `POST /api/public/v1/products/{product}/stock/bulk-delete`
- **Scope:** `stock:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `StockDeleted` (`200`)

Deletes free units either by explicit `ids` (1–1,000 integer IDs) or by `all=True` (optionally narrowed by `q`). Combining `ids` with `all` or `q` returns `422 validation_failed`. Units that could not be deleted (already delivered, foreign, or not matching `q`) are counted in `skipped`.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `product` | path | `UUID` | Product UUID. |
| `body` | JSON body | `StockSelection` | Either `ids=[...]` OR `all=True` (with optional `q`). |

- **Errors:** common errors + `404 product_not_found`, `422 validation_failed`.

#### `client.stock.delete_item(product: UUID, item: int)`

- **Endpoint:** `DELETE /api/public/v1/products/{product}/stock/{item}`
- **Scope:** `stock:write`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `None` (`204 No Content`)

Deletes a single available stock unit and decrements `Product.quantity`. Delivered units cannot be deleted (`409 stock_item_not_available`).

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `product` | path | `UUID` | Product UUID. |
| `item` | path | `int` | Stock unit integer `id` (`>= 1`). |

- **Errors:** common errors + `404 product_not_found`, `404 stock_item_not_found`, `409 stock_item_not_available`.

---

### `client.orders` (5 operations)

> Own sales, synchronization, delivery, cancellation, and dispute refunds. Purchases made by the key owner are never exposed here.

#### `client.orders.list(*, status=None, created_from=None, created_to=None, product_id=None, updated_since=None, cursor=None, limit=None)`

- **Endpoint:** `GET /api/public/v1/orders`
- **Scope:** `orders:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `OrderPage` (`200`)

Lists own sales with opaque cursor pagination. Without `updated_since`, orders sort newest first by creation; with `updated_since`, orders sort ascending by `updated_at`. Delivered content, notes, delivery fields, buyer email, and buyer IP are never included.

> **Sync pattern:** polling is "at least once". Persist the highest `updated_at` seen, start the next poll at `updated_at - 1 minute`, and deduplicate by `(order.id, order.updated_at)`. An invalid cursor or cursor from a different query resets to the first page.

| Python Arg | Location | Type | Default | Constraints / Description |
| --- | --- | --- | --- | --- |
| `status` | query | `OrderStatus \| str \| None` | `None` | `paid`, `delivered`, `disputed`, `completed`, `cancelled`, `refunded`. |
| `created_from` | query | `datetime \| None` | `None` | Inclusive lower bound on creation time (date-only = UTC midnight). |
| `created_to` | query | `datetime \| None` | `None` | Exclusive upper bound on creation time (must be after `created_from`). |
| `product_id` | query | `UUID \| None` | `None` | Filter by product UUID. |
| `updated_since` | query | `datetime \| None` | `None` | Inclusive lower bound on `updated_at`; switches sort to `updated_at` ascending. |
| `cursor` | query | `str \| None` | `None` | `next_cursor` from previous page (`maxLength: 255`). |
| `limit` | query | `int \| None` | `None` (server: `20`) | `1 .. 50`. |

- **Errors:** common errors + `422 validation_failed`.

#### `client.orders.get(order: UUID)`

- **Endpoint:** `GET /api/public/v1/orders/{order}`
- **Scope:** `orders:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `Order` (`200`)

Fetches a single own sale. Missing orders, foreign orders, and the key owner's own purchases all return `404 order_not_found`.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `order` | path | `UUID` | Order UUID. |

- **Errors:** common errors + `404 order_not_found`.

#### `client.orders.deliver(order: UUID, body: OrderDeliver)`

- **Endpoint:** `POST /api/public/v1/orders/{order}/deliver`
- **Scope:** `orders:write`
- **Idempotent:** no (safe on retry: second call returns `409 order_state_invalid`)
- **Rate-limit bucket:** general + **orders** (`X-RateLimit-Orders-*`, 60/min shared with `cancel` and `refund`)
- **Returns:** `Order` (`200`)

Transitions an order from `paid` → `delivered`, starts the buyer's confirmation & dispute windows, and emits `order.delivered`. No money moves at delivery time. Delivered content is immutable (replacements happen only inside a dispute on the site). `content` and `fields` are masked in the request log.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `order` | path | `UUID` | Order UUID. |
| `body` | JSON body | `OrderDeliver` | At least one of `content` (`maxLength: 2000`) or `fields` (`dict[str, str \| None]`), plus optional `reveal_required`. |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Orders-*`, `X-Log-Id` (treat `rate_limit.orders` as optional).
- **Errors:** common errors + `404 order_not_found`, `409 order_state_invalid` (`current_status`, `awaiting`), `422 validation_failed` (`fields.<key>`).

#### `client.orders.cancel(order: UUID, body: OrderCancel)`

- **Endpoint:** `POST /api/public/v1/orders/{order}/cancel`
- **Scope:** `orders:cancel` (separate from `orders:write`)
- **Idempotent:** no (safe on retry: money refunds once; repeat gets `409 order_state_invalid`)
- **Rate-limit bucket:** general + **orders** (`X-RateLimit-Orders-*`)
- **Returns:** `Order` (`200`)

Cancels a `paid` order before delivery: moves to `cancelled`, refunds the buyer once, restores order quantity to the product, posts `reason` to the order chat as your message, and emits `order.refunded` with `change.actor = "seller"`.

- `reason` is **checked before order state** (trimmed length `3–500` chars; chat link & stop-phrase rules apply; `ref` and `utm_*` tags are stripped from own links; masked in request log).
- Restoring quantity puts a `quantity=0` product back on sale and emits `product.stock.replenished`. Cancel open orders before setting `quantity=0` when halting sales.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `order` | path | `UUID` | Order UUID. |
| `body` | JSON body | `OrderCancel` | `reason: str` (3–500 chars after trim). |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Orders-*`, `X-Log-Id`.
- **Errors:** common errors + `404 order_not_found`, `409 order_state_invalid` (`current_status`, `awaiting`), `422 cancel_reason_required`, `422 validation_failed`, `422 stop_phrase_found`.

#### `client.orders.refund(order: UUID)`

- **Endpoint:** `POST /api/public/v1/orders/{order}/refund`
- **Scope:** `orders:refund` (explicit opt-in scope)
- **Idempotent:** no (safe on retry: money refunds once; repeat gets `409 order_state_invalid` with `current_status="refunded"`)
- **Rate-limit bucket:** general + **orders** (`X-RateLimit-Orders-*`)
- **Returns:** `Order` (`200`)

Issues a full refund in an **open dispute** (`disputed` → `refunded`): returns the full amount to the buyer with zero commission, closes the dispute, does **not** restore product quantity (already delivered), and emits `order.refunded` with `change.actor = "seller"`. Takes no request body.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `order` | path | `UUID` | Disputed order UUID. |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Orders-*`, `X-Log-Id`.
- **Errors:** common errors + `404 order_not_found`, `409 order_state_invalid` (`current_status`, `awaiting`).

---

### `client.chats` (6 operations)

> Direct dialogs and order chats: reading, replying, uploading images, and marking read. Starting new dialogs, writing "Arbiter only", attaching products, editing, and deleting messages are not available via the public API.

#### `client.chats.list(*, type=None, unread_only=None, order_id=None, cursor=None, limit=None)`

- **Endpoint:** `GET /api/public/v1/chats`
- **Scope:** `chats:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `ChatPage` (`200`)

Lists direct dialogs and order chats newest first by `last_message_at`. Support tickets and self chats are never returned. An order chat with no live messages yet appears only when `type="order"`. Right after `order.created`, searching by `order_id` may return empty for a few seconds.

| Python Arg | Location | Type | Default | Constraints / Description |
| --- | --- | --- | --- | --- |
| `type` | query | `ChatTypeFilter \| str \| None` | `None` (server: `all`) | `direct`, `order`, or `all`. |
| `unread_only` | query | `bool \| None` | `None` | Only chats with unread messages. |
| `order_id` | query | `UUID \| None` | `None` | Return the chat for this order (ignores `cursor`). |
| `cursor` | query | `str \| None` | `None` | `next_cursor` from previous page (`maxLength: 255`). |
| `limit` | query | `int \| None` | `None` (server: `20`) | `1 .. 50`. |

- **Errors:** common errors + `422 validation_failed`.

#### `client.chats.upload_image(file: MultipartFile, *, idempotency_key: str | None = None)`

- **Endpoint:** `POST /api/public/v1/chats/media`
- **Scope:** `chats:write`
- **Idempotent:** optional (`Idempotency-Key`)
- **Rate-limit bucket:** general + write (+ separate chat image quota: 100 uploads / 200 MB per sliding day)
- **Returns:** `ImageUpload` (`201`)

Uploads a still image (JPEG, PNG, or WebP, up to 10 MB) for an **order chat** reply. Stored privately with short-lived signed URLs. Unused uploads expire at `expires_at`. Product images from `media.upload()` cannot be used in chats (`422 upload_kind_mismatch`).

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `file` | multipart `file` | `MultipartFile` | required | Image file. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | Optional repeat key. |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`.
- **Errors:** common errors + `409 chat_images_not_allowed` (chat images disabled platform-wide), `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`, `422 validation_failed`, `422 unsupported_image`, `422 image_too_large`, `422 image_too_many_pixels`, `422 animated_image_not_allowed`, `422 public_api_idempotency_key_invalid`, `429 upload_quota_exceeded`, `503 storage_unavailable`.

#### `client.chats.get(chat: UUID)`

- **Endpoint:** `GET /api/public/v1/chats/{chat}`
- **Scope:** `chats:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `ChatDetail` (`200`)

Returns chat summary plus permission flags: `can_write`, `write_blocked_reason`, `can_send_images`, and `images_blocked_reason`.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `chat` | path | `UUID` | Chat UUID. |

- **Errors:** common errors + `404 conversation_not_found` (missing, foreign, support, or self chat).

#### `client.chats.list_messages(chat: UUID, *, after_seq=None, cursor=None, limit=None)`

- **Endpoint:** `GET /api/public/v1/chats/{chat}/messages`
- **Scope:** `chats:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `ChatMessagePage` (`200`)

Returns messages ordered by `seq` **ascending** in both modes:

- **Without `after_seq`:** returns the latest `limit` messages; `next_cursor` pages **backward** to earlier messages.
- **With `after_seq`:** returns messages with `seq > after_seq`; `next_cursor` pages **forward**.

Messages hidden by staff/AI are omitted (leaving gaps in `seq`). Deleted/erased messages carry no text. Counterpart's "Arbiter only" messages appear as placeholders with `withheld=True`. Image URLs are signed and short-lived — do not store them.

> **Bot pattern:** receive `message.created` webhook → `list_messages(chat_id, after_seq=last_seq)` → `send_message(...)` → optionally `mark_read(...)`.

| Python Arg | Location | Type | Default | Constraints / Description |
| --- | --- | --- | --- | --- |
| `chat` | path | `UUID` | required | Chat UUID. |
| `after_seq` | query | `int \| None` | `None` | `0 .. 2147483647`; switches to forward sync mode. |
| `cursor` | query | `str \| None` | `None` | `next_cursor` from the same mode (`maxLength: 255`). |
| `limit` | query | `int \| None` | `None` (server: `50`) | `1 .. 100`. |

- **Errors:** common errors + `404 conversation_not_found`, `422 validation_failed`.

#### `client.chats.send_message(chat: UUID, body: ChatMessageCreate, *, idempotency_key: str | None = None)`

- **Endpoint:** `POST /api/public/v1/chats/{chat}/messages`
- **Scope:** `chats:write`
- **Idempotent:** optional (`Idempotency-Key` for 24h; `body.client_message_id` forever)
- **Rate-limit bucket:** general + write (+ chat limits: 30/min & 2000/day per account; 10/min & 200/day per chat)
- **Returns:** `ChatMessage` (`201`)

Sends a reply in an existing chat with full website rules (stop phrases, link rules, stripping own tracking params, block list, 5-messages-before-reply limit in direct dialogs, 72-hour window after order closure, AI moderation). Your own replies do **not** emit a `message.created` webhook back to you. Text and images are masked in the request log.

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `chat` | path | `UUID` | required | Chat UUID. |
| `body` | JSON body | `ChatMessageCreate` | required | `text` (max 4000), `images` (order chats only, 1 `U+FFFC` marker per image), `reply_to_id`, `client_message_id`. |
| `idempotency_key` | header `Idempotency-Key` | `str \| None` | `None` | Optional repeat key. |

- **Response headers:** `X-RateLimit-*`, `X-RateLimit-Write-*`, `X-Log-Id`, `Idempotent-Replayed`.
- **Errors:** common errors +
  - `403 user_blocked`, `403 blocked_by_user`
  - `404 conversation_not_found`, `404 upload_not_found`
  - `409 conversation_read_only` (order closed >72h ago), `409 direct_reply_awaited`, `409 chat_images_not_allowed`, `409 message_idempotency_conflict` (`client_message_id` reused with different content), `409 upload_already_claimed`, `409 public_api_idempotency_conflict`, `409 public_api_idempotency_in_progress`
  - `422 validation_failed`, `422 stop_phrase_found`, `422 upload_kind_mismatch`, `422 public_api_idempotency_key_invalid`.

#### `client.chats.mark_read(chat: UUID, body: ChatRead | None = None)`

- **Endpoint:** `POST /api/public/v1/chats/{chat}/read`
- **Scope:** `chats:write`
- **Idempotent:** no (monotonically advances read pointer; safe to repeat)
- **Rate-limit bucket:** general + write
- **Returns:** `ChatReadMarker` (`200`)

Advances `last_read_seq` up to `body.seq`, or up to the latest message when `body` is omitted. Never moves backwards or past the last message. Cancels pending delayed email/Telegram notifications for earlier messages. Sending a message also advances your read mark.

| Python Arg | Location | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `chat` | path | `UUID` | required | Chat UUID. |
| `body` | JSON body | `ChatRead \| None` | `None` | Optional `ChatRead(seq=...)` (`0 .. 2147483647`). |

- **Errors:** common errors + `404 conversation_not_found`, `422 validation_failed`.

---

### `client.analytics` (2 operations)

> The seller analytics report, matching the website dashboard (with money returned as `Money` objects in kopecks).

#### `client.analytics.get(*, from_date=None, to=None, metrics=None, sections=None)`

- **Endpoint:** `GET /api/public/v1/analytics`
- **Scope:** `analytics:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `Analytics` (`200`)

Returns requested `metrics` for `[from, to]` and for the immediately preceding span of equal length (`previous`), plus optional `sections` (`days`, `top_products`).

Supported metric keys (24 total across 4 groups, fetch dynamically via `analytics.metrics()`):
- **money:** `earned`, `commission`, `turnover`, `average_check`, `cost`, `losses`, `profit`, `margin`, `cost_coverage`, `withdrawal_fees`, `net_profit`
- **deals:** `sales`, `orders`, `cancelled`, `refunded`
- **quality:** `disputes`, `dispute_rate`, `refund_rate`, `rating`
- **audience:** `views`, `conversion`, `impressions`, `clicks`, `ctr`

| Python Arg | Wire Name | Location | Type | Default | Constraints / Description |
| --- | --- | --- | --- | --- | --- |
| `from_date` | `from` | query | `date \| None` | `None` | First day inclusive (`YYYY-MM-DD`); defaults to 30 days before `to`. |
| `to` | `to` | query | `date \| None` | `None` | Last day inclusive (`YYYY-MM-DD`); defaults to today; cannot be in the future. |
| `metrics` | `metrics` | query | `str \| None` | `None` | Comma-separated metric keys (`maxLength: 1000`); omit for all. |
| `sections` | `sections` | query | `str \| None` | `None` | Comma-separated `days`, `top_products` (`maxLength: 200`); omit for all; `""` for none. |

- **Errors:** common errors + `422 validation_failed` (invalid date, `to` in future, `from > to`, span over `max_days`, unknown metric/section).

#### `client.analytics.metrics(*, accept_language: str | None = None)`

- **Endpoint:** `GET /api/public/v1/analytics/metrics`
- **Scope:** `analytics:read`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `AnalyticsCatalog` (`200`)

Returns localized descriptors for all supported `metrics`, `sections`, and period limits (`default_days: 30`, `max_days: 365`).

| Python Arg | Wire Name | Location | Type | Default | Description |
| --- | --- | --- | --- | --- | --- |
| `accept_language` | `Accept-Language` | header | `str \| None` | `None` | Overrides client `accept_language` (`"ru"` or `"en"`). |

- **Errors:** common errors.

---

### `client.webhooks` (7 operations)

> Webhook endpoint configuration, connectivity ping, delivery log, and redelivery.

#### `client.webhooks.get()`

- **Endpoint:** `GET /api/public/v1/webhook`
- **Scope:** `webhooks`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `WebhookEndpoint` (`200`)

Returns the seller's single webhook endpoint configuration. An empty `events` list means all catalog event types are delivered. `disabled_reason == "failing"` means the platform automatically disabled the endpoint after 3 consecutive days of failures; re-enable via `webhooks.put(...)`.

- **Errors:** common errors + `404 webhook_endpoint_not_found`.

#### `client.webhooks.put(body: WebhookEndpointPut)`

- **Endpoint:** `PUT /api/public/v1/webhook`
- **Scope:** `webhooks`
- **Idempotent:** no
- **Rate-limit bucket:** general + write (+ max 10 URL changes per 24h)
- **Returns:** `WebhookEndpoint` (`200`)

**Full replacement:** omitted fields revert to server defaults (`events`: all, `enabled`: `True`). Clears `disabled_reason` and `failing_since`.

URL requirements:
- `https://` with a hostname (no credentials, no `#fragment`, `maxLength: 2048`).
- Port must be `443` or `1024–65535`.
- Every resolved address must be a **public IPv4 address** (checked on save and before every delivery). IPv6-only hosts cannot receive deliveries.
- URL changes are capped at **10 per 24 hours** (shared with the Developer portal); updating `events` or `enabled` without changing `url` does not count.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `body` | JSON body | `WebhookEndpointPut` | `url: str`, optional `events: list[WebhookEventType \| str]`, optional `enabled: bool`. |

- **Errors:** common errors + `422 webhook_url_not_public`, `422 validation_failed`, `429 webhook_url_change_limit` (`retry_after`).

#### `client.webhooks.delete()`

- **Endpoint:** `DELETE /api/public/v1/webhook`
- **Scope:** `webhooks`
- **Idempotent:** no
- **Rate-limit bucket:** general + write
- **Returns:** `None` (`204 No Content`)

Deletes the webhook endpoint and stops all future and pending deliveries.

- **Errors:** common errors + `404 webhook_endpoint_not_found`.

#### `client.webhooks.ping()`

- **Endpoint:** `POST /api/public/v1/webhook/ping`
- **Scope:** `webhooks`
- **Idempotent:** no
- **Rate-limit bucket:** general + write (+ max 6/min and 100/day per seller)
- **Returns:** `PingResult` (`200`)

Sends a signed `ping` event to the configured endpoint (even if disabled) and waits up to **10 seconds**. Always returns `200` when the request is valid — inspect `PingResult.delivered`, `response_status`, and `failure`. Not logged in deliveries and not retried.

- **Errors:** common errors + `404 webhook_endpoint_not_found`, `409 webhook_signing_key_missing` (issue an `izs_…` key in Developer portal → Webhooks).

#### `client.webhooks.list_deliveries(*, status=None, type=None, page=None)`

- **Endpoint:** `GET /api/public/v1/webhook/deliveries`
- **Scope:** `webhooks`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `WebhookDeliveryPage` (`200`)

Lists webhook deliveries newest first, **50 per page**. Events and deliveries are retained for **90 days**; receiver response bodies for **30 days**. Failed deliveries retry **8 times over roughly 3 days** before reaching `dead`.

| Python Arg | Location | Type | Default | Constraints / Description |
| --- | --- | --- | --- | --- |
| `status` | query | `WebhookDeliveryStatus \| str \| None` | `None` | `pending`, `sent`, `delivered`, `failed`, `dead`. |
| `type` | query | `WebhookEventType \| str \| None` | `None` | Any of the 23 catalog event types. |
| `page` | query | `int \| None` | `None` (server: `1`) | `1 .. 50000`. |

- **Errors:** common errors + `422 validation_failed`.

#### `client.webhooks.get_delivery(delivery: UUID)`

- **Endpoint:** `GET /api/public/v1/webhook/deliveries/{delivery}`
- **Scope:** `webhooks`
- **Idempotent:** no
- **Rate-limit bucket:** general
- **Returns:** `WebhookDeliveryDetail` (`200`)

Returns the delivery summary, the full event envelope (`id`, `type`, `api_version`, `occurred_at`, `data`), and every delivery attempt (status, latency, failure reason, outcome, and up to 1 KB of response body — always `"***"` for `order.delivery_requested`).

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `delivery` | path | `UUID` | Delivery UUID from `list_deliveries()`. |

- **Errors:** common errors + `404 webhook_delivery_not_found`.

#### `client.webhooks.redeliver(delivery: UUID)`

- **Endpoint:** `POST /api/public/v1/webhook/deliveries/{delivery}/redeliver`
- **Scope:** `webhooks`
- **Idempotent:** no
- **Rate-limit bucket:** general + write (+ max 30/min and 1,000/day per seller)
- **Returns:** `WebhookDelivery` (`202 Accepted`)

Queues a **new delivery** (`status: "pending"`) for the same event (same body and `event.id`, new `X-IziMarket-Delivery-Id`) to the current webhook URL. The original delivery record stays intact. Works for `delivered`, `failed`, and `dead` deliveries.

| Python Arg | Location | Type | Description |
| --- | --- | --- | --- |
| `delivery` | path | `UUID` | Delivery UUID. |

- **Errors:** common errors + `404 webhook_delivery_not_found`, `404 webhook_endpoint_not_found`, `409 webhook_delivery_in_progress`, `409 webhook_endpoint_disabled`.

---

## Models and Schemas Reference

All API contract models are re-exported from `izimarket.models` and organized by domain submodule.

### Base Model Behavior

**`ResponseModel`** (`extra="allow"`, `frozen=True`, `populate_by_name=True`):

- Unrecognized keys introduced by newer API versions are preserved in `.model_extra` instead of raising validation errors.
- Instances are immutable; mutating attributes raises Pydantic's `ValidationError`.
- Aliased fields accept both the Python attribute name and the wire alias (for example, `AnalyticsPeriod(from_date=...)` and `AnalyticsPeriod.model_validate({"from": ...})`).

**`RequestModel`** (`extra="forbid"`):

- Unknown keyword arguments fail locally during validation before any HTTP request is sent.
- Serialized with `model_dump(mode="json", by_alias=True, exclude_unset=True)`, so `datetime`, `date`, `UUID`, and `StrEnum` convert automatically and omitted fields stay absent in `PATCH` payloads.
- **Optional non-nullable fields:** leaving a field unset omits it from JSON; passing `None` explicitly (e.g. `ProductUpdate(version=1, title=None)`) emits `{"title": null}`, which the API rejects for non-nullable properties. Only pass `None` for fields explicitly documented as nullable (like `min_order_quantity=None` to clear it).
- For undocumented fields, use `client.request(...)` or `client.request_raw(...)`.

### Forward Compatibility

- **Open response enums:** known values parse into the corresponding `StrEnum` member; unrecognized future strings pass through as plain `str`.
- **Open request enums:** enum fields and query parameters accept `MyEnum | str`, so newly added server values work immediately without upgrading the SDK.
- **Discriminated-union fallback (`UnknownVariant`):** rows in `ProductBulkResult.results` and `ProductBulkCreateResult.results` discriminate on `ok` (`True` / `False`). Any future row shape parses as `UnknownVariant` with all raw keys accessible in `.model_extra`.

### Wire Type Conventions

- **Money:** `Money(amount_minor: int, currency: str)` stores integer kopecks of the rouble (never `float`). Write amounts (`price_minor`, `cost_minor`, `price_delta_minor`) are integer kopecks.
- **Decimals / floats:** `AccountRating.average` is `float | None`. On write, `Cs2LotInput.float` and `Cs2StickerInput.wear` accept `str | float | None` — **prefer `str`** to avoid binary floating-point rounding (up to 12 digits for `float`, rounded to 4 digits for sticker `wear`). On read, `Cs2Lot.float` and `Cs2Sticker.wear` decode as `str | None`.
- **IDs:** most entity IDs are `UUID`. Integer IDs are used for subcategories (`subcategory_id`), stock units (`StockUnit.id`), product parameters/options (`id`, `group_id`, `option_id`), and CS2 catalog items (`item_id`). `ChatMessageAttachment.id` is a plain `str`.
- **Dates & timestamps:** ISO 8601 UTC timestamps decode to `datetime`; calendar dates (`YYYY-MM-DD`) decode to `date`.
- **Dynamic maps:** `ProductDetail.attrs`, `ProductDetail.translations`, `SchemaField.rules`, `Analytics.current` / `previous` / `days` / `top_products`, `WebhookEventEnvelope.data`, and `OrderBuyer.inputs` preserve flexible server-defined keys.

### Enum Reference

All public `StrEnum` types are exported from `izimarket.models`:

| Enum | Module | Values |
| --- | --- | --- |
| `ImageUploadStatus` | `common` | `pending`, `ready`, `failed` |
| `SubcategoryType` | `common` | `unique`, `stock`, `currency`, `service` |
| `SchemaFieldType` | `catalog` | `text`, `number`, `select`, `multiselect`, `boolean`, `date` |
| `SchemaFieldSource` | `catalog` | `seller`, `delivery` |
| `ShowcaseView` | `catalog` | `cs2` |
| `ProductStatus` | `products` | `draft`, `pending`, `active`, `rejected`, `hidden` |
| `ProductSort` | `products` | `fresh`, `oldest`, `price_desc`, `price_asc`, `sales`, `stock` |
| `DeliveryMode` | `products` | `manual`, `stock`, `reusable`, `seller_api`, `seller_site` |
| `WriteDeliveryMode` | `products` | `manual`, `seller_api`, `seller_site` |
| `PricingMode` | `products` | `deduct`, `markup` |
| `ProductLocale` | `products` | `ru`, `en` |
| `Cs2BoundVia` | `products` | `seller`, `auto`, `staff` |
| `ProductParameterType` | `products` | `radio`, `checkbox`, `text`, `textarea` |
| `VariantWarningCode` | `products` | `product_variant_suggested`, `product_variant_expected` |
| `VariantTextOutcome` | `product_groups` | `applied`, `unchanged`, `stale`, `refused` |
| `StockUnitStatus` | `stock` | `available`, `sold`, `replaced` |
| `StockInvalidMode` | `stock` | `reject`, `skip` |
| `StockRejectReason` | `stock` | `empty`, `too_long`, `duplicate`, `encoding`, `format`, `missing_field`, `invalid_field`, `limit` |
| `OrderStatus` | `orders` | `paid`, `delivered`, `disputed`, `completed`, `cancelled`, `refunded` |
| `ParameterType` | `orders` | `radio`, `checkbox`, `text`, `textarea` |
| `ChatType` | `chats` | `direct`, `order` |
| `ChatTypeFilter` | `chats` | `direct`, `order`, `all` |
| `ChatMessageType` | `chats` | `text`, `image`, `system` |
| `ChatMessageAuthor` | `chats` | `me`, `counterpart`, `staff`, `system` |
| `ChatStaffRole` | `chats` | `arbiter`, `moderator` |
| `ChatMessageVisibility` | `chats` | `all`, `arbiter`, `me` |
| `ChatOrderRole` | `chats` | `seller`, `buyer` |
| `ChatWriteBlockedReason` | `chats` | `conversation_read_only`, `direct_reply_awaited`, `user_blocked`, `blocked_by_user` |
| `WebhookDeliveryStatus` | `webhooks` | `pending`, `sent`, `delivered`, `failed`, `dead` |
| `WebhookEventType` | `webhooks` | All 23 event types (see [Webhook Event Types](#webhook-event-types)) |
| `PingFailure` | `webhooks` | `unresolvable`, `private_address`, `timeout`, `connection_failed`, `response_too_large`, `egress_unavailable` |
| `WebhookAttemptFailure` | `webhooks` | `unresolvable`, `private_address`, `timeout`, `connection_failed`, `signing_key_missing`, `egress_unavailable`, `response_too_large`, `response_invalid` |
| `WebhookAttemptOutcome` | `webhooks` | `delivered`, `awaiting_callback`, `out_of_stock`, `refused`, `ignored`, `stale` |

---

### Schemas by Module

Field notation: `*` = required on wire; `default` shown for request models when applicable.

#### `izimarket.models.common`

- **`Money`** *(response)*: `amount_minor*` (`int`, kopecks), `currency*` (`str`, e.g. `"RUB"`).
- **`ImageUpload`** *(response)*: `id*` (`UUID`), `status*` (`ImageUploadStatus | str`), `expires_at*` (`datetime`, unused uploads disappear then), `url*` (`str`), `mime*` (`str`), `width*` (`int`), `height*` (`int`), `size_bytes*` (`int`).
- **`CategoryRef`** *(response)*: `id*` (`int`), `slug*` (`str`), `name*` (`str`).
- **`SubcategoryRef`** *(response)*: `id*` (`int`), `slug*` (`str`), `name*` (`str`), `type*` (`SubcategoryType | str`), `unit_name*` (`str | None`), `category*` (`CategoryRef`).
- **`RefusalData`** *(response)*: `message*` (`str`), `code*` (`str`) — additional refusal properties live in `.model_extra`.
- **`Refusal`** *(response)*: `data*` (`RefusalData`), `status*` (`Literal[False]`), helper `.extra_details() -> dict[str, Any]`.

#### `izimarket.models.key`

- **`ApiKey`** *(response)*: `id*` (`UUID`), `name*` (`str`), `prefix*` (`str`, first 12 characters of secret), `scopes*` (`list[str]`, catalog order), `expires_at*` (`datetime`), `expired*` (`bool`), `last_used_at*` (`datetime | None`), `last_used_ip*` (`str | None`), `created_at*` (`datetime`).
- **`KeyOwner`** *(response)*: `user_id*` (`UUID`), `username*` (`str`), `key*` (`ApiKey`).

#### `izimarket.models.account`

- **`AccountAvatar`** *(response)*: `original*` (`str`), `thumb*` (`str | None`), `medium*` (`str | None`).
- **`AccountStats`** *(response)*: `products*` (`int`, on sale), `sales*` (`int`, completed sales).
- **`AccountRating`** *(response)*: `average*` (`float | None`, `None` when no reviews), `reviews_count*` (`int`).
- **`Account`** *(response)*: `id*` (`UUID`), `number*` (`int`, permanent `/users/{number}` ID), `username*` (`str`), `custom_title*` (`str | None`), `registered_at*` (`datetime`), `avatar*` (`AccountAvatar | None`), `stats*` (`AccountStats`), `rating*` (`AccountRating`).
- **`Balance`** *(response)*: `balance*` (`Money`, total), `held*` (`Money`), `available*` (`Money`, `balance - held`), `spend_only*` (`Money`, purchase-only subset of `available`), `currency*` (`str`).

#### `izimarket.models.catalog`

- **`CatalogSubcategory`** *(response)*: `id*` (`int`), `slug*` (`str`), `name*` (`str`), `type*` (`SubcategoryType | str`), `unit_name*` (`str | None`).
- **`CatalogCategory`** *(response)*: `id*` (`int`), `slug*` (`str`), `name*` (`str`), `subcategories*` (`list[CatalogSubcategory]`).
- **`CatalogTree`** *(response)*: `items*` (`list[CatalogCategory]`).
- **`FieldCondition`** *(response)*: `field` (`str | None`), `op` (`str | None`), `value` (`str | list[str] | None`). References option `slug`s for list fields.
- **`SchemaFieldOption`** *(response)*: `id*` (`int`, value sent in `attrs`), `slug*` (`str`), `label*` (`str`), `group*` (`str | None`), `custom*` (`bool`, when `True` send custom text up to 100 chars in `attrs["<key>__custom"]`; always `False` on group axes).
- **`SchemaField`** *(response)*: `key*` (`str`), `label*` (`str`), `hint*` (`str | None`), `type*` (`SchemaFieldType | str`), `source*` (`SchemaFieldSource | str`), `required*` (`bool`), `rules*` (`dict[str, Any]`, numbers always include `min`/`max`), `unit*` (`str | None`), `visible_if*` (`FieldCondition | None`), `hidden_if*` (`FieldCondition | None`, hiding wins), `group_axis*` (`bool`, at most one per schema), `options*` (`list[SchemaFieldOption]`).
- **`SubcategoryShowcase`** *(response)*: `view*` (`ShowcaseView | str`, e.g. `"cs2"`), `item_required*` (`bool`).
- **`SubcategorySchemaRef`** *(response, extends `SubcategoryRef`)*: adds `showcase*` (`SubcategoryShowcase | None`).
- **`SubcategorySettings`** *(response)*: `min_price_minor*` (`int`), `max_price_minor*` (`int`), `min_listing_quantity*` (`int`), `max_listing_quantity*` (`int`), `min_order_quantity*` (`int`), `max_order_quantity*` (`int`), `verified_sellers_only*` (`bool`), `premoderation*` (`bool`), `delivery_hours*` (`int`, manual delivery term).
- **`SubcategorySchema`** *(response)*: `version*` (`str`), `subcategory*` (`SubcategorySchemaRef`), `settings*` (`SubcategorySettings`), `fields*` (`list[SchemaField]`).

#### `izimarket.models.products`

- **`ProductShop`** *(response)*: working-hours status for manual-delivery listings (`None` for auto-delivery): `open*` (`bool`), `accepts_orders*` (`bool`), `opens_at*` (`datetime | None`), `closes_at*` (`datetime | None`), `closed_until*` (`datetime | None`).
- **`Product`** *(response)*: `id*` (`UUID`), `title*` (`str`), `status*` (`ProductStatus | str`), `version*` (`int`), `price*` (`Money`, buyer price), `quantity*` (`int`), `low_stock_threshold*` (`int | None`), `min_order_quantity*` (`int | None`), `subcategory_id*` (`int | None`), `deleted*` (`bool`), `sales*` (`int`), `auto_delivery*` (`bool`, `False` for `seller_api`/`seller_site`), `delivery_mode*` (`DeliveryMode | str`), `shop*` (`ProductShop | None`), `stock_managed*` (`bool`), `effective_min_order_quantity*` (`int | None`), `needs_update*` (`bool`, hidden until fixed against updated schema), `rejection_reason*` (`str | None`), `published_at*` (`datetime | None`), `pricing_mode*` (`PricingMode | str`), `commission*` (`Money | None`), `seller_receives*` (`Money | None`), `cost*` (`Money | None`), `profit_per_unit*` (`Money | None`, `seller_receives - cost`), `group_id*` (`UUID | None`), `inactivity_hidden_at*` (`datetime | None`).
  - Note: the first 10 keys match the `product` object in webhook payloads key-for-key (`group_id` and `inactivity_hidden_at` are omitted in webhooks).
- **`ProductDetail`** *(response, extends `Product`)*: adds `listed_price*` (`Money`, seller price), `description*` (`str | None`), `description_doc*` (`dict[str, Any] | None`), `locale*` (`ProductLocale | str | None`), `translations*` (`dict[str, ProductTranslation]`), `subcategory*` (`SubcategoryRef | None`), `attrs*` (`dict[str, Any]`), `parameters*` (`list[ProductParameter]`), `images*` (`list[ProductImage]`), `hidden_by_verification*` (`bool`), `hidden_by_sales_restriction*` (`bool`), `hidden_by_telegram_requirement*` (`bool`), `url*` (`str`), `cs2*` (`Cs2Lot | None`), `warnings` (`list[VariantWarning] | None`, creation responses only).
- **`ProductPage`** *(response)*: `items*` (`list[Product]`), `has_next_page*` (`bool`), `current_page*` (`int`).
- **`ProductTranslation`** *(response)*: `title*` (`str | None`), `description*` (`str | None`), `description_doc*` (`dict[str, Any] | None`).
- **`ProductTranslationInput`** *(request)*: `title` (`str | None`), `description_doc` (`dict[str, Any] | None`).
- **`ProductParameterOption`** *(response / accepted in writes)*: `id` (`int | None`), `label_ru*` (`str`, max 150), `label_en` (`str | None`, max 150), `price_delta_minor` (`int | None`, server default `0`, signed kopeck surcharge), `is_default` (`bool | None`, server default `False`, at most one per `radio`, never hidden), `hidden` (`bool | None`, server default `False`).
- **`ProductParameter`** *(response / accepted in writes)*: `id` (`int | None`), `type*` (`ProductParameterType | str`), `title_ru*` (`str`, max 100), `title_en` (`str | None`, max 100), `required` (`bool | None`, server default `False`), `options` (`list[ProductParameterOption] | None`, max 50).
- **`ProductImage`** *(response)*: `id*` (`UUID`), `url*` (`str`), `width*` (`int`), `height*` (`int`), `status*` (`ImageUploadStatus | str`).
- **`Cs2Sticker`**, **`Cs2Keychain`**, **`Cs2Patch`**, **`Cs2Lot`** *(response)*:
  - `Cs2Sticker`: `slot` (`int | None`), `item_id` (`int | None`), `wear` (`str | None`).
  - `Cs2Keychain`: `item_id` (`int | None`).
  - `Cs2Patch`: `slot` (`int | None`), `item_id` (`int | None`).
  - `Cs2Lot`: `item_id*` (`int`), `market_hash_name*` (`str | None`), `bound_via*` (`Cs2BoundVia | str`), `float*` (`str | None`), `seed*` (`int | None`), `inspect_link*` (`str | None`), `name_tag*` (`str | None`), `stickers*` (`list[Cs2Sticker]`), `keychain*` (`Cs2Keychain | None`), `patches*` (`list[Cs2Patch]`).
- **`Cs2StickerInput`**, **`Cs2KeychainInput`**, **`Cs2PatchInput`**, **`Cs2LotInput`** *(request)*:
  - `Cs2StickerInput`: `slot*` (`int`, `0..4`), `item_id*` (`int`, `>= 1`), `wear` (`str | float | None`, `0..1`, rounded to 4 decimals).
  - `Cs2KeychainInput`: `item_id*` (`int`, `>= 1`).
  - `Cs2PatchInput`: `slot*` (`int`, `0..4`), `item_id*` (`int`, `>= 1`).
  - `Cs2LotInput`: `item_id` (`int | None`, `>= 1`), `market_hash_name` (`str | None`, max 255; ambiguous Doppler phases return `422 cs2_item_ambiguous`), `float` (`str | float | None`, `0..1`, up to 12 digits — prefer `str`), `seed` (`int | None`, `0..1000`), `inspect_link` (`str | None`, max 4096, Steam format stored up to 1024 chars), `name_tag` (`str | None`, max 40, weapons/knives only), `stickers` (`list[Cs2StickerInput] | None`, max 5, guns only), `keychain` (`Cs2KeychainInput | None`, guns only), `patches` (`list[Cs2PatchInput] | None`, max 5, agents only).
- **`VariantWarning`** *(response)*: `code*` (`VariantWarningCode | str`), `message*` (`str`), `similar*` (`list[VariantWarningSimilar]`, up to 5), `axis*` (`VariantWarningAxis`), `axis_value*` (`int`), `axis_label*` (`str | None`), `add_variant*` (`VariantWarningAddHint | None`, `None` when similar products are off sale).
- **`VariantWarningSimilar`** *(response)*: `product_id*` (`UUID`), `title*` (`str`), `status*` (`ProductStatus | str`), `group_id*` (`UUID | None`), `axis_value*` (`int`), `axis_label*` (`str | None`).
- **`VariantWarningAxis`** *(response)*: `key*` (`str`), `name*` (`str`).
- **`VariantWarningAddHint`** *(response)*: `product_id*` (`UUID`), `value*` (`int`), `title` (`str | None`).
- **`ProductImagesUpdate`** *(request)*: `keep` (`list[UUID] | None`), `add` (`list[UUID] | None`), `order` (`list[UUID] | None`).
- **`ProductCreate`** *(request)*: `price_minor*` (`int`, `0..10^11`), `quantity*` (`int`, `1..100000`), `subcategory_id*` (`int`, `>= 1`), plus optional `title` (`3..160`, required except CS2 lots with `cs2`), `description` (max 8000), `description_doc`, `translations` (`dict[str, ProductTranslationInput]`), `locale` (`ru` | `en`), `pricing_mode` (`deduct` | `markup`), `cost_minor` (`>= 0`), `min_order_quantity` (`1..100000`, `currency`/`stock` only), `delivery_mode` (`manual` | `seller_api` | `seller_site`, default `manual`), `attrs` (`dict[str, Any]`, supports `<key>__custom` and `logpass__login_only: true`), `parameters` (max 10 groups), `cs2` (`Cs2LotInput | None`), `images` (max 10 UUIDs; min 1 unless `draft=True` or CS2 item bound), `draft` (`bool`, server default `False`).
- **`ProductUpdate`** *(request)*: `version*` (`int`, `>= 1`), plus optional `delivery_mode`, `title`, `description`, `description_doc`, `translations`, `locale`, `price_minor`, `pricing_mode`, `cost_minor`, `quantity` (`1..100000`), `min_order_quantity` (`None` clears it), `subcategory_id`, `attrs`, `parameters` (full replacement; `None` or `[]` clears all), `cs2` (`None` clears binding), `images` (`ProductImagesUpdate`).
- **`ProductPrice`** *(request)*: `version*` (`int`, `>= 1`), `price_minor*` (`int`, `0..10^11`).
- **`ProductQuantity`** *(request)*: `quantity*` (`int`, `0..100000`), `version` (`int | None`, `>= 1`; optional only when `quantity=0`).
- **`ProductPublish`** *(request)*: `locale` (`ProductLocale | str | None`).

#### `izimarket.models.product_groups`

- **`ProductGroupAxis`** *(response)*: `key*` (`str`), `name*` (`str`).
- **`ProductGroupMember`** *(response)*: `id*` (`UUID`), `title*` (`str`), `status*` (`ProductStatus | str`), `value*` (`int | None`), `value_label*` (`str | None`).
- **`ProductGroup`** *(response)*: `id*` (`UUID`), `subcategory_id*` (`int`), `axis*` (`ProductGroupAxis`), `products*` (`list[ProductGroupMember]`), `created_at*` (`datetime`).
- **`ProductGroupWrite`** *(request)*: `product_ids*` (`list[UUID]`, 2–50 unique items).
- **`ProductVariantCreate`** *(request)*: `value*` (`int`), `price_minor*` (`int`, `>= 0`), `quantity*` (`int`, `>= 1`), `cost_minor` (`int | None`, `>= 0`), `min_order_quantity` (`int | None`, `>= 1`).
- **`VariantVersionRef`** *(request)*: `id*` (`UUID`), `version*` (`int`, `>= 1`).
- **`VariantTextsCopy`** *(request)*: `versions` (`list[VariantVersionRef] | None`, max 50).
- **`VariantTextsItemResult`** *(response)*: `product_id*` (`UUID`), `outcome*` (`VariantTextOutcome | str`), `version*` (`int`), `status*` (`ProductStatus | str`), `error*` (`dict[str, Any] | None`).
- **`VariantTextsResult`** *(response)*: `product_id*` (`UUID`), `group_id*` (`UUID`), `applied*` (`int`), `results*` (`list[VariantTextsItemResult]`).

#### `izimarket.models.product_bulk`

- **`ProductBulkUpdateItem`** *(request)*: `id*` (`UUID`), `version` (`int | None`, optional only if setting solely `quantity=0`), `price_minor` (`int | None`, `0..10^11`), `quantity` (`int | None`, `0..100000`), `min_order_quantity` (`int | None`, `1..100000`).
- **`ProductBulkUpdate`** *(request)*: `items*` (`list[ProductBulkUpdateItem]`, 1–100 default, up to 500 for custom sellers).
- **`ProductBulkUpdateSuccess`** *(response)*: `id*` (`UUID`), `ok*` (`Literal[True]`), `product*` (`Product`).
- **`ProductBulkUpdateFailure`** *(response)*: `id*` (`UUID`), `ok*` (`Literal[False]`), `error*` (`dict[str, Any]` with `code`, `message`, details).
- **`ProductBulkUpdateOutcome`**: discriminated union `ProductBulkUpdateSuccess | ProductBulkUpdateFailure | UnknownVariant`.
- **`ProductBulkResult`** *(response)*: `updated*` (`int`), `failed*` (`int`), `results*` (`list[ProductBulkUpdateOutcome]`).
- **`ProductBulkCreateItem`** *(request, extends `ProductCreate`)*: adds `client_ref` (`str | None`, `1..100` chars, unique within batch).
- **`ProductBulkCreate`** *(request)*: `items*` (`list[ProductBulkCreateItem]`, 1–50 items).
- **`ProductBulkCreateSuccess`** *(response)*: `index*` (`int`, 0-based), `client_ref*` (`str | None`), `ok*` (`Literal[True]`), `id*` (`UUID`), `status*` (`ProductStatus | str`), `version*` (`int`), `warnings` (`list[VariantWarning] | None`).
- **`ProductBulkCreateFailure`** *(response)*: `index*` (`int`), `client_ref*` (`str | None`), `ok*` (`Literal[False]`), `id` (`UUID | None`, present only if product was written — do not retry!), `status` (`ProductStatus | str | None`), `error*` (`dict[str, Any]`).
- **`ProductBulkCreateOutcome`**: discriminated union `ProductBulkCreateSuccess | ProductBulkCreateFailure | UnknownVariant`.
- **`ProductBulkCreateResult`** *(response)*: `created*` (`int`), `failed*` (`int`), `results*` (`list[ProductBulkCreateOutcome]`).

#### `izimarket.models.stock`

- **`StockUnit`** *(response)*: `id*` (`int`), `status*` (`StockUnitStatus | str`), `content*` (`str`, masked when sold/replaced), `fields*` (`dict[str, str] | None`), `order_id*` (`UUID | None`), `created_at*` (`datetime`), `sold_at*` (`datetime | None`).
- **`StockPage`** *(response)*: `items*` (`list[StockUnit]`), `has_next_page*` (`bool`), `available*` (`int`), `sold*` (`int`), `matched*` (`int | None`, set when `q` is passed). **Omits `current_page`.**
- **`StockAdd`** *(request)*: `items*` (`list[str | dict[str, Any] | None]`, 1–1000 items), `delimiter` (`str | None`, max 4, server default `":"`; `"tab"` for tab), `on_invalid` (`StockInvalidMode | str | None`, server default `"reject"`).
- **`StockRejectedItem`** *(response)*: `line*` (`int`), `reason*` (`StockRejectReason | str`), `product_id*` (`UUID | None`, own product holding duplicate).
- **`StockAdded`** *(response)*: `added*` (`int`), `available*` (`int`), `rejected*` (`list[StockRejectedItem]`).
- **`StockSelection`** *(request)*: `ids` (`list[int] | None`, 1–1000, `>= 1`), `all` (`bool | None`), `q` (`str | None`, max 200). Use either `ids` OR `all` (optionally with `q`).
- **`StockDeleted`** *(response)*: `deleted*` (`int`), `skipped*` (`int`), `available*` (`int`).

#### `izimarket.models.orders`

- **`OrderParameterOption`** *(response)*: `option_id*` (`int`), `label_ru*` (`str`), `label_en*` (`str | None`), `price_delta_minor*` (`int`).
- **`OrderParameter`** *(response)*: `group_id*` (`int`), `type*` (`ParameterType | str`), `title_ru*` (`str`), `title_en*` (`str | None`), `options*` (`list[OrderParameterOption]`), `value*` (`str | None`).
- **`OrderRefund`** *(response)*: `amount*` (`Money`, partial dispute refund; `amount = commission + seller_amount + refund.amount`).
- **`OrderDeliveryReveal`** *(response)*: `required*` (`bool`, screen-recording confirmation required), `revealed_at*` (`datetime | None`).
- **`OrderBuyer`** *(response)*: `id*` (`UUID`), `username*` (`str | None`), `inputs*` (`dict[str, Any]`; account sign-in includes `logpass`, `logpass__login`, `logpass__password`), `parameters*` (`list[OrderParameter]`).
- **`Order`** *(response)*: `id*` (`UUID`), `status*` (`OrderStatus | str`), `product_id*` (`UUID`), `quantity*` (`int`), `amount*` (`Money`), `commission*` (`Money`), `seller_amount*` (`Money`), `refund*` (`OrderRefund | None`), `created_at*` (`datetime | None`), `deliver_due_at*` (`datetime`), `delivered_at*` (`datetime | None`), `confirm_due_at*` (`datetime | None`), `closed_at*` (`datetime | None`), `payout_due_at*` (`datetime | None`), `paid_out_at*` (`datetime | None`), `updated_at*` (`datetime`), `product_title*` (`str | None`), `payout_held*` (`bool`), `delivery_reveal*` (`OrderDeliveryReveal`), `cost*` (`Money | None`), `profit*` (`Money | None`, `seller_amount - cost`), `buyer*` (`OrderBuyer`).
  - Note: keys from `id` through `paid_out_at` match the `order` object inside webhook payloads.
- **`OrderPage`** *(response)*: `items*` (`list[Order]`), `has_next_page*` (`bool`), `next_cursor*` (`str | None`).
- **`OrderDeliver`** *(request)*: `content` (`str | None`, max 2000), `fields` (`dict[str, str | None] | None`, values max 2000), `reveal_required` (`bool | None`; forced `True` for `seller_api` and mandatory-recording sections).
- **`OrderCancel`** *(request)*: `reason*` (`str`, 3–500 chars after trim).

#### `izimarket.models.chats`

- **`ChatMessageImage`** *(response)*: `status*` (`ImageUploadStatus | str`), `url*` (`str`, short-lived signed URL), `width*` (`int`), `height*` (`int`).
- **`ChatMessageAttachment`** *(response)*: `type*` (`str`), `id*` (`str` — plain string, not `UUID`), `available*` (`bool`).
- **`ChatMessageReplyRef`** *(response)*: `id*` (`UUID`), `seq*` (`int`).
- **`ChatMessageSystemInfo`** *(response)*: `event*` (`str`), `label*` (`str`, localized).
- **`ChatMessage`** *(response)*: `id*` (`UUID`), `seq*` (`int`, may have gaps when staff/AI hides messages), `type*` (`ChatMessageType | str`), `author*` (`ChatMessageAuthor | str`), `staff_role*` (`ChatStaffRole | str | None`), `text*` (`str | None`; `U+FFFC` marks image positions), `images*` (`list[ChatMessageImage | None]`; `None` for removed images), `attachments*` (`list[ChatMessageAttachment]`), `reply_to*` (`ChatMessageReplyRef | None`), `automatic*` (`bool`), `edited_at*` (`datetime | None`), `deleted*` (`bool`), `redacted*` (`bool`), `withheld*` (`bool`, placeholder for counterpart's private arbiter message), `visibility*` (`ChatMessageVisibility | str | None`), `system*` (`ChatMessageSystemInfo | None`), `read_by_counterpart*` (`bool | None`), `client_message_id*` (`UUID | None`), `created_at*` (`datetime`).
- **`ChatCounterpart`** *(response)*: `id*` (`UUID`), `number*` (`int`), `username*` (`str`), `verified_seller*` (`bool`).
- **`ChatOrderRef`** *(response)*: `id*` (`UUID`), `title*` (`str | None`), `role*` (`ChatOrderRole | str`).
- **`Chat`** *(response)*: `id*` (`UUID`), `type*` (`ChatType | str`), `created_at*` (`datetime`), `counterpart*` (`ChatCounterpart | None`), `order*` (`ChatOrderRef | None`), `last_seq*` (`int`), `last_read_seq*` (`int`), `counterpart_last_read_seq*` (`int`), `unread_count*` (`int`), `last_message*` (`ChatMessage | None`), `last_message_at*` (`datetime`).
- **`ChatDetail`** *(response, extends `Chat`)*: adds `can_write*` (`bool`), `write_blocked_reason*` (`ChatWriteBlockedReason | str | None`), `can_send_images*` (`bool`), `images_blocked_reason*` (`str | None`, may also be `"chat_images_not_allowed"`).
- **`ChatPage`** *(response)*: `items*` (`list[Chat]`), `has_next_page*` (`bool`), `next_cursor*` (`str | None`).
- **`ChatMessagePage`** *(response)*: `items*` (`list[ChatMessage]`), `has_next_page*` (`bool`), `next_cursor*` (`str | None`), `last_read_seq*` (`int`), `counterpart_last_read_seq*` (`int`).
- **`ChatMessageCreate`** *(request)*: `text` (`str | None`, max 4000; required without `images`), `images` (`list[UUID] | None`, max 10 unique, order chats only, 1 `U+FFFC` per image), `reply_to_id` (`UUID | None`), `client_message_id` (`UUID | None`, permanent idempotency key).
- **`ChatRead`** *(request)*: `seq` (`int | None`, `0..2147483647`).
- **`ChatReadMarker`** *(response)*: `last_read_seq*` (`int`), `unread_count*` (`int`).

#### `izimarket.models.analytics`

- **`AnalyticsPeriod`** *(response)*: `from_date*` (`date`, wire alias `"from"`), `to*` (`date`), `days*` (`int`), `previous_from*` (`date`), `previous_to*` (`date`), `timezone*` (`str`).
- **`Analytics`** *(response)*: `period*` (`AnalyticsPeriod`), `metrics*` (`list[str]`), `sections*` (`list[str]`), `current*` (`dict[str, Any]`, money as `Money`), `previous*` (`dict[str, Any]`), `days` (`list[dict[str, Any]] | None`), `top_products` (`list[dict[str, Any]] | None`).
- **`AnalyticsMetricItem`** *(response)*: `key*` (`str`), `label*` (`str`), `group*` (`str | None`), `group_label*` (`str | None`).
- **`AnalyticsSectionItem`** *(response)*: `key*` (`str`), `label*` (`str`).
- **`AnalyticsPeriodLimits`** *(response)*: `default_days*` (`int`), `max_days*` (`int`).
- **`AnalyticsCatalog`** *(response)*: `metrics*` (`list[AnalyticsMetricItem]`), `sections*` (`list[AnalyticsSectionItem]`), `period*` (`AnalyticsPeriodLimits`).

#### `izimarket.models.webhooks`

- **`WebhookEndpoint`** *(response)*: `url*` (`str`), `events*` (`list[str]`; empty = all), `enabled*` (`bool`), `disabled_reason*` (`str | None`, `"failing"` after 3 days of failures), `failing_since*` (`datetime | None`), `created_at*` (`datetime`), `updated_at*` (`datetime`).
- **`WebhookEndpointPut`** *(request)*: `url*` (`str`, max 2048, `https://`, public IPv4 host, port `443` or `1024–65535`), `events` (`list[WebhookEventType | str] | None`, unique), `enabled` (`bool | None`, server default `True`).
- **`PingResult`** *(response)*: `event_id*` (`UUID`), `delivered*` (`bool`), `response_status*` (`int | None`), `duration_ms*` (`int`), `failure*` (`PingFailure | str | None`), `response_body*` (`str | None`, up to 1 KB).
- **`WebhookLastAttempt`** *(response)*: `response_status*` (`int | None`), `duration_ms*` (`int`), `failure*` (`WebhookAttemptFailure | str | None`), `outcome*` (`WebhookAttemptOutcome | str | None`), `created_at*` (`datetime`).
- **`WebhookDelivery`** *(response)*: `id*` (`UUID`), `event_id*` (`UUID`), `type*` (`str`), `status*` (`WebhookDeliveryStatus | str`), `attempts*` (`int`), `url*` (`str`), `occurred_at*` (`datetime`), `created_at*` (`datetime`), `last_attempt_at*` (`datetime | None`), `next_attempt_at*` (`datetime | None`), `delivered_at*` (`datetime | None`), `last_attempt*` (`WebhookLastAttempt | None`).
- **`WebhookDeliveryPage`** *(response)*: `items*` (`list[WebhookDelivery]`), `has_next_page*` (`bool`), `current_page*` (`int`).
- **`WebhookAttempt`** *(response)*: `attempt*` (`int`), `url*` (`str`), `response_status*` (`int | None`), `duration_ms*` (`int`), `failure*` (`WebhookAttemptFailure | str | None`), `response_body*` (`str | None`, up to 1 KB; always `"***"` for `order.delivery_requested`), `outcome*` (`WebhookAttemptOutcome | str | None`), `created_at*` (`datetime`).
- **`WebhookEventEnvelope`** *(response)*: `id*` (`UUID`), `type*` (`str`), `api_version*` (`str`, e.g. `"2026-10"`), `occurred_at*` (`datetime`), `data*` (`dict[str, Any]`).
- **`WebhookDeliveryDetail`** *(response)*: `delivery*` (`WebhookDelivery`), `event*` (`WebhookEventEnvelope`), `attempts*` (`list[WebhookAttempt]`).

---

## Errors, Headers, and Secrets

### Exception Hierarchy

All SDK exceptions inherit from `izimarket.IziMarketError`. `httpx` transport failures are wrapped via `raise ... from exc` (preserving the original exception on `__cause__`). API `422` refusals raise `APIValidationError` (distinct from Pydantic's `ValidationError`).

```text
IziMarketError
├── TransportError
│   ├── APITimeoutError              (request timeout)
│   └── APIConnectionError           (network / TLS / connection failure)
├── ResponseDecodeError              (invalid/empty JSON, broken envelope, unexpected status, schema ValidationError)
├── WebhookVerificationError         (in izimarket.webhooks)
└── IziMarketAPIError                (fallback for unknown codes, 503 storage_unavailable, 5xx, proxy HTML)
    ├── AuthenticationError          (401 / public_api_key_invalid)
    ├── ForbiddenError               (403)
    │   ├── ScopeMissingError        (public_api_scope_missing; exposes .scope)
    │   ├── AccountBlockedError      (account_blocked)
    │   ├── AccountEmailError        (account_email_required, account_email_unverified)
    │   └── SalesRestrictedError     (sales_restricted)
    ├── NotFoundError                (404; all *_not_found codes)
    ├── ConflictError                (409)
    │   ├── IdempotencyConflictError   (public_api_idempotency_conflict, message_idempotency_conflict)
    │   ├── IdempotencyInProgressError (public_api_idempotency_in_progress)
    │   └── StaleVersionError          (stale_version)
    ├── APIValidationError           (422)
    │   └── VariantExpectedError     (product_variant_expected; exposes .add_variant)
    ├── RateLimitError               (429)
    └── MaintenanceError             (503 site_maintenance only; exposes .return_at)
```

Specific `data.code` values take precedence over HTTP status codes, with `IziMarketAPIError` as fallback. HTTP `503` maps to `MaintenanceError` **only** when `code == "site_maintenance"` (so `503 storage_unavailable` raises `IziMarketAPIError`).

### Attributes on `IziMarketAPIError`

| Attribute | Type | Source |
| --- | --- | --- |
| `status_code` | `int` | HTTP status code |
| `code` | `str \| None` | `data.code` |
| `message` | `str` | `data.message` (redacted), raw body text, or `"HTTP <code>"` |
| `details` | `dict[str, Any]` | All keys in `data` besides `code` and `message` |
| `metadata` | `ResponseMetadata \| None` | Parsed response metadata |
| `log_id` | `int \| None` | `X-Log-Id` |
| `retry_after` | `RetryAfter \| None` | `Retry-After` |
| `rate_limit` | `RateLimitState \| None` | Dynamically parsed `X-RateLimit[-<Bucket>]-*` headers |
| `idempotent_replayed` | `bool` | `Idempotent-Replayed: true` |
| `raw_data` | `Any` | Decoded JSON payload or raw text |

`ResponseDecodeError` also exposes `message`, `status_code`, `metadata`, `log_id`, and `rate_limit`.

### Complete Error Code Reference

All **69 refusal codes** declared in the API specification:

| Code | HTTP | SDK Exception | Extra `data.*` Keys | Meaning |
| --- | --- | --- | --- | --- |
| `public_api_key_invalid` | `401` | `AuthenticationError` | — | Missing, malformed, unknown, expired, or revoked key. Do not retry. |
| `public_api_scope_missing` | `403` | `ScopeMissingError` | `scope` | Key lacks the required scope (`exc.scope`). |
| `account_blocked` | `403` | `AccountBlockedError` | `reason`, `ends_at` | Key owner account is blocked. |
| `account_email_required` | `403` | `AccountEmailError` | `account_status` | Owner has no email address configured. |
| `account_email_unverified` | `403` | `AccountEmailError` | `account_status` | Owner's email address is unverified. |
| `sales_restricted` | `403` | `SalesRestrictedError` | `kind`, `reason`, `ends_at` | Active selling restriction ("No sales"). |
| `seller_not_verified` | `403` | `ForbiddenError` | — | Subcategory requires a verified seller. |
| `user_blocked` | `403` | `ForbiddenError` | — | You have blocked the counterpart in a direct chat. |
| `blocked_by_user` | `403` | `ForbiddenError` | — | Counterpart has blocked you in a direct chat. |
| `product_not_found` | `404` | `NotFoundError` | — | Missing, deleted, or foreign product. |
| `product_group_not_found` | `404` | `NotFoundError` | — | Missing, foreign, or disbanded product group. |
| `subcategory_not_found` | `404` | `NotFoundError` | — | Missing, closed, or hidden subcategory. |
| `upload_not_found` | `404` | `NotFoundError` | — | Missing or foreign media/chat upload. |
| `stock_item_not_found` | `404` | `NotFoundError` | — | Missing stock unit on this product. |
| `order_not_found` | `404` | `NotFoundError` | — | Missing, foreign, or buyer-side order. |
| `conversation_not_found` | `404` | `NotFoundError` | — | Missing, foreign, support, or self chat. |
| `webhook_endpoint_not_found` | `404` | `NotFoundError` | — | No webhook URL configured. |
| `webhook_delivery_not_found` | `404` | `NotFoundError` | — | Missing, foreign, or expired delivery record. |
| `public_api_idempotency_conflict` | `409` | `IdempotencyConflictError` | — | `Idempotency-Key` reused with a different request. |
| `message_idempotency_conflict` | `409` | `IdempotencyConflictError` | — | `client_message_id` reused with different message content. |
| `public_api_idempotency_in_progress` | `409` | `IdempotencyInProgressError` | `retry_after` | First request with this `Idempotency-Key` is still running. |
| `stale_version` | `409` | `StaleVersionError` | — | Optimistic concurrency version mismatch; re-read and retry. |
| `public_api_bulk_in_progress` | `409` | `ConflictError` | `retry_after` | Concurrent bulk batch limit reached. |
| `product_already_grouped` | `409` | `ConflictError` | — | Product already belongs to another group. |
| `product_state_invalid` | `409` | `ConflictError` | `product_status` | Action not allowed in the product's current status. |
| `drafts_limit_reached` | `409` | `ConflictError` | `limit`, `used`, `adding` | Draft limit reached (variants count individually). |
| `delivery_mode_conflict` | `409` | `ConflictError` | — | Product already uses stock or a reusable unit. |
| `seller_api_webhook_required` | `409` | `ConflictError` | — | Enable a webhook with `order.delivery_requested` first. |
| `seller_site_required` | `409` | `ConflictError` | — | Approved domain and link template required (Developer portal). |
| `stock_item_not_available` | `409` | `ConflictError` | — | Stock unit already delivered and cannot be deleted. |
| `order_state_invalid` | `409` | `ConflictError` | `current_status`, `awaiting` | Order is not in the required status for this transition. |
| `conversation_read_only` | `409` | `ConflictError` | — | Order closed more than 72 hours ago. |
| `direct_reply_awaited` | `409` | `ConflictError` | — | Five consecutive messages sent in a direct dialog without reply. |
| `chat_images_not_allowed` | `409` | `ConflictError` | — | Images disabled in this chat or platform-wide. |
| `upload_already_claimed` | `409` | `ConflictError` | — | Upload is already attached to another message/object. |
| `webhook_signing_key_missing` | `409` | `ConflictError` | — | Issue an `izs_…` signing key in Developer portal → Webhooks. |
| `webhook_delivery_in_progress` | `409` | `ConflictError` | — | Delivery attempt is still in flight. |
| `webhook_endpoint_disabled` | `409` | `ConflictError` | — | Enable the webhook URL via `PUT /webhook` before redelivering. |
| `validation_failed` | `422` | `APIValidationError` | `errors` | Field validation error (`data.errors` maps field names to lists of messages). |
| `product_variant_expected` | `422` | `VariantExpectedError` | `add_variant`, `axis`, `axis_value`, `axis_label`, `similar` | Add as a variant of an existing product (`exc.add_variant`). |
| `public_api_idempotency_key_invalid` | `422` | `APIValidationError` | — | `Idempotency-Key` fails `^[A-Za-z0-9_-]{8,120}$`. |
| `price_out_of_range` | `422` | `APIValidationError` | — | Price outside subcategory bounds. |
| `price_below_minimum_commission` | `422` | `APIValidationError` | — | Price below platform minimum commission. |
| `subcategory_not_available` | `422` | `APIValidationError` | — | Subcategory missing or closed for sale. |
| `image_not_available` | `422` | `APIValidationError` | — | Upload expired, foreign, or already used. |
| `too_many_images` | `422` | `APIValidationError` | — | More images than allowed. |
| `stop_phrase_found` | `422` | `APIValidationError` | `field`, `errors` | Forbidden phrase found in text/reason. |
| `min_order_quantity_not_supported` | `422` | `APIValidationError` | — | Custom minimum order applies only to `currency` and `stock`. |
| `quantity_managed_by_stock` | `422` | `APIValidationError` | — | Manage quantity via `client.stock` instead. |
| `product_group_mixed` | `422` | `APIValidationError` | — | Products belong to different subcategories. |
| `product_group_axis_missing` | `422` | `APIValidationError` | — | Subcategory has no `group_axis: true` field. |
| `product_group_axis_value_missing` | `422` | `APIValidationError` | — | A product has no value for the axis field. |
| `product_group_axis_taken` | `422` | `APIValidationError` | — | Duplicate axis value in the group. |
| `stock_items_invalid` | `422` | `APIValidationError` | `lines` | Invalid stock units under `on_invalid="reject"`. |
| `stock_limit_exceeded` | `422` | `APIValidationError` | `limit`, `available` | Stock batch exceeds remaining capacity. |
| `stock_not_supported` | `422` | `APIValidationError` | — | Subcategory does not support stock auto-delivery. |
| `unsupported_image` | `422` | `APIValidationError` | — | File is not JPEG, PNG, or WebP. |
| `image_too_large` | `422` | `APIValidationError` | — | File exceeds size limit (10 MB). |
| `image_too_many_pixels` | `422` | `APIValidationError` | — | Image dimensions exceed allowed pixels. |
| `animated_image_not_allowed` | `422` | `APIValidationError` | — | Animated images are rejected. |
| `upload_kind_mismatch` | `422` | `APIValidationError` | — | Upload was created for a different purpose (e.g. `POST /media` used in chat). |
| `cancel_reason_required` | `422` | `APIValidationError` | — | Cancellation `reason` is missing or whitespace-only. |
| `webhook_url_not_public` | `422` | `APIValidationError` | — | Webhook URL did not resolve or points to a private/internal address. |
| `too_many_requests` | `429` | `RateLimitError` | — | Seller, write, order, bad-key, chat, ping, or redeliver rate limit exceeded. |
| `public_api_bulk_queue_full` | `429` | `RateLimitError` | `retry_after` | AI review queue full for `bulk_create`; idempotency key stays free. |
| `upload_quota_exceeded` | `429` | `RateLimitError` | `exceeded`, `limit`, `used`, `window_seconds`, `retry_at`, `retry_after` | Sliding 24-hour upload count or byte quota exhausted. |
| `webhook_url_change_limit` | `429` | `RateLimitError` | `retry_after` | Daily limit of 10 webhook URL changes exceeded. |
| `site_maintenance` | `503` | `MaintenanceError` | `return_at` | Platform closed for maintenance. |
| `storage_unavailable` | `503` | `IziMarketAPIError` | — | File storage temporarily unavailable; retry later. |

Additional codes referenced inside endpoint specifications and bulk row outcomes:

- **CS2 showcase (`422`):** `cs2_item_ambiguous`, `cs2_item_unknown`, `cs2_item_required`, `cs2_lot_not_showcase`.
- **Bulk-create row errors (`results[].error.code`):** `public_api_bulk_item_not_processed` (item skipped after 5s timeout or prior failure; resend in new batch with new key), `server_error`.
- **Buyer-side statuses mentioned in docs:** `product_out_of_stock`, `shop_closed` (returned to buyers attempting purchase).

### Response Metadata and Headers

`ApiResponse[T]` (`.raw` / `request_raw()`) and `ConditionalResponse[T]` (`catalog.subcategory_schema`) attach `metadata: ResponseMetadata`:

- `status_code: int`
- `headers: Mapping[str, str]` — raw response headers as returned by the server.
- `log_id: int | None` — `X-Log-Id` (`1 .. 9007199254740991`).
- `rate_limit: RateLimitState | None` — `buckets: Mapping[str, RateLimitBucket]` populated dynamically from any header matching `X-RateLimit[-<Bucket>]-(Limit|Remaining|Reset)` (case-insensitive). Convenience properties `.default`, `.write`, and `.orders` read from `.buckets`. Each `RateLimitBucket` has `limit: int | None`, `remaining: int | None`, `reset: int | None` (UNIX timestamp).
- `retry_after: RetryAfter | None` — `raw: str`, `seconds: int | None` (delay-seconds), `retry_at: datetime | None` (RFC 9110 HTTP-date normalized to UTC).
- `idempotent_replayed: bool` — `True` when `Idempotent-Replayed: true` (case-insensitive).
- `etag: str | None`, `vary: str | None` — conditional GET headers.

Because response headers vary across endpoints on `429` and `503` (for example, `POST /media` may omit `X-RateLimit-*` on `429` and return no headers on `503`), always treat metadata fields as optional.

| Header | Direction | Description |
| --- | --- | --- |
| `Authorization` | request | `Bearer izp_…` seller API key. |
| `Accept-Language` | request | Optional `ru` or `en` for localized messages, catalog names, analytics, and system labels. |
| `Idempotency-Key` | request | `^[A-Za-z0-9_-]{8,120}$`; 24h seller-scoped replay protection on 8 write endpoints. |
| `If-None-Match` | request | Previous `ETag` sent to `catalog.subcategory_schema`. |
| `X-RateLimit-Limit` / `Remaining` / `Reset` | response | General seller window (default 300/min). |
| `X-RateLimit-Write-Limit` / `Remaining` / `Reset` | response | Write window (default 60/min; excludes order deliver/cancel/refund). |
| `X-RateLimit-Orders-Limit` / `Remaining` / `Reset` | response | Orders window (60/min; deliver/cancel/refund only). |
| `Retry-After` | response | Delay-seconds (or HTTP-date) to wait before retrying. |
| `X-Log-Id` | response | Opaque positive integer linking to the Developer portal «Request log». |
| `Idempotent-Replayed` | response | `"true"` when an idempotent request replayed an earlier response. |
| `ETag` | response | Schema version validator on `catalog.subcategory_schema` (`200` and `304`). |
| `Vary` | response | `"Accept-Language"` on `catalog.subcategory_schema` (`200`). |

### Secret Safety

- `repr(client)` masks the API key: `IziMarketClient(base_url='https://api.izi.market', api_key='***')`.
- `izp_…`, `izs_…`, and `Bearer <token>` values are redacted to `***` in API and transport exception messages.
- `ResponseMetadata.headers` retains raw server response headers unmodified.

---

## Explicit Helpers

These modules live outside the client and execute only when invoked explicitly.

### Pagination (`izimarket.pagination`)

Each of the three API pagination shapes has sync and async helpers for both pages and flattened items:

| Shape | Endpoints | Page Helpers | Item Helpers |
| --- | --- | --- | --- |
| Cursor (`has_next_page`, `next_cursor`) | `orders.list`, `chats.list`, `chats.list_messages` | `iter_cursor_pages`, `aiter_cursor_pages` | `iter_cursor_items`, `aiter_cursor_items` |
| Numbered (`has_next_page`, `current_page`) | `products.list`, `webhooks.list_deliveries` | `iter_pages`, `aiter_pages` | `iter_page_items`, `aiter_page_items` |
| Stateless (`has_next_page` only) | `stock.list` (`StockPage` omits `current_page`) | `iter_stateless_pages`, `aiter_stateless_pages` | `iter_stateless_items`, `aiter_stateless_items` |

- Structural protocols exported: `CursorPageProtocol`, `NumberedPageProtocol`, `StatelessPageProtocol`.
- Cursor helpers stop when `has_next_page` is `False`, `next_cursor` is `None`, or a cursor repeats.
- Numbered helpers stop when `has_next_page` is `False` or `current_page + 1 <= requested_page`.
- All iterators accept `max_pages: int | None = None`, plus `start_cursor: str | None = None` (cursor) or `start_page: int = 1` (numbered/stateless).

```python
import izimarket

for order in izimarket.pagination.iter_cursor_items(
    lambda cur: client.orders.list(cursor=cur, status="paid")
):
    print(order.id, order.amount.amount_minor)

for product in izimarket.pagination.iter_page_items(
    lambda page: client.products.list(page=page)
):
    print(product.id, product.title)

for unit in izimarket.pagination.iter_stateless_items(
    lambda page: client.stock.list(product_id, page=page)
):
    print(unit.id, unit.status)
```

### Retries (`izimarket.retry`)

Wrap an individual read or idempotent call explicitly:

```python
import izimarket

policy = izimarket.retry.RetryPolicy(
    max_attempts=3,
    retry_on_statuses=frozenset({429, 503}),
    retry_on_transport=True,
    base_delay=0.5,
    max_delay=60.0,
    respect_retry_after=True,
)

owner = izimarket.retry.call_with_retry(client.key.me, policy=policy)
```

Async equivalent: `await izimarket.retry.async_call_with_retry(lambda: client.key.me(), policy=policy)`. `compute_retry_delay(attempt, policy=..., retry_after=..., now=...)` is also exported.

- Retries only `IziMarketAPIError` with `status_code` in `retry_on_statuses` (default: `{429, 503}`), or `TransportError` when `retry_on_transport=True`.
- Honors parseable `Retry-After` (`seconds` or HTTP-date) capped at `max_delay` when `respect_retry_after=True`; otherwise uses exponential backoff `base_delay * 2**(attempt - 1)` capped at `max_delay`.
- `sleep` is injectable (`time.sleep` / `asyncio.sleep` by default).
- Only wrap write calls if they accept and supply an `Idempotency-Key` (or are documented safe to retry like `orders.cancel` / `orders.refund`).

### Incoming Webhooks (`izimarket.webhooks`)

Incoming webhooks are signed with your seller **webhook signing key (`izs_…`)**, separate from REST API bearer keys (`izp_…`).

Exported symbols:

- `HmacSignatureVerifier(*, tolerance_seconds=300, clock=None)`
- `verify_signature(*, body, headers, signing_key, tolerance_seconds=300, clock=None)`
- `SignatureVerifier` (`Protocol`)
- `WebhookVerificationError(IziMarketError)`
- Constants:
  - `SIGNATURE_HEADER = "X-IziMarket-Signature"`
  - `TIMESTAMP_HEADER = "X-IziMarket-Timestamp"`
  - `EVENT_HEADER = "X-IziMarket-Event"`
  - `EVENT_ID_HEADER = "X-IziMarket-Event-Id"`
  - `DELIVERY_ID_HEADER = "X-IziMarket-Delivery-Id"`
  - `WEBHOOK_USER_AGENT = "IziMarket-Webhooks/1.0"`
  - `DEFAULT_TOLERANCE_SECONDS = 300`

Verification algorithm:

1. Concatenate raw `X-IziMarket-Timestamp` value, `"."`, and the **raw request body bytes** (prior to JSON parsing).
2. Compute lowercase hex `HMAC-SHA256` with your `izs_…` signing key.
3. Compare in constant time against every `v1=<hex>` entry in `X-IziMarket-Signature` (comma-separated for 24 hours during key rotation; unknown version tags are ignored).
4. Reject timestamps outside `tolerance_seconds` (5 minutes by default; pass `tolerance_seconds=None` to disable).

```python
import izimarket

try:
    izimarket.webhooks.verify_signature(
        body=raw_body,
        headers=request_headers,
        signing_key=signing_key,
    )
except izimarket.webhooks.WebhookVerificationError:
    return 401

event_id = request_headers.get(izimarket.webhooks.EVENT_ID_HEADER)
# Deduplicate repeats in your own storage by event_id
```

#### Operational Notes

- **Shared egress IP:** webhooks originate over IPv4 from a shared outbound gateway used for all sellers. Always verify `X-IziMarket-Signature` rather than relying on an IP allowlist.
- **Deduplication:** store processed `X-IziMarket-Event-Id` values. Redeliveries keep the same body and `event.id` while assigning a new `X-IziMarket-Delivery-Id`.
- **Retries & auto-disable:** failed deliveries retry **8 times over ~3 days** before becoming `dead`. Endpoints failing continuously for **3 days** are automatically disabled (`disabled_reason="failing"`).
- **Event envelope:** `{id, type, api_version, occurred_at, data}` (`WebhookEventEnvelope`).

#### Webhook Event Types

All 23 catalog event types in `WebhookEventType`:

| Group | Event Types |
| --- | --- |
| Products | `product.status_changed`, `product.moderation.approved`, `product.moderation.rejected`, `product.removed`, `product.restored`, `product.needs_update`, `product.relocated`, `product.price_changed` |
| Stock | `product.stock.depleted`, `product.stock.low`, `product.stock.replenished` |
| Orders | `order.created`, `order.delivered`, `order.redelivered`, `order.disputed`, `order.completed`, `order.refunded`, `order.payout_released`, `order.delivery_requested` |
| Chats | `message.created` |
| Account | `account.warning`, `account.restricted`, `account.restriction_lifted` |

---

## Runnable Examples

Each script in `docs/examples/` reads your seller key from `IZIMARKET_API_KEY` (except `09_verify_webhook.py`, which runs offline using `IZIMARKET_WEBHOOK_SECRET`):

| Example | What It Demonstrates |
| --- | --- |
| [`01_introduction.py`](examples/01_introduction.py) | Sync quickstart: `key.me()`, `account.get()`, `account.balance()`, `.raw` headers, minor-unit formatting |
| [`02_async_introduction.py`](examples/02_async_introduction.py) | Async quickstart: `AsyncIziMarketClient` and concurrent reads with `asyncio.gather` |
| [`03_browse_catalog.py`](examples/03_browse_catalog.py) | `catalog.tree()`, `accept_language`, seller schema fields, `If-None-Match` / `304 Not Modified` |
| [`04_manage_products.py`](examples/04_manage_products.py) | `iter_page_items`, draft create, `set_price` / `set_quantity`, `StaleVersionError`, delete |
| [`05_bulk_update_prices.py`](examples/05_bulk_update_prices.py) | Warehouse price sync with `bulk_update` (dry-run by default), handling `UnknownVariant` |
| [`06_manage_stock.py`](examples/06_manage_stock.py) | `stock.add` with `idempotency_key` and skipped rejections, `iter_stateless_items`, `bulk_delete` |
| [`07_fulfill_orders.py`](examples/07_fulfill_orders.py) | `iter_cursor_items`, explicit `call_with_retry`, `orders.raw.deliver` (`X-RateLimit-Orders-*`) |
| [`08_reply_to_chats.py`](examples/08_reply_to_chats.py) | Async unread chats (`aiter_cursor_items`), `can_write`, `send_message`, `mark_read` |
| [`09_verify_webhook.py`](examples/09_verify_webhook.py) | Incoming HMAC-SHA256 `verify_signature`, `WebhookEventEnvelope`, deduplication header, rejection check |
| [`10_errors_and_retries.py`](examples/10_errors_and_retries.py) | Explicit `RetryPolicy`, `call_with_retry`, and typed exception handling |
| [`11_list_products.py`](examples/11_list_products.py) | Read-only listing of seller products with `status` / `search` / `sort` filters and `iter_page_items` |
| [`12_list_orders.py`](examples/12_list_orders.py) | Read-only listing of seller sales/orders with `status` / date-range filters and `iter_cursor_items` |
