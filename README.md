<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/zelenkalgbt/izimarket-python/main/docs/assets/izimarket-readme-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/zelenkalgbt/izimarket-python/main/docs/assets/izimarket-readme-light.png">
    <img alt="izimarket — Python SDK for the IziMarket Seller API" src="https://raw.githubusercontent.com/zelenkalgbt/izimarket-python/main/docs/assets/izimarket-readme-light.png" width="100%">
  </picture>
</p>

[![PyPI version](https://img.shields.io/pypi/v/izimarket)](https://pypi.org/project/izimarket/)
[![Python versions](https://img.shields.io/pypi/pyversions/izimarket)](https://pypi.org/project/izimarket/)
[![Typing: typed](https://img.shields.io/badge/typing-typed-blue)](https://typing.python.org/en/latest/spec/distributing.html#packaging-type-information)
[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI-3.1-green)](https://izi.market/developers/docs)
![Coverage: 100%](https://img.shields.io/badge/coverage-100%25-brightgreen)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/zelenkalgbt/izimarket-python/blob/main/LICENSE)

Explicit, typed Python SDK for the [IziMarket Seller Public API](https://api.izi.market).

Requires Python `3.11+`, `httpx`, and `pydantic>=2`.

## Features

- **Full Seller API coverage** — Covers all `48` endpoints across `10` resource groups (`key`, `account`, `catalog`, `products`, `media`, `stock`, `orders`, `chats`, `analytics`, and `webhooks`) with `63` typed Pydantic v2 models.
- **Sync and async clients** — Use `IziMarketClient` in regular code or `AsyncIziMarketClient` with async frameworks, with identical method signatures on both. Pass your own `httpx` client anytime for custom proxies, transports, or timeouts.
- **No hidden behavior** — Requests run once with no automatic retries, silent sleeps, implicit caching, or auto-generated idempotency keys.
- **Clear, typed error handling** — API errors map to specific exceptions (such as `AuthenticationError`, `ScopeMissingError`, `RateLimitError`, `StaleVersionError`, `VariantExpectedError`, and `MaintenanceError`) carrying the HTTP status, error code, and request log ID.
- **Response headers when you need them** — Append `.raw` to any call to read `X-Log-Id`, rate-limit windows (`default`, `write`, `orders`, and any future bucket), `Retry-After`, `ETag`, `Vary`, and `Idempotent-Replayed`. Use `request()` / `request_raw()` to call any endpoint directly.
- **Opt-in helpers** — Includes pagination iterators (`izimarket.pagination`), explicit retries respecting `Retry-After` (`izimarket.retry`), and HMAC-SHA256 webhook signature verification (`izimarket.webhooks`).
- **Safe and future-proof** — Full type annotations for autocomplete and type checkers, response models that preserve unknown API fields, and automatic masking of API keys and signing secrets in printed objects and error messages.

## Installation

```bash
pip install izimarket
# or
uv add izimarket
```

### From Source

Build and install a wheel:

```bash
git clone https://github.com/zelenkalgbt/izimarket-python.git
cd izimarket-python
uv build
pip install dist/izimarket-*.whl
```

Or install directly with `pip`:

```bash
git clone https://github.com/zelenkalgbt/izimarket-python.git
cd izimarket-python
pip install .
```

## Usage

Export your seller API key before running the examples below:

```bash
export IZIMARKET_API_KEY="<your-api-key>"
```

### Quick Start

```python
import os

from izimarket import IziMarketClient

with IziMarketClient(os.environ["IZIMARKET_API_KEY"], accept_language="en") as client:
    owner = client.key.me()
    print(owner.username, owner.key.scopes)

    balance = client.account.balance()
    print(balance.available.amount_minor, balance.available.currency)
```

### Paginate Products & Orders

Use `izimarket.pagination` to walk through numbered pages (`products`), cursors (`orders`, `chats`), or stateless pages (`stock`) automatically:

```python
import os

from izimarket import IziMarketClient, models, pagination

with IziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
    # Active products (numbered pagination)
    for product in pagination.iter_page_items(
        lambda page: client.products.list(
            page=page,
            status=models.ProductStatus.ACTIVE,
            sort=models.ProductSort.SALES,
        )
    ):
        print(product.title, product.price.amount_minor, product.price.currency)

    # Incoming buyer orders — your sales, not purchases (cursor pagination)
    for order in pagination.iter_cursor_items(
        lambda cursor: client.orders.list(
            cursor=cursor,
            status=models.OrderStatus.PAID,
        )
    ):
        print(order.id, order.product_title, order.seller_amount.amount_minor)
```

### Update Prices & Add Auto-Delivery Stock

Monetary values use integer minor units (`19900` = `199.00 RUB`), edits use optimistic `version` locking, and write endpoints accept an explicit `idempotency_key`:

```python
import os
from uuid import UUID

from izimarket import IziMarketClient, models

product_id = UUID("00000000-0000-0000-0000-000000000001")

with IziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
    product = client.products.get(product_id)

    client.products.set_price(
        product.id,
        models.ProductPrice(version=product.version, price_minor=19900),
    )

    result = client.stock.add(
        product.id,
        models.StockAdd(
            items=["KEY-AAA-111", "KEY-BBB-222"],
            on_invalid=models.StockInvalidMode.SKIP,
        ),
        idempotency_key="stock-batch-2026-12-27-01",
    )
    print(result.added, result.available, result.rejected)
```

### Deliver Orders & Reply in Chats

```python
import os
from uuid import UUID

from izimarket import IziMarketClient, models

order_id = UUID("00000000-0000-0000-0000-000000000002")
chat_id = UUID("00000000-0000-0000-0000-000000000003")

with IziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
    order = client.orders.deliver(
        order_id,
        models.OrderDeliver(content="KEY-AAA-111"),
    )
    print(order.status, order.delivered_at)

    client.chats.send_message(
        chat_id,
        models.ChatMessageCreate(text="Delivered! Let me know if you need help."),
        idempotency_key="order-reply-2026-12-27-01",
    )
    client.chats.mark_read(chat_id)
```

### Conditional Requests (`ETag` / `304`)

Skip re-downloading unchanged subcategory schemas by passing the saved `etag`:

```python
import os

from izimarket import IziMarketClient

with IziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
    first = client.catalog.subcategory_schema(42)
    print(first.etag, first.data)

    cached = client.catalog.subcategory_schema(42, if_none_match=first.etag)
    if cached.not_modified:
        print("Schema unchanged (HTTP 304)")
```

### Inspect Metadata & Rate Limits (`.raw`)

Append `.raw` to any method to receive both parsed data and response metadata:

```python
import os

from izimarket import IziMarketClient

with IziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
    response = client.account.raw.balance()

    print(response.data.available.amount_minor)
    print(response.metadata.log_id)
    if response.metadata.rate_limit:
        print(response.metadata.rate_limit.default)
        print(response.metadata.rate_limit.write)
    print(response.metadata.idempotent_replayed)
```

### Retries & Error Handling

Retries are opt-in via `izimarket.retry` and respect the server's `Retry-After` header:

```python
import os

from izimarket import (
    IziMarketAPIError,
    IziMarketClient,
    MaintenanceError,
    RateLimitError,
    ScopeMissingError,
    retry,
)

policy = retry.RetryPolicy(max_attempts=3)

with IziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
    try:
        balance = retry.call_with_retry(client.account.balance, policy=policy)
        print(balance.available.amount_minor)
    except ScopeMissingError as exc:
        print("Missing API key scope:", exc.scope)
    except RateLimitError as exc:
        print("Rate limited; retry after:", exc.retry_after)
    except MaintenanceError as exc:
        print("Maintenance until:", exc.return_at)
    except IziMarketAPIError as exc:
        print(exc.status_code, exc.code, exc.message, exc.log_id)
```

### Verify Incoming Webhooks

```python
from izimarket import models, webhooks

try:
    webhooks.verify_signature(
        body=raw_body,
        headers=request_headers,
        signing_key="izs_...",
    )
except webhooks.WebhookVerificationError as exc:
    print("Invalid webhook:", exc)
else:
    event_id = request_headers.get(webhooks.EVENT_ID_HEADER)
    event = models.WebhookEventEnvelope.model_validate_json(raw_body)
    print(event_id, event.type, event.data)
```

### Async Client

`AsyncIziMarketClient` exposes the exact same namespaces, parameters, and helpers:

```python
import os

from izimarket import AsyncIziMarketClient

async with AsyncIziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
    owner = await client.key.me()
    orders = await client.orders.list(limit=10)
```

### Direct Requests

Call any endpoint directly when you need a path or payload outside the typed resource methods:

```python
import os

from izimarket import IziMarketClient

with IziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
    raw = client.request_raw("GET", "/api/public/v1/me")
    print(raw.metadata.status_code, raw.data)
```

## Documentation

- [User Guide & Reference](https://github.com/zelenkalgbt/izimarket-python/blob/main/docs/README.md)
- [Changelog](https://github.com/zelenkalgbt/izimarket-python/blob/main/CHANGELOG.md)
- [Official IziMarket API Docs](https://izi.market/developers/docs)

## License

[MIT](https://github.com/zelenkalgbt/izimarket-python/blob/main/LICENSE).
