"""Verification helpers for incoming IziMarket webhook deliveries.

Signature scheme:

1. Concatenate the raw ``X-IziMarket-Timestamp`` value, ``b"."``, and the raw
   request body bytes before JSON decoding.
2. Compute lowercase hex ``HMAC-SHA256`` over that payload using the seller's
   ``izs_…`` signing key.
3. Compare in constant time against every ``v1=<hex>`` entry in
   ``X-IziMarket-Signature`` (comma-separated during key rotation).
4. Reject timestamps outside the allowed tolerance window (5 minutes by
   default). Callers should deduplicate repeated deliveries by
   ``X-IziMarket-Event-Id`` in their own storage.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import time
from collections.abc import Callable, Mapping
from typing import Protocol

from izimarket.errors import IziMarketError

SIGNATURE_HEADER = "X-IziMarket-Signature"
TIMESTAMP_HEADER = "X-IziMarket-Timestamp"
EVENT_HEADER = "X-IziMarket-Event"
EVENT_ID_HEADER = "X-IziMarket-Event-Id"
DELIVERY_ID_HEADER = "X-IziMarket-Delivery-Id"
WEBHOOK_USER_AGENT = "IziMarket-Webhooks/1.0"
DEFAULT_TOLERANCE_SECONDS = 300

_DIGITS_RE = re.compile(r"^[0-9]+$")


class WebhookVerificationError(IziMarketError):
    """Raised when an incoming webhook fails signature or header validation."""


class SignatureVerifier(Protocol):
    """Contract for verifying ``X-IziMarket-Signature`` on raw webhook bytes."""

    def verify(
        self,
        *,
        body: bytes,
        headers: Mapping[str, str],
        signing_key: str,
    ) -> None:
        """Validate ``headers`` against raw ``body`` or raise on failure."""
        ...


def _get_header_ci(headers: Mapping[str, str], name: str) -> str | None:
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target:
            return value
    return None


def _extract_v1_signatures(header_value: str) -> list[str]:
    signatures: list[str] = []
    for part in header_value.split(","):
        item = part.strip()
        if item.startswith("v1="):
            digest = item[3:].strip()
            if digest:
                signatures.append(digest)
    return signatures


class HmacSignatureVerifier:
    """Verify incoming IziMarket webhooks using HMAC-SHA256 ``v1=`` signatures.

    Args:
        tolerance_seconds: Maximum allowed absolute difference in seconds
            between ``X-IziMarket-Timestamp`` and the current clock. Defaults
            to ``300`` (5 minutes). Pass ``None`` to disable timestamp window
            checks.
        clock: Optional callable returning the current UNIX timestamp in
            seconds (defaults to ``time.time``).
    """

    def __init__(
        self,
        *,
        tolerance_seconds: int | None = DEFAULT_TOLERANCE_SECONDS,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if tolerance_seconds is not None and tolerance_seconds < 0:
            raise ValueError("tolerance_seconds must be non-negative or None.")
        self._tolerance_seconds = tolerance_seconds
        self._clock = clock if clock is not None else time.time

    def verify(
        self,
        *,
        body: bytes,
        headers: Mapping[str, str],
        signing_key: str,
    ) -> None:
        """Verify ``X-IziMarket-Signature`` and ``X-IziMarket-Timestamp``.

        Args:
            body: Raw HTTP request body bytes prior to JSON parsing.
            headers: Request headers mapping (lookup is case-insensitive).
            signing_key: Seller webhook signing key (``izs_…``).

        Raises:
            WebhookVerificationError: If the signing key, timestamp, or
                signature header is missing, malformed, expired, or invalid.
        """
        if not signing_key or not signing_key.strip():
            raise WebhookVerificationError("Signing key must not be empty.")

        timestamp_raw = _get_header_ci(headers, TIMESTAMP_HEADER)
        if timestamp_raw is None or not timestamp_raw.strip():
            raise WebhookVerificationError(
                f"Missing required {TIMESTAMP_HEADER} header."
            )
        timestamp = timestamp_raw.strip()
        if not _DIGITS_RE.fullmatch(timestamp):
            raise WebhookVerificationError(
                f"Invalid {TIMESTAMP_HEADER} header value; expected unix seconds."
            )

        signature_header = _get_header_ci(headers, SIGNATURE_HEADER)
        if signature_header is None or not signature_header.strip():
            raise WebhookVerificationError(
                f"Missing required {SIGNATURE_HEADER} header."
            )
        candidates = _extract_v1_signatures(signature_header)
        if not candidates:
            raise WebhookVerificationError(
                f"No v1 signature found in {SIGNATURE_HEADER} header."
            )

        if self._tolerance_seconds is not None:
            event_ts = int(timestamp)
            now_ts = int(self._clock())
            if abs(now_ts - event_ts) > self._tolerance_seconds:
                raise WebhookVerificationError(
                    f"{TIMESTAMP_HEADER} is outside the allowed tolerance window."
                )

        signed_payload = f"{timestamp}.".encode("ascii") + body
        expected = hmac.new(
            signing_key.encode("utf-8"),
            signed_payload,
            hashlib.sha256,
        ).hexdigest()

        matched = False
        for candidate in candidates:
            if hmac.compare_digest(candidate.lower(), expected):
                matched = True

        if not matched:
            raise WebhookVerificationError("Invalid webhook signature.")


def verify_signature(
    *,
    body: bytes,
    headers: Mapping[str, str],
    signing_key: str,
    tolerance_seconds: int | None = DEFAULT_TOLERANCE_SECONDS,
    clock: Callable[[], float] | None = None,
) -> None:
    """Verify an incoming IziMarket webhook request using HMAC-SHA256.

    Convenience wrapper around :class:`HmacSignatureVerifier`.
    """
    HmacSignatureVerifier(
        tolerance_seconds=tolerance_seconds,
        clock=clock,
    ).verify(
        body=body,
        headers=headers,
        signing_key=signing_key,
    )
