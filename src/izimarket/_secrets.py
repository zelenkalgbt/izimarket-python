"""Secret masking and redaction helpers.

This module intentionally has zero internal imports so both ``errors`` and
``_http`` can reuse it without introducing circular or upward dependencies.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

_SECRET_TOKEN_RE = re.compile(r"\b(?:izp|izs)_[A-Za-z0-9_-]+\b")
_BEARER_RE = re.compile(r"(?i)\b(bearer)\s+\S+")

REDACTED = "***"
REDACTED_HEADERS: frozenset[str] = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "x-izimarket-signature",
        "cookie",
        "set-cookie",
    }
)


class MaskedSecret:
    """Wrapper that prevents accidental secret exposure in logs or ``repr()``.

    Args:
        value: Raw secret string (for example an ``izp_…`` seller API key).
    """

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Secret value must be a non-empty string.")
        self._value = value

    def reveal(self) -> str:
        """Return the underlying secret value for wire transmission only."""
        return self._value

    def __repr__(self) -> str:
        return f"MaskedSecret({REDACTED!r})"

    def __str__(self) -> str:
        return REDACTED


def redact_secrets(text: str) -> str:
    """Mask IziMarket keys and Bearer tokens inside arbitrary text."""
    masked = _SECRET_TOKEN_RE.sub(REDACTED, text)
    return _BEARER_RE.sub(rf"\1 {REDACTED}", masked)


def redact_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Return a copy of headers with sensitive header values replaced."""
    result: dict[str, str] = {}
    for key, value in headers.items():
        if key.lower() in REDACTED_HEADERS:
            result[key] = REDACTED
        else:
            result[key] = redact_secrets(value)
    return result
