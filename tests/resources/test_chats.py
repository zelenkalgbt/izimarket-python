"""Sync and async tests for ``client.chats``."""

from __future__ import annotations

from uuid import UUID

import httpx
import pytest

from izimarket import AsyncIziMarketClient, IziMarketClient
from izimarket._http.request import MultipartFile
from izimarket.models.chats import (
    ChatMessageCreate,
    ChatMessageType,
    ChatRead,
    ChatWriteBlockedReason,
)

CHAT_ID = "0199e0a1-7c2b-7f10-8a11-3c4d5e6f7a8b"
MSG_ID = "0e330f41-c01d-47f0-b54f-d71e69c35111"
UPLOAD_ID = "6ca24316-da69-4635-bf2c-ac133b5d00e0"

MESSAGE_DATA = {
    "id": MSG_ID,
    "seq": 1,
    "type": "text",
    "author": "me",
    "staff_role": None,
    "text": "Hello",
    "images": [
        None,
        {"status": "ready", "url": "https://cdn/1.png", "width": 100, "height": 100},
    ],
    "attachments": [{"type": "product", "id": "legacy-str-id", "available": True}],
    "reply_to": None,
    "automatic": False,
    "edited_at": None,
    "deleted": False,
    "redacted": False,
    "withheld": False,
    "visibility": "all",
    "system": None,
    "read_by_counterpart": True,
    "client_message_id": None,
    "created_at": "2026-12-26T10:00:00+00:00",
}

CHAT_DATA = {
    "id": CHAT_ID,
    "type": "direct",
    "created_at": "2026-12-26T09:00:00+00:00",
    "counterpart": None,
    "order": None,
    "last_seq": 1,
    "last_read_seq": 1,
    "counterpart_last_read_seq": 1,
    "unread_count": 0,
    "last_message": MESSAGE_DATA,
    "last_message_at": "2026-12-26T10:00:00+00:00",
}

CHAT_DETAIL_DATA = {
    **CHAT_DATA,
    "can_write": False,
    "write_blocked_reason": "direct_reply_awaited",
    "can_send_images": False,
    "images_blocked_reason": "wait",
}


def test_sync_chats_operations() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/public/v1/chats":
            return httpx.Response(
                200,
                json={
                    "status": True,
                    "data": {
                        "items": [CHAT_DATA],
                        "has_next_page": False,
                        "next_cursor": None,
                    },
                },
            )
        if request.url.path == "/api/public/v1/chats/media":
            assert b'name="file"' in request.content
            return httpx.Response(
                201,
                json={
                    "status": True,
                    "data": {
                        "id": UPLOAD_ID,
                        "status": "ready",
                        "expires_at": "2026-12-27T10:00:00+00:00",
                        "url": "https://cdn/u.png",
                        "mime": "image/png",
                        "width": 10,
                        "height": 10,
                        "size_bytes": 100,
                    },
                },
            )
        if request.url.path == f"/api/public/v1/chats/{CHAT_ID}":
            return httpx.Response(200, json={"status": True, "data": CHAT_DETAIL_DATA})
        if request.url.path == f"/api/public/v1/chats/{CHAT_ID}/messages":
            if request.method == "POST":
                assert request.headers["idempotency-key"] == "idem-msg-1"
                return httpx.Response(201, json={"status": True, "data": MESSAGE_DATA})
            return httpx.Response(
                200,
                json={
                    "status": True,
                    "data": {
                        "items": [MESSAGE_DATA],
                        "has_next_page": False,
                        "next_cursor": None,
                        "last_read_seq": 1,
                        "counterpart_last_read_seq": 1,
                    },
                },
            )
        if request.url.path == f"/api/public/v1/chats/{CHAT_ID}/read":
            return httpx.Response(
                200,
                json={"status": True, "data": {"last_read_seq": 1, "unread_count": 0}},
            )
        raise AssertionError(f"{request.method} {request.url}")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as ext,
        IziMarketClient("izp_chat_secret", http_client=ext) as client,
    ):
        cid = UUID(CHAT_ID)
        chats = client.chats.list(unread_only=True)
        assert chats.items[0].id == cid

        img = client.chats.upload_image(MultipartFile("c.png", b"data"))
        assert img.id == UUID(UPLOAD_ID)

        detail = client.chats.get(cid)
        assert (
            detail.write_blocked_reason is ChatWriteBlockedReason.DIRECT_REPLY_AWAITED
        )

        msgs = client.chats.list_messages(cid, after_seq=0)
        assert msgs.items[0].images[0] is None
        assert msgs.items[0].attachments[0].id == "legacy-str-id"
        assert msgs.items[0].type is ChatMessageType.TEXT

        sent = client.chats.send_message(
            cid, ChatMessageCreate(text="Hello"), idempotency_key="idem-msg-1"
        )
        assert sent.id == UUID(MSG_ID)

        assert client.chats.mark_read(cid).unread_count == 0
        assert client.chats.mark_read(cid, ChatRead(seq=1)).last_read_seq == 1


@pytest.mark.anyio
async def test_async_chats_mark_read_empty_body() -> None:
    seen_bodies: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_bodies.append(request.content)
        return httpx.Response(
            200,
            json={"status": True, "data": {"last_read_seq": 2, "unread_count": 0}},
        )

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as ext,
        AsyncIziMarketClient("izp_chat_secret", http_client=ext) as client,
    ):
        marker = await client.chats.mark_read(UUID(CHAT_ID))
        assert marker.last_read_seq == 2
        assert seen_bodies == [b""]
