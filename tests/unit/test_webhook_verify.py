"""Unit tests for incoming webhook HMAC-SHA256 signature verification."""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import Mapping

import pytest

from izimarket.errors import IziMarketError
from izimarket.webhooks import (
    DEFAULT_TOLERANCE_SECONDS,
    SIGNATURE_HEADER,
    TIMESTAMP_HEADER,
    HmacSignatureVerifier,
    SignatureVerifier,
    WebhookVerificationError,
    verify_signature,
)

SIGNING_KEY = "izs_test_secret_key_123"
NOW = 1_700_000_000
BODY = (
    b'{ "type": "order.paid", "id": "evt-1", '
    b'"note": "\xd0\xbf\xd1\x80\xd0\xb8\xd0\xb2\xd0\xb5\xd1\x82" }'
)


def _sign(body: bytes, timestamp: str, signing_key: str) -> str:
    payload = f"{timestamp}.".encode("ascii") + body
    digest = hmac.new(signing_key.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return f"v1={digest}"


class DummyVerifier:
    def verify(
        self,
        *,
        body: bytes,
        headers: Mapping[str, str],
        signing_key: str,
    ) -> None:
        if headers.get("x-izimarket-signature") != "valid":
            raise WebhookVerificationError("Invalid signature.")


def test_signature_verifier_protocol_and_error_hierarchy() -> None:
    verifier: SignatureVerifier = DummyVerifier()
    verifier.verify(
        body=b"{}",
        headers={"x-izimarket-signature": "valid"},
        signing_key="izs_dummy",
    )
    with pytest.raises(IziMarketError):
        verifier.verify(body=b"{}", headers={}, signing_key="izs_dummy")


def test_hmac_verifier_accepts_valid_signature_and_case_insensitive_headers() -> None:
    ts = str(NOW - 10)
    sig = _sign(BODY, ts, SIGNING_KEY)
    verifier: SignatureVerifier = HmacSignatureVerifier(clock=lambda: float(NOW))

    verifier.verify(
        body=BODY,
        headers={
            SIGNATURE_HEADER.lower(): sig,
            TIMESTAMP_HEADER.upper(): ts,
        },
        signing_key=SIGNING_KEY,
    )
    verify_signature(
        body=BODY,
        headers={SIGNATURE_HEADER: sig, TIMESTAMP_HEADER: ts},
        signing_key=SIGNING_KEY,
        clock=lambda: float(NOW),
    )


def test_hmac_verifier_supports_key_rotation_and_ignores_unknown_versions() -> None:
    ts = str(NOW)
    old_sig = _sign(BODY, ts, "izs_old_key")
    new_sig = _sign(BODY, ts, SIGNING_KEY)
    verifier = HmacSignatureVerifier(clock=lambda: float(NOW))

    verifier.verify(
        body=BODY,
        headers={
            SIGNATURE_HEADER: f"v2=ignored, {old_sig}, {new_sig}",
            TIMESTAMP_HEADER: ts,
        },
        signing_key=SIGNING_KEY,
    )
    verifier.verify(
        body=BODY,
        headers={
            SIGNATURE_HEADER: f"{new_sig}, {old_sig}",
            TIMESTAMP_HEADER: ts,
        },
        signing_key=SIGNING_KEY,
    )
    verifier.verify(
        body=BODY,
        headers={
            SIGNATURE_HEADER: new_sig.upper().replace("V1=", "v1="),
            TIMESTAMP_HEADER: ts,
        },
        signing_key=SIGNING_KEY,
    )
    with pytest.raises(WebhookVerificationError):
        verifier.verify(
            body=BODY,
            headers={
                SIGNATURE_HEADER: f"{old_sig}, {_sign(BODY, ts, 'izs_other')}",
                TIMESTAMP_HEADER: ts,
            },
            signing_key=SIGNING_KEY,
        )


def test_hmac_verifier_rejects_tampered_body_timestamp_and_wrong_key() -> None:
    ts = str(NOW)
    sig = _sign(BODY, ts, SIGNING_KEY)
    verifier = HmacSignatureVerifier(clock=lambda: float(NOW))

    # Re-serialized JSON with different whitespace fails raw-byte verification.
    with pytest.raises(WebhookVerificationError):
        verifier.verify(
            body=BODY.replace(b"{ ", b"{"),
            headers={SIGNATURE_HEADER: sig, TIMESTAMP_HEADER: ts},
            signing_key=SIGNING_KEY,
        )

    with pytest.raises(WebhookVerificationError):
        verifier.verify(
            body=BODY,
            headers={SIGNATURE_HEADER: sig, TIMESTAMP_HEADER: str(NOW + 1)},
            signing_key=SIGNING_KEY,
        )

    with pytest.raises(WebhookVerificationError) as exc_info:
        verifier.verify(
            body=BODY,
            headers={SIGNATURE_HEADER: sig, TIMESTAMP_HEADER: ts},
            signing_key="izs_wrong_key_999",
        )
    assert "izs_wrong_key_999" not in str(exc_info.value)
    assert sig not in str(exc_info.value)


def test_hmac_verifier_enforces_timestamp_tolerance_window() -> None:
    assert DEFAULT_TOLERANCE_SECONDS == 300
    verifier = HmacSignatureVerifier(clock=lambda: float(NOW))

    # Exact boundaries pass.
    for ts in (str(NOW - 300), str(NOW + 300)):
        verifier.verify(
            body=BODY,
            headers={
                SIGNATURE_HEADER: _sign(BODY, ts, SIGNING_KEY),
                TIMESTAMP_HEADER: ts,
            },
            signing_key=SIGNING_KEY,
        )

    # Just outside window fails.
    for ts in (str(NOW - 301), str(NOW + 301)):
        with pytest.raises(WebhookVerificationError):
            verifier.verify(
                body=BODY,
                headers={
                    SIGNATURE_HEADER: _sign(BODY, ts, SIGNING_KEY),
                    TIMESTAMP_HEADER: ts,
                },
                signing_key=SIGNING_KEY,
            )

    # Disabling tolerance allows old timestamps if signature is valid.
    old_ts = str(NOW - 10_000)
    verify_signature(
        body=BODY,
        headers={
            SIGNATURE_HEADER: _sign(BODY, old_ts, SIGNING_KEY),
            TIMESTAMP_HEADER: old_ts,
        },
        signing_key=SIGNING_KEY,
        tolerance_seconds=None,
        clock=lambda: float(NOW),
    )


def test_hmac_verifier_rejects_missing_or_malformed_inputs() -> None:
    ts = str(NOW)
    sig = _sign(BODY, ts, SIGNING_KEY)
    verifier = HmacSignatureVerifier(clock=lambda: float(NOW))

    with pytest.raises(ValueError):
        HmacSignatureVerifier(tolerance_seconds=-1)

    with pytest.raises(WebhookVerificationError):
        verifier.verify(
            body=BODY,
            headers={SIGNATURE_HEADER: sig, TIMESTAMP_HEADER: ts},
            signing_key="   ",
        )

    with pytest.raises(WebhookVerificationError):
        verifier.verify(
            body=BODY,
            headers={SIGNATURE_HEADER: sig},
            signing_key=SIGNING_KEY,
        )

    for bad_ts in ("", "abc", "-1", "12.34", "1_700_000_000"):
        with pytest.raises(WebhookVerificationError):
            verifier.verify(
                body=BODY,
                headers={SIGNATURE_HEADER: sig, TIMESTAMP_HEADER: bad_ts},
                signing_key=SIGNING_KEY,
            )

    for bad_sig in ("", "   ", "deadbeef", "v2=deadbeef", "v1=", "v1=   "):
        with pytest.raises(WebhookVerificationError):
            verifier.verify(
                body=BODY,
                headers={SIGNATURE_HEADER: bad_sig, TIMESTAMP_HEADER: ts},
                signing_key=SIGNING_KEY,
            )
