"""Introduction (async): fetch key info, profile, and balance concurrently.

Required scopes: ``account:read``, ``balance:read`` (``key.me()`` accepts any key).

Run:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/02_async_introduction.py
"""

from __future__ import annotations

import asyncio
import os

import izimarket


async def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]

    async with izimarket.AsyncIziMarketClient(api_key, timeout=15.0) as client:
        # Independent reads can run in parallel with asyncio.gather.
        owner, account, balance = await asyncio.gather(
            client.key.me(),
            client.account.get(),
            client.account.balance(),
        )

        whole, minor = divmod(abs(balance.available.amount_minor), 100)
        sign = "-" if balance.available.amount_minor < 0 else ""

        print(f"User:      {owner.username} (seller #{account.number})")
        print(f"Key name:  {owner.key.name} (expires {owner.key.expires_at:%Y-%m-%d})")
        print(f"Listings:  {account.stats.products} active, {account.stats.sales} sold")
        print(f"Available: {sign}{whole}.{minor:02d} {balance.available.currency}")


if __name__ == "__main__":
    asyncio.run(main())
