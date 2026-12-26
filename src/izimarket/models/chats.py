"""Models for the ``chats`` OpenAPI tag."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BeforeValidator

from izimarket.models._base import (
    RequestModel,
    ResponseModel,
    make_open_enum_validator,
)
from izimarket.models.common import OpenImageUploadStatus


class ChatType(StrEnum):
    """Chat conversation category."""

    DIRECT = "direct"
    ORDER = "order"


OpenChatType = Annotated[
    ChatType | str,
    BeforeValidator(make_open_enum_validator(ChatType)),
]


class ChatTypeFilter(StrEnum):
    """Query filter values for ``GET /chats``."""

    DIRECT = "direct"
    ORDER = "order"
    ALL = "all"


class ChatMessageType(StrEnum):
    """Kind of chat message."""

    TEXT = "text"
    IMAGE = "image"
    SYSTEM = "system"


OpenChatMessageType = Annotated[
    ChatMessageType | str,
    BeforeValidator(make_open_enum_validator(ChatMessageType)),
]


class ChatMessageAuthor(StrEnum):
    """Sender role of a chat message."""

    ME = "me"
    COUNTERPART = "counterpart"
    STAFF = "staff"
    SYSTEM = "system"


OpenChatMessageAuthor = Annotated[
    ChatMessageAuthor | str,
    BeforeValidator(make_open_enum_validator(ChatMessageAuthor)),
]


class ChatStaffRole(StrEnum):
    """Staff role when ``author == "staff"``."""

    ARBITER = "arbiter"
    MODERATOR = "moderator"


OpenChatStaffRole = Annotated[
    ChatStaffRole | str,
    BeforeValidator(make_open_enum_validator(ChatStaffRole)),
]


class ChatMessageVisibility(StrEnum):
    """Visibility scope of a chat message."""

    ALL = "all"
    ARBITER = "arbiter"
    ME = "me"


OpenChatMessageVisibility = Annotated[
    ChatMessageVisibility | str,
    BeforeValidator(make_open_enum_validator(ChatMessageVisibility)),
]


class ChatOrderRole(StrEnum):
    """Seller or buyer role inside an order chat."""

    SELLER = "seller"
    BUYER = "buyer"


OpenChatOrderRole = Annotated[
    ChatOrderRole | str,
    BeforeValidator(make_open_enum_validator(ChatOrderRole)),
]


class ChatWriteBlockedReason(StrEnum):
    """Reason sending a message is currently blocked in a chat."""

    CONVERSATION_READ_ONLY = "conversation_read_only"
    DIRECT_REPLY_AWAITED = "direct_reply_awaited"
    USER_BLOCKED = "user_blocked"
    BLOCKED_BY_USER = "blocked_by_user"


OpenChatWriteBlockedReason = Annotated[
    ChatWriteBlockedReason | str,
    BeforeValidator(make_open_enum_validator(ChatWriteBlockedReason)),
]


class ChatMessageImage(ResponseModel):
    """Image entry inside :class:`ChatMessage.images`."""

    status: OpenImageUploadStatus
    url: str
    width: int
    height: int


class ChatMessageAttachment(ResponseModel):
    """Attachment metadata; note ``id`` is a plain string (not a UUID)."""

    type: str
    id: str
    available: bool


class ChatMessageReplyRef(ResponseModel):
    """Reference to the message being replied to."""

    id: UUID
    seq: int


class ChatMessageSystemInfo(ResponseModel):
    """System event payload on ``type == "system"`` messages."""

    event: str
    label: str


class ChatMessage(ResponseModel):
    """Single message in a direct or order chat."""

    id: UUID
    seq: int
    type: OpenChatMessageType
    author: OpenChatMessageAuthor
    staff_role: OpenChatStaffRole | None
    text: str | None
    images: list[ChatMessageImage | None]
    attachments: list[ChatMessageAttachment]
    reply_to: ChatMessageReplyRef | None
    automatic: bool
    edited_at: datetime | None
    deleted: bool
    redacted: bool
    withheld: bool
    visibility: OpenChatMessageVisibility | None
    system: ChatMessageSystemInfo | None
    read_by_counterpart: bool | None
    client_message_id: UUID | None
    created_at: datetime


class ChatCounterpart(ResponseModel):
    """Counterpart user summary inside :class:`Chat`."""

    id: UUID
    number: int
    username: str
    verified_seller: bool


class ChatOrderRef(ResponseModel):
    """Order summary attached to an order chat."""

    id: UUID
    title: str | None
    role: OpenChatOrderRole


class Chat(ResponseModel):
    """Summary entry of a direct or order chat."""

    id: UUID
    type: OpenChatType
    created_at: datetime
    counterpart: ChatCounterpart | None
    order: ChatOrderRef | None
    last_seq: int
    last_read_seq: int
    counterpart_last_read_seq: int
    unread_count: int
    last_message: ChatMessage | None
    last_message_at: datetime


class ChatDetail(Chat):
    """Detailed chat view including write and image permissions."""

    can_write: bool
    write_blocked_reason: OpenChatWriteBlockedReason | None
    can_send_images: bool
    images_blocked_reason: str | None


class ChatPage(ResponseModel):
    """Cursor-paginated page of chats."""

    items: list[Chat]
    has_next_page: bool
    next_cursor: str | None


class ChatMessagePage(ResponseModel):
    """Cursor-paginated page of chat messages."""

    items: list[ChatMessage]
    has_next_page: bool
    next_cursor: str | None
    last_read_seq: int
    counterpart_last_read_seq: int


class ChatMessageCreate(RequestModel):
    """Request body for ``POST /chats/{chat}/messages``."""

    text: str | None = None
    images: list[UUID] | None = None
    reply_to_id: UUID | None = None
    client_message_id: UUID | None = None


class ChatRead(RequestModel):
    """Optional request body for ``POST /chats/{chat}/read``."""

    seq: int | None = None


class ChatReadMarker(ResponseModel):
    """Updated read pointer returned by ``POST /chats/{chat}/read``."""

    last_read_seq: int
    unread_count: int
