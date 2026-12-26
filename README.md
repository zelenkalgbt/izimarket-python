# izimarket

[![PyPI version](https://img.shields.io/pypi/v/izimarket)](https://pypi.org/project/izimarket/)
[![Python versions](https://img.shields.io/pypi/pyversions/izimarket)](https://pypi.org/project/izimarket/)
[![Typing: typed](https://img.shields.io/badge/typing-typed-blue)](https://typing.python.org/en/latest/spec/distributing.html#packaging-type-information)
[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI-3.1-green)](https://izi.market/developers/docs)
![Coverage: 94%](https://img.shields.io/badge/coverage-94%25-brightgreen)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/zelenkalgbt/izimarket-python/blob/main/LICENSE)

Explicit, typed Python SDK for the [IziMarket Seller Public API](https://api.izi.market).

Requires Python `>=3.11`, `httpx`, `pydantic>=2`.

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

## Documentation

- [User Guide & Reference](https://github.com/zelenkalgbt/izimarket-python/blob/main/docs/README.md)
- [Runnable Examples](https://github.com/zelenkalgbt/izimarket-python/blob/main/docs/README.md#runnable-examples)
- [Official IziMarket API Docs](https://izi.market/developers/docs)
- [Changelog](https://github.com/zelenkalgbt/izimarket-python/blob/main/CHANGELOG.md)

## License

[MIT](https://github.com/zelenkalgbt/izimarket-python/blob/main/LICENSE).
