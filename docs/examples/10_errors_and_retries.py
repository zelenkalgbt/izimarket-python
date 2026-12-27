"""Handle typed API errors, rate limits, maintenance, and explicit retries.

Required scopes: any valid key (``key.me()`` requires no specific scope).

Run:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/10_errors_and_retries.py
"""

from __future__ import annotations

import os

import izimarket


def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]

    # The SDK never retries or sleeps silently; configure retries explicitly.
    policy = izimarket.retry.RetryPolicy(
        max_attempts=3,
        retry_on_statuses=frozenset({429, 503}),
        retry_on_transport=True,
        base_delay=0.5,
        max_delay=15.0,
        respect_retry_after=True,
    )

    with izimarket.IziMarketClient(api_key, timeout=15.0) as client:
        try:
            owner = izimarket.retry.call_with_retry(client.key.me, policy=policy)
            print(f"OK: {owner.username} ({len(owner.key.scopes)} scopes)")
        except izimarket.AuthenticationError as exc:
            # Never retry 401: the key is unknown, expired, or revoked.
            print(f"Invalid API key ({exc.code}); issue a new key.")
        except izimarket.ScopeMissingError as exc:
            print(f"Missing scope '{exc.scope}' (log_id={exc.log_id}).")
        except izimarket.RateLimitError as exc:
            wait = exc.retry_after.raw if exc.retry_after else "unknown"
            print(f"Rate limit hit (Retry-After={wait}, log_id={exc.log_id}).")
        except izimarket.MaintenanceError as exc:
            print(f"API under maintenance until {exc.return_at or 'further notice'}.")
        except izimarket.APIValidationError as exc:
            print(f"Validation error ({exc.code}): {exc.details}")
        except izimarket.IziMarketAPIError as exc:
            print(
                f"API error HTTP {exc.status_code} ({exc.code}): "
                f"{exc.message} (log_id={exc.log_id})"
            )
        except izimarket.TransportError as exc:
            print(f"Network or timeout failure: {exc}")


if __name__ == "__main__":
    main()
