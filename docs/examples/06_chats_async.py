"""Async chat workflow: list unread chats, upload an image, reply, and mark read.

Required scopes: ``chats:read``, ``chats:write``.

Run:
    IZIMARKET_API_KEY="izp_..." IMAGE_PATH="/path/to/image.png" \
        uv run python docs/examples/06_chats_async.py
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import izimarket


async def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]
    image_path_raw = os.environ.get("IMAGE_PATH")

    async with izimarket.AsyncIziMarketClient(api_key) as client:
        try:
            async for chat in izimarket.pagination.aiter_cursor_items(
                lambda cur: client.chats.list(unread_only=True, cursor=cur, limit=10),
                max_pages=1,
            ):
                detail = await client.chats.get(chat.id)
                print(f"Chat {chat.id}: unread={chat.unread_count}")
                if not detail.can_write:
                    print(f"  Read-only: {detail.write_blocked_reason}")
                    continue

                images = None
                if image_path_raw and detail.can_send_images:
                    img_path = Path(image_path_raw)
                    img_bytes = await asyncio.to_thread(img_path.read_bytes)
                    upload = await client.chats.upload_image(
                        izimarket.MultipartFile(img_path.name, img_bytes),
                        idempotency_key=f"chat-img-{uuid4()}",
                    )
                    images = [upload.id]

                sent = await client.chats.send_message(
                    chat.id,
                    izimarket.models.ChatMessageCreate(
                        text="Thanks for reaching out!", images=images
                    ),
                    idempotency_key=f"chat-msg-{uuid4()}",
                )
                print(f"  Sent message {sent.id} (seq={sent.seq})")
                marker = await client.chats.mark_read(chat.id)
                print(f"  Marked read up to seq={marker.last_read_seq}")
        except izimarket.ScopeMissingError as exc:
            print(f"Missing scope: {exc.scope}")
        except izimarket.RateLimitError as exc:
            print(f"Rate limited, retry after: {exc.retry_after}")


if __name__ == "__main__":
    asyncio.run(main())
