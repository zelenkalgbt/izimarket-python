"""Resource wrappers for the ``chats`` OpenAPI tag."""

from __future__ import annotations

from uuid import UUID

from izimarket._endpoints.chats import (
    build_get_chat,
    build_list_chat_messages,
    build_list_chats,
    build_mark_chat_read,
    build_send_chat_message,
    build_upload_chat_image,
)
from izimarket._http.request import MultipartFile
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket.models.chats import (
    ChatDetail,
    ChatMessage,
    ChatMessageCreate,
    ChatMessagePage,
    ChatPage,
    ChatRead,
    ChatReadMarker,
    ChatTypeFilter,
)
from izimarket.models.common import ImageUpload
from izimarket.resources._base import AsyncResource, SyncResource
from izimarket.types import ApiResponse


class RawChatsResource(SyncResource):
    """Raw-metadata counterpart to :class:`ChatsResource`."""

    def list(
        self,
        *,
        type: ChatTypeFilter | str | None = None,
        unread_only: bool | None = None,
        order_id: UUID | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ApiResponse[ChatPage]:
        """List chats with response metadata."""
        return self._transport.execute_raw(
            build_list_chats(
                type=type,
                unread_only=unread_only,
                order_id=order_id,
                cursor=cursor,
                limit=limit,
            )
        )

    def upload_image(
        self,
        file: MultipartFile,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ImageUpload]:
        """Upload a chat image with response metadata."""
        return self._transport.execute_raw(
            build_upload_chat_image(file, idempotency_key=idempotency_key)
        )

    def get(self, chat: UUID) -> ApiResponse[ChatDetail]:
        """Fetch chat details with response metadata."""
        return self._transport.execute_raw(build_get_chat(chat))

    def list_messages(
        self,
        chat: UUID,
        *,
        after_seq: int | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ApiResponse[ChatMessagePage]:
        """List chat messages with response metadata."""
        return self._transport.execute_raw(
            build_list_chat_messages(
                chat,
                after_seq=after_seq,
                cursor=cursor,
                limit=limit,
            )
        )

    def send_message(
        self,
        chat: UUID,
        body: ChatMessageCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ChatMessage]:
        """Send a chat message with response metadata."""
        return self._transport.execute_raw(
            build_send_chat_message(chat, body, idempotency_key=idempotency_key)
        )

    def mark_read(
        self,
        chat: UUID,
        body: ChatRead | None = None,
    ) -> ApiResponse[ChatReadMarker]:
        """Mark a chat as read with response metadata."""
        return self._transport.execute_raw(build_mark_chat_read(chat, body))


class ChatsResource(SyncResource):
    """Synchronous operations under the ``chats`` tag."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.raw = RawChatsResource(transport)

    def list(
        self,
        *,
        type: ChatTypeFilter | str | None = None,
        unread_only: bool | None = None,
        order_id: UUID | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ChatPage:
        """List direct and order chats using cursor pagination."""
        return self._transport.execute(
            build_list_chats(
                type=type,
                unread_only=unread_only,
                order_id=order_id,
                cursor=cursor,
                limit=limit,
            )
        )

    def upload_image(
        self,
        file: MultipartFile,
        *,
        idempotency_key: str | None = None,
    ) -> ImageUpload:
        """Upload a chat image (``multipart/form-data`` field ``file``)."""
        return self._transport.execute(
            build_upload_chat_image(file, idempotency_key=idempotency_key)
        )

    def get(self, chat: UUID) -> ChatDetail:
        """Fetch details for a single chat."""
        return self._transport.execute(build_get_chat(chat))

    def list_messages(
        self,
        chat: UUID,
        *,
        after_seq: int | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ChatMessagePage:
        """List messages in a chat using cursor pagination."""
        return self._transport.execute(
            build_list_chat_messages(
                chat,
                after_seq=after_seq,
                cursor=cursor,
                limit=limit,
            )
        )

    def send_message(
        self,
        chat: UUID,
        body: ChatMessageCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ChatMessage:
        """Send a message to a chat."""
        return self._transport.execute(
            build_send_chat_message(chat, body, idempotency_key=idempotency_key)
        )

    def mark_read(
        self,
        chat: UUID,
        body: ChatRead | None = None,
    ) -> ChatReadMarker:
        """Mark messages in a chat as read."""
        return self._transport.execute(build_mark_chat_read(chat, body))


class AsyncRawChatsResource(AsyncResource):
    """Raw-metadata counterpart to :class:`AsyncChatsResource`."""

    async def list(
        self,
        *,
        type: ChatTypeFilter | str | None = None,
        unread_only: bool | None = None,
        order_id: UUID | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ApiResponse[ChatPage]:
        """List chats with response metadata."""
        return await self._transport.execute_raw(
            build_list_chats(
                type=type,
                unread_only=unread_only,
                order_id=order_id,
                cursor=cursor,
                limit=limit,
            )
        )

    async def upload_image(
        self,
        file: MultipartFile,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ImageUpload]:
        """Upload a chat image with response metadata."""
        return await self._transport.execute_raw(
            build_upload_chat_image(file, idempotency_key=idempotency_key)
        )

    async def get(self, chat: UUID) -> ApiResponse[ChatDetail]:
        """Fetch chat details with response metadata."""
        return await self._transport.execute_raw(build_get_chat(chat))

    async def list_messages(
        self,
        chat: UUID,
        *,
        after_seq: int | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ApiResponse[ChatMessagePage]:
        """List chat messages with response metadata."""
        return await self._transport.execute_raw(
            build_list_chat_messages(
                chat,
                after_seq=after_seq,
                cursor=cursor,
                limit=limit,
            )
        )

    async def send_message(
        self,
        chat: UUID,
        body: ChatMessageCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ApiResponse[ChatMessage]:
        """Send a chat message with response metadata."""
        return await self._transport.execute_raw(
            build_send_chat_message(chat, body, idempotency_key=idempotency_key)
        )

    async def mark_read(
        self,
        chat: UUID,
        body: ChatRead | None = None,
    ) -> ApiResponse[ChatReadMarker]:
        """Mark a chat as read with response metadata."""
        return await self._transport.execute_raw(build_mark_chat_read(chat, body))


class AsyncChatsResource(AsyncResource):
    """Asynchronous operations under the ``chats`` tag."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.raw = AsyncRawChatsResource(transport)

    async def list(
        self,
        *,
        type: ChatTypeFilter | str | None = None,
        unread_only: bool | None = None,
        order_id: UUID | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ChatPage:
        """List direct and order chats using cursor pagination."""
        return await self._transport.execute(
            build_list_chats(
                type=type,
                unread_only=unread_only,
                order_id=order_id,
                cursor=cursor,
                limit=limit,
            )
        )

    async def upload_image(
        self,
        file: MultipartFile,
        *,
        idempotency_key: str | None = None,
    ) -> ImageUpload:
        """Upload a chat image (``multipart/form-data`` field ``file``)."""
        return await self._transport.execute(
            build_upload_chat_image(file, idempotency_key=idempotency_key)
        )

    async def get(self, chat: UUID) -> ChatDetail:
        """Fetch details for a single chat."""
        return await self._transport.execute(build_get_chat(chat))

    async def list_messages(
        self,
        chat: UUID,
        *,
        after_seq: int | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> ChatMessagePage:
        """List messages in a chat using cursor pagination."""
        return await self._transport.execute(
            build_list_chat_messages(
                chat,
                after_seq=after_seq,
                cursor=cursor,
                limit=limit,
            )
        )

    async def send_message(
        self,
        chat: UUID,
        body: ChatMessageCreate,
        *,
        idempotency_key: str | None = None,
    ) -> ChatMessage:
        """Send a message to a chat."""
        return await self._transport.execute(
            build_send_chat_message(chat, body, idempotency_key=idempotency_key)
        )

    async def mark_read(
        self,
        chat: UUID,
        body: ChatRead | None = None,
    ) -> ChatReadMarker:
        """Mark messages in a chat as read."""
        return await self._transport.execute(build_mark_chat_read(chat, body))
