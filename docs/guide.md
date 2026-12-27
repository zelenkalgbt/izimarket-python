# Concepts & Client Guide

[← Documentation Index](README.md)

This page explains how `izimarket` interacts with the IziMarket Seller Public API and how to configure, close, and inspect `IziMarketClient` and `AsyncIziMarketClient`.

## Contents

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
- [Client Configuration](#client-configuration)
- [Lifecycle and Context Managers](#lifecycle-and-context-managers)
- [Inspecting Response Metadata (`.raw`)](#inspecting-response-metadata-raw)
- [Conditional Requests (`If-None-Match` / `304`)](#conditional-requests-if-none-match--304)
- [Direct Requests (`request()` and `request_raw()`)](#direct-requests-request-and-request_raw)

---

## SDK Design Principles

Every action taken by the SDK is triggered explicitly by caller code:

- **One HTTP request per call:** no automatic retries unless you call [`izimarket.retry`](helpers.md#retries-izimarketretry).
- **No automatic sleeping or throttling:** `X-RateLimit-*` and `Retry-After` headers are exposed on response metadata and exceptions.
- **No background tasks, threads, or global mutable state:** client state lives on each client instance.
- **No response caching:** responses are returned directly. Pass `if_none_match` on `catalog.subcategory_schema` to use HTTP `304`.
- **No generated `Idempotency-Key` values:** idempotent methods accept `idempotency_key` only when passed explicitly.
- **No injected `Accept-Language` header:** `Accept-Language` is sent only when passed to the client constructor or per-call parameter.
- **Separate helper modules:** pagination iterators, retry helpers, and webhook HMAC verification live in [`izimarket.pagination`, `izimarket.retry`, and `izimarket.webhooks`](helpers.md).

## Authentication and API Keys

Every request sends the seller API key as a bearer token:

```http
Authorization: Bearer izp_…
```

Seller keys are issued in the IziMarket Developer portal with a lifetime of **30, 90, or 365 days**. The secret is displayed once at creation time.

- An absent, malformed, unknown, expired, or revoked key returns `401 public_api_key_invalid` (`AuthenticationError`).
- Do not retry on `401`: an expired or revoked key remains invalid until a new key is issued.
- Failed key attempts are rate-limited to **20 requests per minute** per client network address.

## Scopes

Scopes are selected when creating a key and cannot be modified afterwards. Chat scopes, `orders:cancel`, and `orders:refund` require explicit selection during key creation.

| Scope | Grants Access To | Notes |
| --- | --- | --- |
| *(any valid key)* | `GET /me` (`client.key.me`) | Available to every valid key regardless of scopes. |
| `account:read` | `GET /account` | Public seller profile. |
| `balance:read` | `GET /balance` | Wallet balance (no payout endpoints exist in the public API). |
| `catalog:read` | `GET /catalog/tree`, `GET /catalog/subcategories/{subcategory}/schema` | Open categories, subcategories, and field schemas. |
| `products:read` | `GET /products`, `GET /products/{product}`, `GET /products/groups/{group}` | Reading own listings and variant groups. |
| `products:write` | Product/group/variant writes, bulk operations, `POST /media`, `GET /media/{upload}` | Required for `GET /media/{upload}` as well as uploads. |
| `stock:read` | `GET /products/{product}/stock` | Listing auto-delivery stock units. |
| `stock:write` | `POST /products/{product}/stock`, `POST .../bulk-delete`, `DELETE .../stock/{item}` | Adding and removing stock units. |
| `orders:read` | `GET /orders`, `GET /orders/{order}` | Reading own sales (excludes buyer-side purchases). |
| `orders:write` | `POST /orders/{order}/deliver` | Delivering orders. Keys issued before 20.10.2026 lack this scope. |
| `orders:cancel` | `POST /orders/{order}/cancel` | Separate from `orders:write`. Keys issued before 28.11.2026 lack this scope. |
| `orders:refund` | `POST /orders/{order}/refund` | Refunding disputed orders. |
| `chats:read` | `GET /chats`, `GET /chats/{chat}`, `GET /chats/{chat}/messages` | Reading direct dialogs and order chats. |
| `chats:write` | `POST /chats/media`, `POST /chats/{chat}/messages`, `POST /chats/{chat}/read` | Uploading chat images, replying, and marking read. |
| `analytics:read` | `GET /analytics`, `GET /analytics/metrics` | Seller analytics report and metric catalog. |
| `webhooks` | All `/webhook` and `/webhook/deliveries` endpoints | Managing webhook config, ping, delivery log, and redelivery. |

- Keys issued before **14.10.2026** carry only the initial six scopes (no write, stock, catalog, order delivery, or cancellation); issue a new key to access newer endpoints.
- Calling an endpoint without its required scope raises `ScopeMissingError` (`403 public_api_scope_missing`) with the missing scope name in `exc.scope` (`data.scope`).
- A blocked key owner receives `AccountBlockedError` (`403 account_blocked`). An owner without a confirmed email receives `AccountEmailError` (`403 account_email_required` or `403 account_email_unverified`).

## Response Envelope and Localization

- **Success:** `{"data": ..., "status": true}`. The SDK unwraps `data` into typed models (`204 No Content` returns `None`; `304 Not Modified` returns `ConditionalResponse` with `data=None`).
- **Refusal:** `{"data": {"message": "...", "code": "...", ...}, "status": false}`. Branch application logic on `exc.code`, not on localized `exc.message` text.
- **Localization:** `message` and localized catalog, analytics, and system labels respond to `Accept-Language` (`"ru"` or `"en"`). Configure `accept_language` on the client or per-call where supported.

## Rate Limits

Rate-limit windows are **shared across all API keys owned by the same seller**:

| Window | Default Limit | Response Headers | Applies To |
| --- | --- | --- | --- |
| Seller (general) | **300 req/min** | `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` | All authenticated API responses. |
| Write | **60 places/min** | `X-RateLimit-Write-Limit`, `X-RateLimit-Write-Remaining`, `X-RateLimit-Write-Reset` | All `POST`, `PUT`, `PATCH`, `DELETE` except order delivery, cancellation, and dispute refund. |
| Orders | **60 req/min** | `X-RateLimit-Orders-Limit`, `X-RateLimit-Orders-Remaining`, `X-RateLimit-Orders-Reset` | `POST /orders/{order}/deliver`, `/cancel`, `/refund`. Separate from general and write windows. |
| Bad API keys | **20 req/min** | `Retry-After` | Per client network address before authentication succeeds. |

Endpoint-specific limits:

- **Bulk weight:** `POST /products/bulk-update` and `POST /products/bulk-create` consume `⌈n / 10⌉` write-window places per request (for example, 100 updates consume 10 places; 50 creates consume 5 places).
- **Per-seller custom limits:** the platform can grant higher limits (up to **3,000 req/min**, **600 write places/min**, `bulk-update` batch size up to **500 rows**, `bulk-update` weight divisor up to **50**, and up to **2 concurrent update batches**). Read `X-RateLimit-Limit` and `X-RateLimit-Write-Limit` to inspect active limits. Custom weight divisors apply only to `bulk-update`; `bulk-create` always uses divisor `10`.
- **Chat messages:** shared with the website — **30 messages/min** and **2,000/day** per account, **10 messages/min** and **200/day** per chat. Refusals do not consume seller window slots.
- **Upload quotas:** sliding 24-hour window. Product images share the website product-photo quota. Chat images use a dedicated quota (**100 uploads** and **200 MB** per sliding 24 hours). Exceeding either returns `429 upload_quota_exceeded`.
- **Webhook URL changes:** maximum **10 URL changes per 24 hours** (shared with the Developer portal; returns `429 webhook_url_change_limit`). Only changing the URL counts (including the initial save).
- **Webhook ping:** maximum **6/min** and **100/day** per seller (shared with the Developer portal). Refusals do not consume seller window slots.
- **Webhook redeliver:** maximum **30/min** and **1,000/day** per seller (shared with the Developer portal). Refusals do not consume seller window slots.

Exceeding any window raises `RateLimitError` (`429`) with `Retry-After` when supplied by the server. Inspect `exc.rate_limit.write` and `exc.rate_limit.orders` to identify which bucket reached `0`.

## Request Log (`X-Log-Id`)

Responses recorded in the Developer portal's **Request log** include the `X-Log-Id` header:

- An opaque positive integer in `[1, 2^53 - 1]` (`9007199254740991`).
- **Not ordered chronologically:** do not compare or subtract log IDs to infer request ordering.
- Absence of `X-Log-Id` indicates no entry was logged.
- Retention: masked request/response bodies are stored for **3 days**; log rows are stored for **14 days**.

## Idempotency (`Idempotency-Key`)

Eight write endpoints accept the `Idempotency-Key` header:

1. `POST /api/public/v1/products` — optional (`products.create`)
2. `POST /api/public/v1/products/bulk-create` — **required** (`products.bulk_create`)
3. `POST /api/public/v1/products/groups` — optional (`products.create_group`)
4. `POST /api/public/v1/products/{product}/variants` — optional (`products.add_variant`)
5. `POST /api/public/v1/products/{product}/stock` — optional (`stock.add`)
6. `POST /api/public/v1/media` — optional (`media.upload`)
7. `POST /api/public/v1/chats/media` — optional (`chats.upload_image`)
8. `POST /api/public/v1/chats/{chat}/messages` — optional (`chats.send_message`; also accepts permanent `client_message_id` in the body)

Contract rules:

- Format: **8–120 characters**, Latin letters, digits, `-`, and `_` (`^[A-Za-z0-9_-]{8,120}$`). Invalid keys return `422 public_api_idempotency_key_invalid`.
- Scope and TTL: scoped to the seller, retained for **24 hours**.
- Same key + same request: returns the original response with `Idempotent-Replayed: true` (`metadata.idempotent_replayed is True`); no duplicate resource is created.
- Same key + different request: raises `IdempotencyConflictError` (`409 public_api_idempotency_conflict`).
- First request still executing: raises `IdempotencyInProgressError` (`409 public_api_idempotency_in_progress`, with `data.retry_after`).
- Error responses (`4xx`/`5xx`) do **not** consume the key, except a `200` response from `bulk-create` containing per-item failures, which does consume the key.

## Money, Numbers, and Time

- **Money:** represented as `Money(amount_minor: int, currency: str)` — integer minor units (kopecks of the rouble, where `100` equals `1.00 RUB`). Write fields (`price_minor`, `cost_minor`, `price_delta_minor`) also use integer kopecks. The server ignores the `X-Currency` header.
- **Time:** ISO 8601 UTC timestamps decode to `datetime`. Calendar dates (`YYYY-MM-DD`, such as analytics period bounds) decode to `date`.

## Product Variants and Moderation

One item offered in multiple terms, regions, or denominations must be listed as **variants of a single product** (`products.add_variant` or `products.create_group`), not as separate products.

In a subcategory whose schema defines a field with `group_axis: true`:

- Creating a product (`products.create`) or publishing a draft (`products.publish`) raises `VariantExpectedError` (`422 product_variant_expected`) when an `active` or `pending` product already exists that differs only by the axis value (same normalized title after ignoring digits, case, punctuation, and axis label words like `"day"`/`"days"`, and identical values for all other fields).
- `exc.add_variant` (`data.add_variant`) returns `{product_id, value, title}` pointing to the product to pass to `client.products.add_variant(...)`.
- Similar titles, matching fields under a different title, or matches against an off-sale (`hidden`) product succeed and include hints in `ProductDetail.warnings` (`product_variant_suggested`). Creating a draft includes `product_variant_expected` in `warnings`, and publishing that draft raises `422`.
- Exact duplicates (identical axis value) proceed to moderation.
- Moderation rejects duplicate separate listings; repeated violations trigger the **"No sales"** restriction (`SalesRestrictedError`, `403 sales_restricted`). Rejections emit the `product.moderation.rejected` webhook and set `Product.rejection_reason`.

## Maintenance

During platform maintenance, API endpoints raise `MaintenanceError` (`503 site_maintenance`) with `exc.return_at` (`data.return_at`) and `Retry-After` when the end time is known. HTTP `503` with `code == "storage_unavailable"` is a storage failure, not maintenance, and raises `IziMarketAPIError`.

---

## Client Configuration

The SDK provides two clients with identical method signatures:

- `izimarket.IziMarketClient` — synchronous (backed by `httpx.Client`)
- `izimarket.AsyncIziMarketClient` — asynchronous (backed by `httpx.AsyncClient`)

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

`AsyncIziMarketClient` accepts the same parameters with `http_client: httpx.AsyncClient | None = None`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `api_key` | `str` | required | Seller API key (`izp_…`). Masked in `repr()` and redacted in exception messages. Blank strings raise `ValueError`. |
| `base_url` | `str` | `"https://api.izi.market"` | Override for staging or mock servers. Trailing slashes are removed. |
| `timeout` | `float \| httpx.Timeout` | `30.0` | Timeout for the SDK-owned `httpx` client. Ignored when `http_client` is provided. Set to `60.0` or higher for `products.bulk_update`. |
| `accept_language` | `str \| None` | `None` | When set (for example `"ru"` or `"en"`), sent as `Accept-Language` on every request. Omitted when `None`. Can be overridden per call on `catalog.tree`, `catalog.subcategory_schema`, and `analytics.metrics`. |
| `http_client` | `httpx.Client \| httpx.AsyncClient \| None` | `None` | Caller-managed client for custom proxies, transports, TLS settings, or shared connection pooling. Never modified or closed by the SDK. |

## Lifecycle and Context Managers

Close SDK-owned clients when finished:

```python
import os

import izimarket

# Recommended: context manager
with izimarket.IziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
    owner = client.key.me()
    print(owner.username, owner.key.scopes)

# Manual close
client = izimarket.IziMarketClient(os.environ["IZIMARKET_API_KEY"])
try:
    owner = client.key.me()
finally:
    client.close()
```

Async equivalent:

```python
import asyncio
import os

import izimarket


async def main() -> None:
    async with izimarket.AsyncIziMarketClient(
        os.environ["IZIMARKET_API_KEY"]
    ) as client:
        owner = await client.key.me()
        print(owner.username, owner.key.scopes)


asyncio.run(main())
```

When `http_client` is supplied, `.close()` and `.aclose()` are no-ops and the caller's headers, `base_url`, and timeout remain unchanged. One pooled `httpx.Client` can therefore serve multiple `IziMarketClient` instances with distinct seller keys.

## Inspecting Response Metadata (`.raw`)

Every resource namespace provides a `.raw` attribute returning `ApiResponse[T]` with `.data` and `.metadata`:

```python
res = client.orders.raw.refund(order_id)
print(res.data.status)
print(res.metadata.status_code)  # 200
print(res.metadata.log_id)  # opaque int or None
print(res.metadata.idempotent_replayed)  # bool
if res.metadata.rate_limit and res.metadata.rate_limit.orders:
    print(res.metadata.rate_limit.orders.remaining)
```

## Conditional Requests (`If-None-Match` / `304`)

`client.catalog.subcategory_schema(...)` returns `ConditionalResponse[SubcategorySchema]`, and `.raw` returns `ApiResponse[ConditionalResponse[SubcategorySchema]]`:

```python
first = client.catalog.subcategory_schema(3)
assert first.data is not None

second = client.catalog.subcategory_schema(3, if_none_match=first.etag)
if second.not_modified:
    # second.data is None; ETag and metadata remain populated
    print("Unchanged:", second.etag)
else:
    assert second.data is not None
    print("Updated schema version:", second.data.version)
```

## Direct Requests (`request()` and `request_raw()`)

Use `client.request(...)` (returns unwrapped payload) or `client.request_raw(...)` (returns `ApiResponse[Any]`) to call endpoints not covered by typed resource methods, send undocumented fields, or read non-JSON responses. `UNSET`, `Unset`, `UnsetType`, `ResponseKind`, and `MultipartFile` are exported from top-level `izimarket`.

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
| `method` | required | HTTP method name (for example `"GET"`, `"POST"`, `"PATCH"`, `"DELETE"`). |
| `path` | required | Full path when `api_prefix=""` (for example `"/api/public/v1/me"`), or relative path when `api_prefix="/api/public/v1"`. Absolute `http://` or `https://` URLs are used verbatim. |
| `api_prefix` | `""` | Prefix prepended to a relative `path`. |
| `params` | `None` | Query parameters mapping. |
| `json` | `UNSET` | `UNSET` omits the body; `None` sends JSON `null`; Pydantic models serialize with `model_dump(mode="json", by_alias=True, exclude_unset=True)`; mappings recursively omit `UNSET` keys while preserving `None`. |
| `files` | `None` | Mapping of multipart form field names to `MultipartFile(filename, content, content_type=None)`. |
| `headers` | `None` | Per-request headers. |
| `request_timeout` | `UNSET` | Per-request timeout override in seconds or as `httpx.Timeout`. |
| `expected_statuses` | `frozenset({200})` | Allowed success status codes (for example `frozenset({201})` or `frozenset({204})`). |
| `response_kind` | `ResponseKind.JSON` | `JSON` (unwrap `{"data": ..., "status": true}`), `EMPTY` (returns `None`), `CONDITIONAL` (handles `304`), or `RAW` (returns raw `bytes`). |

Authentication, `X-Log-Id` parsing, dynamic rate-limit header parsing, secret redaction, and typed exception mapping apply to direct requests.
