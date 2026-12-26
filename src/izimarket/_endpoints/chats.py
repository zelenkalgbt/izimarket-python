"""Endpoint builders for the ``chats`` OpenAPI tag."""

from __future__ import annotations

from uuid import UUID

from izimarket._endpoints import optional_headers
from izimarket._http.request import MultipartFile, RequestSpec
from izimarket._protocol.constants import API_PREFIX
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
from izimarket.types import UNSET


def build_list_chats(
    *,
    type: ChatTypeFilter | str | None = None,
    unread_only: bool | None = None,
    order_id: UUID | None = None,
    cursor: str | None = None,
    limit: int | None = None,
) -> RequestSpec[ChatPage]:
    """Build ``GET /api/public/v1/chats``."""
    return RequestSpec(
        method="GET",
        path="/chats",
        api_prefix=API_PREFIX,
        params={
            "type": type,
            "unread_only": unread_only,
            "order_id": order_id,
            "cursor": cursor,
            "limit": limit,
        },
        parser=ChatPage.model_validate,
    )


def build_upload_chat_image(
    file: MultipartFile,
    *,
    idempotency_key: str | None = None,
) -> RequestSpec[ImageUpload]:
    """Build ``POST /api/public/v1/chats/media``."""
    return RequestSpec(
        method="POST",
        path="/chats/media",
        api_prefix=API_PREFIX,
        files={"file": file},
        headers=optional_headers(idempotency_key=idempotency_key),
        expected_statuses=frozenset({201}),
        parser=ImageUpload.model_validate,
    )


def build_get_chat(chat: UUID) -> RequestSpec[ChatDetail]:
    """Build ``GET /api/public/v1/chats/{chat}``."""
    return RequestSpec(
        method="GET",
        path=f"/chats/{chat}",
        api_prefix=API_PREFIX,
        parser=ChatDetail.model_validate,
    )


def build_list_chat_messages(
    chat: UUID,
    *,
    after_seq: int | None = None,
    cursor: str | None = None,
    limit: int | None = None,
) -> RequestSpec[ChatMessagePage]:
    """Build ``GET /api/public/v1/chats/{chat}/messages``."""
    return RequestSpec(
        method="GET",
        path=f"/chats/{chat}/messages",
        api_prefix=API_PREFIX,
        params={
            "after_seq": after_seq,
            "cursor": cursor,
            "limit": limit,
        },
        parser=ChatMessagePage.model_validate,
    )


def build_send_chat_message(
    chat: UUID,
    body: ChatMessageCreate,
    *,
    idempotency_key: str | None = None,
) -> RequestSpec[ChatMessage]:
    """Build ``POST /api/public/v1/chats/{chat}/messages``."""
    return RequestSpec(
        method="POST",
        path=f"/chats/{chat}/messages",
        api_prefix=API_PREFIX,
        json_body=body,
        headers=optional_headers(idempotency_key=idempotency_key),
        expected_statuses=frozenset({201}),
        parser=ChatMessage.model_validate,
    )


def build_mark_chat_read(
    chat: UUID,
    body: ChatRead | None = None,
) -> RequestSpec[ChatReadMarker]:
    """Build ``POST /api/public/v1/chats/{chat}/read``."""
    return RequestSpec(
        method="POST",
        path=f"/chats/{chat}/read",
        api_prefix=API_PREFIX,
        json_body=UNSET if body is None else body,
        parser=ChatReadMarker.model_validate,
    )
