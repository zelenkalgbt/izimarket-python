"""Verify and parse an incoming IziMarket webhook payload (HMAC-SHA256).

No API key required; set ``IZIMARKET_WEBHOOK_SECRET`` to run the self-check.

Run:
    IZIMARKET_WEBHOOK_SECRET="my-webhook-secret" \
        uv run python docs/examples/09_verify_webhook.py
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from collections.abc import Mapping
from uuid import uuid4

import izimarket


def handle_webhook(
    raw_body: bytes,
    headers: Mapping[str, str],
    signing_key: str,
) -> izimarket.models.WebhookEventEnvelope:
    """Validate signature and timestamp, then decode the event envelope."""
    # Always verify against the exact raw HTTP body bytes before JSON parsing.
    izimarket.webhooks.verify_signature(
        body=raw_body,
        headers=headers,
        signing_key=signing_key,
    )
    return izimarket.models.WebhookEventEnvelope.model_validate_json(raw_body)


def _sign_sample(raw_body: bytes, signing_key: str) -> dict[str, str]:
    timestamp = str(int(time.time()))
    payload = f"{timestamp}.".encode("ascii") + raw_body
    digest = hmac.new(signing_key.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    event_id = str(uuid4())
    return {
        izimarket.webhooks.TIMESTAMP_HEADER: timestamp,
        izimarket.webhooks.SIGNATURE_HEADER: f"v1={digest}",
        izimarket.webhooks.EVENT_HEADER: "order.created",
        izimarket.webhooks.EVENT_ID_HEADER: event_id,
        izimarket.webhooks.DELIVERY_ID_HEADER: str(uuid4()),
    }


def main() -> None:
    signing_key = os.environ["IZIMARKET_WEBHOOK_SECRET"]
    raw_body = json.dumps(
        {
            "id": str(uuid4()),
            "type": "order.created",
            "api_version": "2026-10",
            "occurred_at": "2026-12-27T00:00:00Z",
            "data": {"order_id": str(uuid4())},
        },
        separators=(",", ":"),
    ).encode("utf-8")

    headers = _sign_sample(raw_body, signing_key)
    event = handle_webhook(raw_body, headers, signing_key)
    print(f"Verified event {event.id}: {event.type}")
    print(
        f"Deduplicate using {izimarket.webhooks.EVENT_ID_HEADER}: "
        f"{headers[izimarket.webhooks.EVENT_ID_HEADER]}"
    )

    # Confirm that a modified body fails signature verification.
    try:
        handle_webhook(raw_body + b" ", headers, signing_key)
    except izimarket.webhooks.WebhookVerificationError as exc:
        print(f"Tampered payload rejected as expected: {exc}")


if __name__ == "__main__":
    main()
