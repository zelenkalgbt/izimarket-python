"""Sync and async tests for ``client.key`` and client lifecycle/escape hatches."""

from __future__ import annotations

import httpx
import pytest

from izimarket import AsyncIziMarketClient, IziMarketClient
from izimarket._http.request import ResponseKind
from izimarket.models.key import KeyOwner

API_KEY = "izp_key_domain_secret_123"
ME_PAYLOAD = {
    "status": True,
    "data": {
        "user_id": "0199e0a1-7c2b-7f10-8a11-3c4d5e6f7a8b",
        "username": "seller_one",
        "key": {
            "id": "0e330f41-c01d-47f0-b54f-d71e69c35111",
            "name": "Warehouse Bot",
            "prefix": "izp_key_doma",
            "scopes": ["account:read", "products:read"],
            "expires_at": "2027-01-01T00:00:00+00:00",
            "expired": False,
            "last_used_at": None,
            "last_used_ip": None,
            "created_at": "2026-12-01T12:00:00+00:00",
        },
        "future_flag": True,
    },
}


def test_sync_key_me_raw_and_escape_hatch() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == f"Bearer {API_KEY}"
        assert "accept-language" not in request.headers
        if request.url.path == "/api/public/v1/me":
            return httpx.Response(
                200,
                headers={
                    "X-Log-Id": "11",
                    "X-RateLimit-Limit": "300",
                    "X-RateLimit-Remaining": "299",
                },
                json=ME_PAYLOAD,
            )
        if request.url.path == "/api/public/v1/custom-ping":
            return httpx.Response(204, headers={"X-Log-Id": "12"})
        raise AssertionError(f"Unexpected path: {request.url.path}")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as ext,
        IziMarketClient(API_KEY, http_client=ext) as client,
    ):
        assert API_KEY not in repr(client)

        owner = client.key.me()
        assert isinstance(owner, KeyOwner)
        assert owner.username == "seller_one"
        assert owner.key.name == "Warehouse Bot"
        assert owner.key.last_used_at is None
        assert owner.model_extra == {"future_flag": True}

        raw = client.key.raw.me()
        assert raw.data == owner
        assert raw.metadata.log_id == 11
        assert raw.metadata.rate_limit is not None
        assert raw.metadata.rate_limit.default is not None
        assert raw.metadata.rate_limit.default.remaining == 299

        raw_custom = client.request_raw(
            "POST",
            "/api/public/v1/custom-ping",
            expected_statuses=frozenset({204}),
            response_kind=ResponseKind.EMPTY,
        )
        assert raw_custom.data is None
        assert raw_custom.metadata.log_id == 12
        assert (
            client.request(
                "POST",
                "/api/public/v1/custom-ping",
                expected_statuses=frozenset({204}),
                response_kind=ResponseKind.EMPTY,
            )
            is None
        )
        assert ext.is_closed is False


@pytest.mark.anyio
async def test_async_key_me_raw_and_escape_hatch() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == f"Bearer {API_KEY}"
        if request.url.path == "/api/public/v1/me":
            return httpx.Response(200, headers={"X-Log-Id": "21"}, json=ME_PAYLOAD)
        return httpx.Response(
            200,
            headers={"X-Log-Id": "22"},
            json={"status": True, "data": {"pong": True}},
        )

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as ext,
        AsyncIziMarketClient(API_KEY, http_client=ext) as client,
    ):
        assert API_KEY not in repr(client)
        owner = await client.key.me()
        assert owner.username == "seller_one"
        raw = await client.key.raw.me()
        assert raw.metadata.log_id == 21
        assert await client.request("GET", "/api/public/v1/custom-ping") == {
            "pong": True
        }
        assert ext.is_closed is False
