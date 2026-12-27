# izimarket

[![PyPI version](https://img.shields.io/pypi/v/izimarket)](https://pypi.org/project/izimarket/)
[![Python versions](https://img.shields.io/pypi/pyversions/izimarket)](https://pypi.org/project/izimarket/)
[![Typing: typed](https://img.shields.io/badge/typing-typed-blue)](https://typing.python.org/en/latest/spec/distributing.html#packaging-type-information)
[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI-3.1-green)](https://izi.market/developers/docs)
![Coverage: 98%](https://img.shields.io/badge/coverage-98%25-brightgreen)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/zelenkalgbt/izimarket-python/blob/main/LICENSE)

Explicit, typed Python SDK for the [IziMarket Seller Public API](https://api.izi.market).

Requires Python `>=3.11`, `httpx`, `pydantic>=2`.

## Features

- **Sync & async clients** (`IziMarketClient`, `AsyncIziMarketClient`) with context-manager lifecycle and caller-owned `httpx` client support.
- **Full API coverage** across all `10` resource namespaces (`key`, `account`, `catalog`, `products`, `media`, `stock`, `orders`, `chats`, `analytics`, `webhooks`) — `39` paths, `48` operations, and `63` typed Pydantic v2 schemas.
- **Explicit response metadata** via `.raw` (`X-Log-Id`, dynamic `X-RateLimit-*` buckets, `Retry-After`, `ETag`, `Vary`, `Idempotent-Replayed`) plus `request()` / `request_raw()` escape hatches.
- **Opt-in helpers:** pagination iterators (`izimarket.pagination`), explicit retries (`izimarket.retry`), and HMAC-SHA256 webhook signature verification (`izimarket.webhooks`).
- **Strictly typed & secret-safe:** ships `py.typed`, forward-compatible response models, typed exceptions rooted at `IziMarketError`, and automatic redaction of API keys in `repr()` and errors.

## Installation

```bash
pip install izimarket
# or
uv add izimarket
```

### From Source

Build and install the wheel manually:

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

Sync:

```python
import izimarket

with izimarket.IziMarketClient("izp_...") as client:
    owner = client.key.me()
    print(owner.username, owner.key.scopes)

    balance = client.account.balance()
    print(balance.available.amount_minor, balance.available.currency)
```

Async:

```python
import asyncio

import izimarket


async def main() -> None:
    async with izimarket.AsyncIziMarketClient("izp_...") as client:
        owner = await client.key.me()
        print(owner.username, owner.key.scopes)


asyncio.run(main())
```

### List Products

```python
import izimarket

with izimarket.IziMarketClient("izp_...") as client:
    page = client.products.list(status=izimarket.models.ProductStatus.ACTIVE)
    for product in page.items:
        print(product.title, product.price.amount_minor, product.price.currency)
```

### List Orders (Sales)

Returns incoming buyer orders for your account (not your purchases):

```python
import izimarket

with izimarket.IziMarketClient("izp_...") as client:
    page = client.orders.list(status=izimarket.models.OrderStatus.PAID, limit=20)
    for order in page.items:
        print(order.id, order.product_title, order.seller_amount.amount_minor)
```

### Metadata, Errors & Retries

```python
import izimarket

policy = izimarket.retry.RetryPolicy(max_attempts=3)

with izimarket.IziMarketClient("izp_...") as client:
    try:
        raw = izimarket.retry.call_with_retry(client.account.raw.balance, policy=policy)
        print(raw.data.available.amount_minor, raw.metadata.log_id)
    except izimarket.IziMarketAPIError as exc:
        print(exc.status_code, exc.code, exc.message)
```

### Webhooks

```python
from collections.abc import Mapping

import izimarket


def parse_webhook(
    body: bytes, headers: Mapping[str, str], signing_key: str
) -> izimarket.models.WebhookEventEnvelope:
    izimarket.webhooks.verify_signature(
        body=body, headers=headers, signing_key=signing_key
    )
    return izimarket.models.WebhookEventEnvelope.model_validate_json(body)
```

## Documentation

- [User Guide & Reference](https://github.com/zelenkalgbt/izimarket-python/blob/main/docs/README.md)
- [Runnable Examples](https://github.com/zelenkalgbt/izimarket-python/blob/main/docs/README.md#runnable-examples)
- [Official IziMarket API Docs](https://izi.market/developers/docs)
- [Changelog](https://github.com/zelenkalgbt/izimarket-python/blob/main/CHANGELOG.md)

## License

[MIT](https://github.com/zelenkalgbt/izimarket-python/blob/main/LICENSE).
