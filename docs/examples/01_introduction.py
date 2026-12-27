"""Introduction (sync): verify your key, read your profile, and check balance.

Required scopes: ``account:read``, ``balance:read`` (``key.me()`` accepts any key).

Run:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/01_introduction.py
"""

from __future__ import annotations

import os

import izimarket


def format_money(money: izimarket.models.Money) -> str:
    """Format integer minor units (e.g. 12550 kopecks) as a display string."""
    sign = "-" if money.amount_minor < 0 else ""
    whole, minor = divmod(abs(money.amount_minor), 100)
    return f"{sign}{whole}.{minor:02d} {money.currency}"


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]

    # Always use the client as a context manager so HTTP connections close cleanly.
    with izimarket.IziMarketClient(api_key, timeout=15.0) as client:
        owner = client.key.me()
        print(f"Signed in as {owner.username} (key: '{owner.key.name}')")
        print(f"Scopes: {', '.join(owner.key.scopes) or '(none)'}")

        account = client.account.get()
        print(
            f"Seller #{account.number}: {account.stats.products} active listings, "
            f"{account.stats.sales} completed sales"
        )

        # Every resource also has .raw to inspect X-Log-Id and rate-limit headers.
        raw_balance = client.account.raw.balance()
        balance = raw_balance.data
        print(f"Balance:   {format_money(balance.balance)}")
        print(f"Available: {format_money(balance.available)}")
        print(f"Held:      {format_money(balance.held)}")

        meta = raw_balance.metadata
        print(f"X-Log-Id:  {meta.log_id}")
        if meta.rate_limit and meta.rate_limit.default:
            window = meta.rate_limit.default
            print(f"Rate limit remaining: {window.remaining}/{window.limit}")


if __name__ == "__main__":
    main()
