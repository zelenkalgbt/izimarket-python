"""Sync and async tests for ``client.media``."""

from __future__ import annotations

from uuid import UUID

import httpx
import pytest

from izimarket import AsyncIziMarketClient, IziMarketClient
from izimarket._http.request import MultipartFile
from izimarket.models.common import ImageUploadStatus

UPLOAD_ID = "6ca24316-da69-4635-bf2c-ac133b5d00e0"
UPLOAD_PAYLOAD = {
    "status": True,
    "data": {
        "id": UPLOAD_ID,
        "status": "pending",
        "expires_at": "2026-12-27T10:00:00+00:00",
        "url": "https://cdn.izi.market/u1.png",
        "mime": "image/png",
        "width": 800,
        "height": 600,
        "size_bytes": 12345,
    },
}


def test_sync_media_upload_and_get() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path == "/api/public/v1/media":
            assert request.headers["idempotency-key"] == "idem-media-1"
            assert "multipart/form-data" in request.headers["content-type"]
            assert b'name="file"' in request.content
            return httpx.Response(
                201,
                headers={"Idempotent-Replayed": "true"},
                json=UPLOAD_PAYLOAD,
            )
        if request.method == "GET" and request.url.path == (
            f"/api/public/v1/media/{UPLOAD_ID}"
        ):
            return httpx.Response(200, json=UPLOAD_PAYLOAD)
        raise AssertionError(f"{request.method} {request.url.path}")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as ext,
        IziMarketClient("izp_media_secret", http_client=ext) as client,
    ):
        raw = client.media.raw.upload(
            MultipartFile("pic.png", b"png-data", "image/png"),
            idempotency_key="idem-media-1",
        )
        assert raw.metadata.idempotent_replayed is True
        assert raw.data.id == UUID(UPLOAD_ID)
        assert raw.data.status is ImageUploadStatus.PENDING

        fetched = client.media.get(UUID(UPLOAD_ID))
        assert fetched.width == 800


@pytest.mark.anyio
async def test_async_media_upload_and_get() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        status = 201 if request.method == "POST" else 200
        return httpx.Response(status, json=UPLOAD_PAYLOAD)

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as ext,
        AsyncIziMarketClient("izp_media_secret", http_client=ext) as client,
    ):
        uploaded = await client.media.upload(MultipartFile("pic.png", b"png-data"))
        assert uploaded.size_bytes == 12345
        raw = await client.media.raw.get(UUID(UPLOAD_ID))
        assert raw.data.id == UUID(UPLOAD_ID)
