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


def _chats_handler(request: httpx.Request) -> httpx.Response:
    method = request.method
    path = request.url.path
    if method == "GET" and path == "/api/public/v1/chats":
        assert request.url.params["unread_only"] == "true"
        return httpx.Response(
            200,
            headers={"X-Log-Id": "1"},
            json={
                "status": True,
                "data": {
                    "items": [CHAT_DATA],
                    "has_next_page": False,
                    "next_cursor": None,
                },
            },
        )
    if method == "POST" and path == "/api/public/v1/chats/media":
        assert b'name="file"' in request.content
        return httpx.Response(
            201,
            headers={"X-Log-Id": "2"},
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
    if method == "GET" and path == f"/api/public/v1/chats/{CHAT_ID}":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "3"},
            json={"status": True, "data": CHAT_DETAIL_DATA},
        )
    if path == f"/api/public/v1/chats/{CHAT_ID}/messages":
        if method == "POST":
            assert request.headers["idempotency-key"] == "idem-msg-1"
            return httpx.Response(
                201,
                headers={"X-Log-Id": "5"},
                json={"status": True, "data": MESSAGE_DATA},
            )
        if method == "GET":
            assert request.url.params["after_seq"] == "0"
            return httpx.Response(
                200,
                headers={"X-Log-Id": "4"},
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
    if method == "POST" and path == f"/api/public/v1/chats/{CHAT_ID}/read":
        return httpx.Response(
            200,
            headers={"X-Log-Id": "6"},
            json={"status": True, "data": {"last_read_seq": 1, "unread_count": 0}},
        )
    raise AssertionError(f"{method} {request.url}")


def test_sync_chats_operations() -> None:
    with (
        httpx.Client(transport=httpx.MockTransport(_chats_handler)) as ext,
        IziMarketClient("izp_chat_secret", http_client=ext) as client,
    ):
        cid = UUID(CHAT_ID)
        chats = client.chats.list(unread_only=True)
        assert chats.items[0].id == cid
        chats_raw = client.chats.raw.list(unread_only=True)
        assert chats_raw.data == chats
        assert chats_raw.metadata.log_id == 1

        img = client.chats.upload_image(MultipartFile("c.png", b"data"))
        assert img.id == UUID(UPLOAD_ID)
        img_raw = client.chats.raw.upload_image(MultipartFile("c.png", b"data"))
        assert img_raw.data == img
        assert img_raw.metadata.log_id == 2

        detail = client.chats.get(cid)
        assert (
            detail.write_blocked_reason is ChatWriteBlockedReason.DIRECT_REPLY_AWAITED
        )
        detail_raw = client.chats.raw.get(cid)
        assert detail_raw.data == detail
        assert detail_raw.metadata.log_id == 3

        msgs = client.chats.list_messages(cid, after_seq=0)
        assert msgs.items[0].images[0] is None
        assert msgs.items[0].attachments[0].id == "legacy-str-id"
        assert msgs.items[0].type is ChatMessageType.TEXT
        msgs_raw = client.chats.raw.list_messages(cid, after_seq=0)
        assert msgs_raw.data == msgs
        assert msgs_raw.metadata.log_id == 4

        sent = client.chats.send_message(
            cid, ChatMessageCreate(text="Hello"), idempotency_key="idem-msg-1"
        )
        assert sent.id == UUID(MSG_ID)
        sent_raw = client.chats.raw.send_message(
            cid, ChatMessageCreate(text="Hello"), idempotency_key="idem-msg-1"
        )
        assert sent_raw.data == sent
        assert sent_raw.metadata.log_id == 5

        assert client.chats.mark_read(cid).unread_count == 0
        read_marker = client.chats.mark_read(cid, ChatRead(seq=1))
        assert read_marker.last_read_seq == 1
        read_raw = client.chats.raw.mark_read(cid, ChatRead(seq=1))
        assert read_raw.data == read_marker
        assert read_raw.metadata.log_id == 6


@pytest.mark.anyio
async def test_async_chats_operations() -> None:
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(_chats_handler)) as ext,
        AsyncIziMarketClient("izp_chat_secret", http_client=ext) as client,
    ):
        cid = UUID(CHAT_ID)
        chats = await client.chats.list(unread_only=True)
        assert chats.items[0].id == cid
        chats_raw = await client.chats.raw.list(unread_only=True)
        assert chats_raw.data == chats
        assert chats_raw.metadata.log_id == 1

        img = await client.chats.upload_image(MultipartFile("c.png", b"data"))
        assert img.id == UUID(UPLOAD_ID)
        img_raw = await client.chats.raw.upload_image(MultipartFile("c.png", b"data"))
        assert img_raw.data == img
        assert img_raw.metadata.log_id == 2

        detail = await client.chats.get(cid)
        assert detail.id == cid
        detail_raw = await client.chats.raw.get(cid)
        assert detail_raw.data == detail
        assert detail_raw.metadata.log_id == 3

        msgs = await client.chats.list_messages(cid, after_seq=0)
        assert msgs.items[0].id == UUID(MSG_ID)
        msgs_raw = await client.chats.raw.list_messages(cid, after_seq=0)
        assert msgs_raw.data == msgs
        assert msgs_raw.metadata.log_id == 4

        sent = await client.chats.send_message(
            cid, ChatMessageCreate(text="Hello"), idempotency_key="idem-msg-1"
        )
        assert sent.id == UUID(MSG_ID)
        sent_raw = await client.chats.raw.send_message(
            cid, ChatMessageCreate(text="Hello"), idempotency_key="idem-msg-1"
        )
        assert sent_raw.data == sent
        assert sent_raw.metadata.log_id == 5

        read_raw = await client.chats.raw.mark_read(cid, ChatRead(seq=1))
        assert read_raw.data.last_read_seq == 1
        assert read_raw.metadata.log_id == 6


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
