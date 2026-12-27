# Helpers Reference

[← Documentation Index](README.md)

These modules live outside the client and execute only when called explicitly.

## Contents

- [Pagination (`izimarket.pagination`)](#pagination-izimarketpagination)
- [Retries (`izimarket.retry`)](#retries-izimarketretry)
- [Incoming Webhooks (`izimarket.webhooks`)](#incoming-webhooks-izimarketwebhooks)
  - [Operational Notes](#operational-notes)
  - [Webhook Event Types](#webhook-event-types)

---

## Pagination (`izimarket.pagination`)

Sync and async iterators cover all three API pagination shapes for both pages and flattened items:

| Shape | Endpoints | Page Helpers | Item Helpers |
| --- | --- | --- | --- |
| Cursor (`has_next_page`, `next_cursor`) | `orders.list`, `chats.list`, `chats.list_messages` | `iter_cursor_pages`, `aiter_cursor_pages` | `iter_cursor_items`, `aiter_cursor_items` |
| Numbered (`has_next_page`, `current_page`) | `products.list`, `webhooks.list_deliveries` | `iter_pages`, `aiter_pages` | `iter_page_items`, `aiter_page_items` |
| Stateless (`has_next_page` only) | `stock.list` (`StockPage` omits `current_page`) | `iter_stateless_pages`, `aiter_stateless_pages` | `iter_stateless_items`, `aiter_stateless_items` |

- Exported structural protocols: `CursorPageProtocol`, `NumberedPageProtocol`, `StatelessPageProtocol`.
- Cursor helpers stop when `has_next_page` is `False`, `next_cursor` is `None`, or a cursor repeats.
- Numbered helpers stop when `has_next_page` is `False` or `current_page + 1 <= requested_page`.
- All iterators accept `max_pages: int | None = None`, plus `start_cursor: str | None = None` (cursor) or `start_page: int = 1` (numbered and stateless).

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

## Retries (`izimarket.retry`)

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

- Async equivalent: `await izimarket.retry.async_call_with_retry(lambda: client.key.me(), policy=policy)`.
- Delay helper: `compute_retry_delay(attempt, policy=..., retry_after=..., now=...)`.
- Retries `IziMarketAPIError` only when `status_code` is in `retry_on_statuses` (default `{429, 503}`), or `TransportError` when `retry_on_transport=True`.
- Uses parsed `Retry-After` (`seconds` or HTTP-date) capped at `max_delay` when `respect_retry_after=True`; otherwise applies exponential backoff `base_delay * 2**(attempt - 1)` capped at `max_delay`.
- `sleep` is injectable (defaults to `time.sleep` / `asyncio.sleep`).
- Wrap write operations only if they supply an `Idempotency-Key` or are documented as safe to repeat (`orders.deliver`, `orders.cancel`, `orders.refund`, `products.copy_variant_texts`, `chats.mark_read`).

## Incoming Webhooks (`izimarket.webhooks`)

Incoming webhooks are signed with the seller **webhook signing key (`izs_…`)**, which is separate from REST API bearer keys (`izp_…`).

Exported symbols:

- `HmacSignatureVerifier(*, tolerance_seconds=300, clock=None)`
- `verify_signature(*, body, headers, signing_key, tolerance_seconds=300, clock=None)`
- `SignatureVerifier` (`Protocol`)
- `WebhookVerificationError(IziMarketError)`
- Header and default constants:
  - `SIGNATURE_HEADER = "X-IziMarket-Signature"`
  - `TIMESTAMP_HEADER = "X-IziMarket-Timestamp"`
  - `EVENT_HEADER = "X-IziMarket-Event"`
  - `EVENT_ID_HEADER = "X-IziMarket-Event-Id"`
  - `DELIVERY_ID_HEADER = "X-IziMarket-Delivery-Id"`
  - `WEBHOOK_USER_AGENT = "IziMarket-Webhooks/1.0"`
  - `DEFAULT_TOLERANCE_SECONDS = 300`

Verification algorithm:

1. Concatenate the raw `X-IziMarket-Timestamp` value, `"."`, and the **raw request body bytes** (before JSON decoding).
2. Compute lowercase hex `HMAC-SHA256` with the `izs_…` signing key.
3. Compare in constant time against every `v1=<hex>` entry in `X-IziMarket-Signature` (comma-separated for 24 hours during key rotation; unrecognized version tags are ignored).
4. Reject timestamps outside `tolerance_seconds` (5 minutes by default; pass `tolerance_seconds=None` to disable the window check).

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
# Deduplicate repeats in persistent storage by event_id
```

### Operational Notes

- **Shared egress IP:** webhooks originate over IPv4 from a shared outbound gateway for all sellers. Verify `X-IziMarket-Signature` rather than relying on an IP allowlist.
- **Deduplication:** store processed `X-IziMarket-Event-Id` values. Redeliveries preserve the request body and `event.id` while assigning a new `X-IziMarket-Delivery-Id`.
- **Retries and auto-disable:** failed deliveries retry **8 times over approximately 3 days** before transitioning to `dead`. Endpoints failing continuously for **3 days** are automatically disabled (`disabled_reason="failing"`).
- **Event envelope:** `{id, type, api_version, occurred_at, data}` (`WebhookEventEnvelope`).

### Webhook Event Types

All **23 event types** defined in `WebhookEventType`:

| Group | Event Types |
| --- | --- |
| Products | `product.status_changed`, `product.moderation.approved`, `product.moderation.rejected`, `product.removed`, `product.restored`, `product.needs_update`, `product.relocated`, `product.price_changed` |
| Stock | `product.stock.depleted`, `product.stock.low`, `product.stock.replenished` |
| Orders | `order.created`, `order.delivered`, `order.redelivered`, `order.disputed`, `order.completed`, `order.refunded`, `order.payout_released`, `order.delivery_requested` |
| Chats | `message.created` |
| Account | `account.warning`, `account.restricted`, `account.restriction_lifted` |
