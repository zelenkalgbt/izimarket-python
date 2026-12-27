# izimarket Documentation

User guide and API reference for `izimarket`, a typed Python SDK (`>=3.11`) for the **IziMarket Seller Public API**.

| Specification | Value |
| --- | --- |
| OpenAPI version | `3.1.0` |
| Base URL | `https://api.izi.market` |
| Path prefix | `/api/public/v1` |
| Coverage | `39` paths, `48` operations, `63` schemas, `10` resource namespaces |
| Official API docs | <https://izi.market/developers/docs> |

The public API covers seller automation only and does not include payout or withdrawal endpoints.

## Quickstart

1. Install the package:

   ```bash
   pip install izimarket
   ```

2. Export a seller API key issued in the IziMarket Developer portal:

   ```bash
   export IZIMARKET_API_KEY="<your-api-key>"
   ```

3. Verify the key and read your available balance:

   ```python
   import os

   from izimarket import IziMarketClient

   with IziMarketClient(os.environ["IZIMARKET_API_KEY"]) as client:
       owner = client.key.me()
       balance = client.account.balance()
       print(owner.username, owner.key.scopes)
       print(balance.available.amount_minor, balance.available.currency)
   ```

## Documentation Map

This documentation follows the [Diátaxis](https://diataxis.fr/) structure so concepts, guides, and API specifications stay separate:

| Page | Purpose | Contents |
| --- | --- | --- |
| [Concepts & Client Guide](guide.md) | Explanation & how-to | SDK rules, authentication, scopes, rate limits, `X-Log-Id`, idempotency, money/time rules, variants, maintenance, client setup, lifecycle, `.raw` metadata, conditional `304`, and direct requests |
| [Resource API Reference](resources.md) | API reference | Signatures, parameters, headers, return types, and error codes for all `48` endpoints across `10` namespaces |
| [Models & Enums Reference](models.md) | Schema reference | `ResponseModel` / `RequestModel` behavior, forward compatibility, wire conventions, all `33` enums, and all `63` schemas |
| [Errors, Headers & Secrets](errors.md) | Error & wire reference | Shared authenticated errors, exception hierarchy, all `69` refusal codes, response headers, and secret redaction rules |
| [Helpers Reference](helpers.md) | Utility reference | Opt-in modules: `izimarket.pagination`, `izimarket.retry`, and `izimarket.webhooks` (including all `23` webhook event types) |
