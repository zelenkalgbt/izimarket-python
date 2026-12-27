"""Sync and async tests for ``client.account``."""

from __future__ import annotations

import httpx
import pytest

from izimarket import AsyncIziMarketClient, IziMarketClient
from izimarket.models.account import Account, Balance

ACCOUNT_PAYLOAD = {
    "status": True,
    "data": {
        "id": "0199e0a1-7c2b-7f10-8a11-3c4d5e6f7a8b",
        "number": 42,
        "username": "seller_one",
        "custom_title": "Pro Shop",
        "registered_at": "2025-05-01T10:00:00+00:00",
        "avatar": {
            "original": "https://cdn.izi.market/orig.png",
            "thumb": None,
            "medium": "https://cdn.izi.market/med.png",
        },
        "stats": {"products": 12, "sales": 340},
        "rating": {"average": 4.95, "reviews_count": 120},
    },
}

BALANCE_PAYLOAD = {
    "status": True,
    "data": {
        "balance": {"amount_minor": 100500, "currency": "RUB"},
        "held": {"amount_minor": 500, "currency": "RUB"},
        "available": {"amount_minor": 100000, "currency": "RUB"},
        "spend_only": {"amount_minor": 2000, "currency": "RUB"},
        "currency": "RUB",
    },
}


def test_sync_account_and_balance() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/public/v1/account":
            return httpx.Response(200, headers={"X-Log-Id": "1"}, json=ACCOUNT_PAYLOAD)
        if request.url.path == "/api/public/v1/balance":
            return httpx.Response(200, headers={"X-Log-Id": "2"}, json=BALANCE_PAYLOAD)
        raise AssertionError(request.url.path)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as ext,
        IziMarketClient("izp_acc_secret", http_client=ext) as client,
    ):
        acc = client.account.get()
        assert isinstance(acc, Account)
        assert acc.avatar is not None
        assert acc.avatar.thumb is None
        assert acc.rating.average == 4.95

        acc_raw = client.account.raw.get()
        assert acc_raw.data == acc
        assert acc_raw.metadata.log_id == 1

        bal = client.account.balance()
        assert isinstance(bal, Balance)
        assert bal.available.amount_minor == 100000
        assert type(bal.available.amount_minor) is int
        assert bal.currency == "RUB"

        bal_raw = client.account.raw.balance()
        assert bal_raw.data == bal
        assert bal_raw.metadata.log_id == 2


@pytest.mark.anyio
async def test_async_account_and_balance() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/public/v1/account":
            payload = {
                "status": True,
                "data": {**ACCOUNT_PAYLOAD["data"], "avatar": None},  # type: ignore[dict-item]
            }
            return httpx.Response(200, headers={"X-Log-Id": "11"}, json=payload)
        if request.url.path == "/api/public/v1/balance":
            return httpx.Response(200, headers={"X-Log-Id": "12"}, json=BALANCE_PAYLOAD)
        raise AssertionError(request.url.path)

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as ext,
        AsyncIziMarketClient("izp_acc_secret", http_client=ext) as client,
    ):
        acc = await client.account.get()
        assert acc.avatar is None
        raw_acc = await client.account.raw.get()
        assert raw_acc.data.number == 42
        assert raw_acc.metadata.log_id == 11

        bal = await client.account.balance()
        assert bal.balance.amount_minor == 100500
        raw_bal = await client.account.raw.balance()
        assert raw_bal.data == bal
        assert raw_bal.metadata.log_id == 12
