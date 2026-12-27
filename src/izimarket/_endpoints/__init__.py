"""Pure :class:`RequestSpec` builders shared by sync, async, and raw resources."""

from __future__ import annotations


def optional_headers(
    *,
    accept_language: str | None = None,
    idempotency_key: str | None = None,
    if_none_match: str | None = None,
) -> dict[str, str] | None:
    """Build an optional per-request header map without implicit defaults."""
    headers: dict[str, str] = {}
    if accept_language is not None:
        headers["Accept-Language"] = accept_language
    if idempotency_key is not None:
        if not idempotency_key.strip():
            raise ValueError("idempotency_key must not be empty.")
        headers["Idempotency-Key"] = idempotency_key
    if if_none_match is not None:
        headers["If-None-Match"] = if_none_match
    return headers or None


__all__ = ["optional_headers"]
