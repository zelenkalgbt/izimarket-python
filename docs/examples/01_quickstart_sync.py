"""Quickstart: check the active key, profile, balance, and response headers.

Required scopes: ``account:read``, ``balance:read`` (``GET /me`` needs any key).

Run:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/01_quickstart_sync.py
"""

from __future__ import annotations

import os

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    with izimarket.IziMarketClient(api_key, timeout=15.0) as client:
        owner = client.key.me()
        print(f"Key '{owner.key.name}' belongs to {owner.username}")
        print(f"Scopes: {owner.key.scopes}")

        account = client.account.get()
        print(
            f"Seller #{account.number}: {account.stats.products} active listings, "
            f"{account.stats.sales} completed sales"
        )

        # Use .raw to inspect X-Log-Id and X-RateLimit-* without global state.
        raw_balance = client.account.raw.balance()
        available = raw_balance.data.available
        print(f"Available: {available.amount_minor} {available.currency}")
        print(f"X-Log-Id: {raw_balance.metadata.log_id}")
        if raw_balance.metadata.rate_limit and raw_balance.metadata.rate_limit.default:
            window = raw_balance.metadata.rate_limit.default
            print(f"Rate limit remaining: {window.remaining}/{window.limit}")


if __name__ == "__main__":
    main()
