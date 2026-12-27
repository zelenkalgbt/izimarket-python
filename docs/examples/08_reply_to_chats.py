"""Reply to unread customer chats asynchronously and mark them as read.

Required scopes: ``chats:read``, ``chats:write`` (explicit opt-in key scopes).

Run:
    IZIMARKET_API_KEY="izp_..." uv run python docs/examples/08_reply_to_chats.py
"""

from __future__ import annotations

import asyncio
import os
from uuid import uuid4

import izimarket


async def main() -> None:
    api_key = os.environ["IZIMARKET_API_KEY"]

    async with izimarket.AsyncIziMarketClient(api_key) as client:
        try:
            async for chat in izimarket.pagination.aiter_cursor_items(
                lambda cur: client.chats.list(unread_only=True, cursor=cur, limit=10),
                max_pages=1,
            ):
                detail = await client.chats.get(chat.id)
                print(f"Chat {chat.id}: {chat.unread_count} unread")

                if not detail.can_write:
                    print(f"  Cannot reply: {detail.write_blocked_reason}")
                    continue

                sent = await client.chats.send_message(
                    chat.id,
                    izimarket.models.ChatMessageCreate(
                        text="Thanks for your message! Checking your request now."
                    ),
                    idempotency_key=f"reply-{uuid4()}",
                )
                marker = await client.chats.mark_read(chat.id)
                print(f"  Sent msg {sent.id}; read up to seq={marker.last_read_seq}")
        except izimarket.ScopeMissingError as exc:
            print(f"Missing required scope: {exc.scope}")
        except izimarket.RateLimitError as exc:
            print(f"Chat rate limit reached; retry after: {exc.retry_after}")


if __name__ == "__main__":
    asyncio.run(main())
