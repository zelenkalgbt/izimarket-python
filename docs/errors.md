# Errors, Headers, and Secrets

[← Documentation Index](README.md)

## Contents

- [Shared Authenticated Errors](#shared-authenticated-errors)
- [Exception Hierarchy](#exception-hierarchy)
- [Attributes on `IziMarketAPIError`](#attributes-on-izimarketapierror)
- [Refusal Code Reference](#refusal-code-reference)
- [Response Metadata and Headers](#response-metadata-and-headers)
- [Secret Redaction](#secret-redaction)

---

## Shared Authenticated Errors

Every authenticated endpoint can return these errors (referenced as **shared authenticated errors** in [Resource API Reference](resources.md)):

| HTTP | Code | SDK Exception | Notes |
| --- | --- | --- | --- |
| `401` | `public_api_key_invalid` | `AuthenticationError` | Do not retry. Issue a new API key. |
| `403` | `public_api_scope_missing` | `ScopeMissingError` | Not raised by `GET /me`. Missing scope name is in `exc.scope`. |
| `403` | `account_blocked` | `AccountBlockedError` | Key owner account is blocked. |
| `403` | `account_email_required` / `account_email_unverified` | `AccountEmailError` | Key owner email is missing or unverified. |
| `429` | `too_many_requests` | `RateLimitError` | Rate-limit window exhausted. Check `exc.retry_after` and `exc.rate_limit`. |
| `503` | `site_maintenance` | `MaintenanceError` | Platform maintenance window. Check `exc.return_at` and `exc.retry_after`. |

## Exception Hierarchy

All SDK exceptions inherit from `izimarket.IziMarketError`. `httpx` transport failures are wrapped via `raise ... from exc` so the original exception stays available on `__cause__`. API `422` refusals raise `APIValidationError` (separate from Pydantic's `ValidationError`).

```text
IziMarketError
├── TransportError
│   ├── APITimeoutError              (request timeout)
│   └── APIConnectionError           (network / TLS / connection failure)
├── ResponseDecodeError              (invalid/empty JSON, broken envelope, unexpected status, schema ValidationError)
├── WebhookVerificationError         (in izimarket.webhooks)
└── IziMarketAPIError                (fallback for unmapped codes, 503 storage_unavailable, 5xx, proxy HTML)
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

Specific `data.code` values take precedence over HTTP status codes, with `IziMarketAPIError` as the fallback. HTTP `503` maps to `MaintenanceError` only when `code == "site_maintenance"`; `503 storage_unavailable` raises `IziMarketAPIError`.

## Attributes on `IziMarketAPIError`

| Attribute | Type | Source |
| --- | --- | --- |
| `status_code` | `int` | HTTP status code |
| `code` | `str \| None` | `data.code` |
| `message` | `str` | `data.message` (redacted), raw body text, or `"HTTP <code>"` |
| `details` | `dict[str, Any]` | All keys in `data` except `code` and `message` |
| `metadata` | `ResponseMetadata \| None` | Parsed response metadata |
| `log_id` | `int \| None` | `X-Log-Id` |
| `retry_after` | `RetryAfter \| None` | `Retry-After` |
| `rate_limit` | `RateLimitState \| None` | Dynamically parsed `X-RateLimit[-<Bucket>]-*` headers |
| `idempotent_replayed` | `bool` | `Idempotent-Replayed: true` |
| `raw_data` | `Any` | Decoded JSON payload or raw text |

`ResponseDecodeError` exposes `message`, `status_code`, `metadata`, `log_id`, and `rate_limit`.

## Refusal Code Reference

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
| `user_blocked` | `403` | `ForbiddenError` | — | You blocked the counterpart in a direct chat. |
| `blocked_by_user` | `403` | `ForbiddenError` | — | Counterpart blocked you in a direct chat. |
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
| `public_api_idempotency_in_progress` | `409` | `IdempotencyInProgressError` | `retry_after` | First request with this `Idempotency-Key` is still executing. |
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
| `upload_already_claimed` | `409` | `ConflictError` | — | Upload is already attached to another message or object. |
| `webhook_signing_key_missing` | `409` | `ConflictError` | — | Issue an `izs_…` signing key in Developer portal → Webhooks. |
| `webhook_delivery_in_progress` | `409` | `ConflictError` | — | Delivery attempt is still in flight. |
| `webhook_endpoint_disabled` | `409` | `ConflictError` | — | Enable the webhook URL via `PUT /webhook` before redelivering. |
| `validation_failed` | `422` | `APIValidationError` | `errors` | Field validation error (`data.errors` maps field names to message lists). |
| `product_variant_expected` | `422` | `VariantExpectedError` | `add_variant`, `axis`, `axis_value`, `axis_label`, `similar` | Add as a variant of an existing product (`exc.add_variant`). |
| `public_api_idempotency_key_invalid` | `422` | `APIValidationError` | — | `Idempotency-Key` does not match `^[A-Za-z0-9_-]{8,120}$`. |
| `price_out_of_range` | `422` | `APIValidationError` | — | Price outside subcategory bounds. |
| `price_below_minimum_commission` | `422` | `APIValidationError` | — | Price below platform minimum commission. |
| `subcategory_not_available` | `422` | `APIValidationError` | — | Subcategory missing or closed for sale. |
| `image_not_available` | `422` | `APIValidationError` | — | Upload expired, foreign, or already used. |
| `too_many_images` | `422` | `APIValidationError` | — | More images than allowed. |
| `stop_phrase_found` | `422` | `APIValidationError` | `field`, `errors` | Forbidden phrase found in text or reason. |
| `min_order_quantity_not_supported` | `422` | `APIValidationError` | — | Custom minimum order applies only to `currency` and `stock`. |
| `quantity_managed_by_stock` | `422` | `APIValidationError` | — | Manage quantity via `client.stock`. |
| `product_group_mixed` | `422` | `APIValidationError` | — | Products belong to different subcategories. |
| `product_group_axis_missing` | `422` | `APIValidationError` | — | Subcategory has no `group_axis: true` field. |
| `product_group_axis_value_missing` | `422` | `APIValidationError` | — | A product has no value for the axis field. |
| `product_group_axis_taken` | `422` | `APIValidationError` | — | Duplicate axis value in the group. |
| `stock_items_invalid` | `422` | `APIValidationError` | `lines` | Invalid stock units under `on_invalid="reject"`. |
| `stock_limit_exceeded` | `422` | `APIValidationError` | `limit`, `available` | Stock batch exceeds remaining capacity. |
| `stock_not_supported` | `422` | `APIValidationError` | — | Subcategory does not support stock auto-delivery. |
| `unsupported_image` | `422` | `APIValidationError` | — | File is not JPEG, PNG, or WebP. |
| `image_too_large` | `422` | `APIValidationError` | — | File exceeds size limit (10 MB). |
| `image_too_many_pixels` | `422` | `APIValidationError` | — | Image dimensions exceed allowed pixel limit. |
| `animated_image_not_allowed` | `422` | `APIValidationError` | — | Animated images are rejected. |
| `upload_kind_mismatch` | `422` | `APIValidationError` | — | Upload was created for a different purpose (for example `POST /media` used in chat). |
| `cancel_reason_required` | `422` | `APIValidationError` | — | Cancellation `reason` is missing or whitespace-only. |
| `webhook_url_not_public` | `422` | `APIValidationError` | — | Webhook URL did not resolve or points to a private/internal address. |
| `too_many_requests` | `429` | `RateLimitError` | — | Seller, write, order, bad-key, chat, ping, or redeliver rate limit exceeded. |
| `public_api_bulk_queue_full` | `429` | `RateLimitError` | `retry_after` | AI review queue full for `bulk_create`; idempotency key remains unused. |
| `upload_quota_exceeded` | `429` | `RateLimitError` | `exceeded`, `limit`, `used`, `window_seconds`, `retry_at`, `retry_after` | Sliding 24-hour upload count or byte quota exhausted. |
| `webhook_url_change_limit` | `429` | `RateLimitError` | `retry_after` | Daily limit of 10 webhook URL changes exceeded. |
| `site_maintenance` | `503` | `MaintenanceError` | `return_at` | Platform closed for maintenance. |
| `storage_unavailable` | `503` | `IziMarketAPIError` | — | File storage unavailable. |

Additional codes referenced inside endpoint specifications and bulk row outcomes:

- **CS2 showcase (`422`):** `cs2_item_ambiguous`, `cs2_item_unknown`, `cs2_item_required`, `cs2_lot_not_showcase`.
- **Bulk-create row errors (`results[].error.code`):** `public_api_bulk_item_not_processed` (item skipped after 5-second timeout or prior failure; resend in a new batch with a new key), `server_error`.
- **Buyer-side codes:** `product_out_of_stock`, `shop_closed` (returned to buyers attempting purchase).

## Response Metadata and Headers

`ApiResponse[T]` (returned by `.raw` and `request_raw()`) and `ConditionalResponse[T]` (`catalog.subcategory_schema`) attach `metadata: ResponseMetadata`:

- `status_code: int`
- `headers: Mapping[str, str]` — raw response headers returned by the server.
- `log_id: int | None` — `X-Log-Id` (`1 .. 9007199254740991`).
- `rate_limit: RateLimitState | None` — `buckets: Mapping[str, RateLimitBucket]` populated dynamically from headers matching `X-RateLimit[-<Bucket>]-(Limit|Remaining|Reset)` (case-insensitive). Convenience properties `.default`, `.write`, and `.orders` read from `.buckets`. Each `RateLimitBucket` has `limit: int | None`, `remaining: int | None`, and `reset: int | None` (UNIX timestamp).
- `retry_after: RetryAfter | None` — `raw: str`, `seconds: int | None` (delay-seconds), and `retry_at: datetime | None` (RFC 9110 HTTP-date normalized to UTC).
- `idempotent_replayed: bool` — `True` when `Idempotent-Replayed: true` (case-insensitive).
- `etag: str | None`, `vary: str | None` — conditional GET headers.

Because `429` and `503` responses on endpoints such as `POST /media` may omit rate-limit or other headers, treat all metadata fields except `status_code`, `headers`, and `idempotent_replayed` as optional.

| Header | Direction | Description |
| --- | --- | --- |
| `Authorization` | request | `Bearer izp_…` seller API key. |
| `Accept-Language` | request | Optional `ru` or `en` for localized messages, catalog names, analytics, and system labels. |
| `Idempotency-Key` | request | `^[A-Za-z0-9_-]{8,120}$`; 24-hour seller-scoped replay protection on 8 write endpoints. |
| `If-None-Match` | request | Previous `ETag` sent to `catalog.subcategory_schema`. |
| `X-RateLimit-Limit` / `Remaining` / `Reset` | response | General seller window (default 300/min). |
| `X-RateLimit-Write-Limit` / `Remaining` / `Reset` | response | Write window (default 60/min; excludes order deliver/cancel/refund). |
| `X-RateLimit-Orders-Limit` / `Remaining` / `Reset` | response | Orders window (60/min; deliver/cancel/refund only). |
| `Retry-After` | response | Delay-seconds or HTTP-date to wait before retrying. |
| `X-Log-Id` | response | Opaque positive integer linking to the Developer portal Request log. |
| `Idempotent-Replayed` | response | `"true"` when an idempotent request replayed an earlier response. |
| `ETag` | response | Schema version validator on `catalog.subcategory_schema` (`200` and `304`). |
| `Vary` | response | `"Accept-Language"` on `catalog.subcategory_schema` (`200`). |

## Secret Redaction

- `repr(client)` masks the API key: `IziMarketClient(base_url='https://api.izi.market', api_key='***')`.
- `izp_…`, `izs_…`, and `Bearer <token>` values are redacted to `***` in API and transport exception messages.
- `ResponseMetadata.headers` retains unmodified server response headers.
