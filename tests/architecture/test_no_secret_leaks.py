"""Verify secret values are redacted from repr, str, headers, and exceptions."""

from __future__ import annotations

import pytest

from izimarket._secrets import MaskedSecret, redact_headers, redact_secrets
from izimarket.errors import IziMarketAPIError, ResponseDecodeError, TransportError

API_KEY = "izp_super_secret_key_999"
SIGNING_KEY = "izs_webhook_secret_888"


def test_masked_secret_hides_value_in_repr_and_str() -> None:
    secret = MaskedSecret(API_KEY)
    assert API_KEY not in repr(secret)
    assert API_KEY not in str(secret)
    assert secret.reveal() == API_KEY


def test_masked_secret_rejects_blank_values() -> None:
    with pytest.raises(ValueError):
        MaskedSecret("")
    with pytest.raises(ValueError):
        MaskedSecret("   ")


def test_redact_secrets_masks_keys_and_bearer_tokens() -> None:
    text = f"Authorization: Bearer {API_KEY}; webhook={SIGNING_KEY}; bearer other_tok"
    redacted = redact_secrets(text)
    assert API_KEY not in redacted
    assert SIGNING_KEY not in redacted
    assert "other_tok" not in redacted
    assert "Bearer ***" in redacted


def test_redact_headers_masks_sensitive_header_names_case_insensitively() -> None:
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "X-IziMarket-Signature": "deadbeef",
        "X-Log-Id": "42",
        "Echo": f"leaked {SIGNING_KEY}",
    }
    redacted = redact_headers(headers)
    assert redacted["Authorization"] == "***"
    assert redacted["X-IziMarket-Signature"] == "***"
    assert redacted["X-Log-Id"] == "42"
    assert SIGNING_KEY not in redacted["Echo"]


def test_exceptions_redact_secrets_from_messages_and_repr() -> None:
    api_err = IziMarketAPIError(
        status_code=401,
        code="public_api_key_invalid",
        message=f"Rejected key {API_KEY} and {SIGNING_KEY}",
    )
    assert API_KEY not in str(api_err)
    assert SIGNING_KEY not in str(api_err)
    assert API_KEY not in repr(api_err)

    transport_err = TransportError(f"Header Authorization: Bearer {API_KEY}")
    assert API_KEY not in str(transport_err)

    decode_err = ResponseDecodeError(f"Bad body {SIGNING_KEY}", status_code=200)
    assert SIGNING_KEY not in str(decode_err)
